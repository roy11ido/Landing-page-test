import Foundation

// The recording journal: one directory per recording with a manifest.json and its chunk files.
// The manifest on disk is the single source of truth. Every change goes through `update`,
// which loads, mutates and atomically rewrites it under a lock.

public enum RecordingState: String, Codable, Sendable {
  case recording, paused, stopped, interrupted
}

public enum ChunkStatus: String, Codable, Sendable {
  /// Being written. Size on disk is the truth; `frames` is 0 until closed.
  case open
  /// Raw PCM complete and fsynced; waiting to be encoded.
  case closed
  /// AAC file written and verified; PCM deleted.
  case encoded
  /// Server confirmed receipt (hash matched).
  case uploaded
}

public struct ChunkRecord: Codable, Equatable, Sendable {
  public var index: Int
  public var frames: Int
  public var status: ChunkStatus
  public var encodedFile: String?
  public var encodedBytes: Int?
  public var sha256: String?

  public var pcmFile: String { String(format: "chunk_%05d.pcm", index) }
  public var defaultEncodedFile: String { String(format: "chunk_%05d.m4a", index) }

  public init(index: Int, frames: Int = 0, status: ChunkStatus = .open) {
    self.index = index
    self.frames = frames
    self.status = status
  }
}

public struct RecordingManifest: Codable, Equatable, Sendable {
  public static let currentVersion = 1

  public var version: Int
  public let id: String
  public var noteId: String?
  public let createdAt: Date
  public var updatedAt: Date
  public var state: RecordingState
  public let sampleRate: Int
  public var chunks: [ChunkRecord]

  public var totalFrames: Int { chunks.reduce(0) { $0 + $1.frames } }
  public var durationSeconds: Double { Double(totalFrames) / Double(sampleRate) }
  public var isFullyUploaded: Bool { !chunks.isEmpty && chunks.allSatisfy { $0.status == .uploaded } }
}

public enum RecorderStoreError: Error, Equatable {
  case notFound(String)
  case notUploaded(String)
  case invalidChunk(Int)
}

public final class RecordingStore: @unchecked Sendable {
  public let root: URL
  private let lock = NSLock()
  private let fm = FileManager.default

  private static let encoder: JSONEncoder = {
    let e = JSONEncoder()
    e.outputFormatting = [.prettyPrinted, .sortedKeys]
    e.dateEncodingStrategy = .millisecondsSince1970
    return e
  }()

  private static let decoder: JSONDecoder = {
    let d = JSONDecoder()
    d.dateDecodingStrategy = .millisecondsSince1970
    return d
  }()

  public init(root: URL) throws {
    self.root = root
    try fm.createDirectory(at: root, withIntermediateDirectories: true, attributes: Self.protection)
  }

  /// Files must stay writable while the phone is locked (recording in a pocket).
  public static var protection: [FileAttributeKey: Any]? {
    #if os(iOS)
    return [.protectionKey: FileProtectionType.completeUntilFirstUserAuthentication]
    #else
    return nil
    #endif
  }

  public func directory(for id: String) -> URL {
    root.appendingPathComponent(id, isDirectory: true)
  }

  public func url(for id: String, file: String) -> URL {
    directory(for: id).appendingPathComponent(file)
  }

  private func manifestURL(_ id: String) -> URL {
    url(for: id, file: "manifest.json")
  }

  // MARK: - Create / read / update

  public func create(id: String = UUID().uuidString, noteId: String? = nil, sampleRate: Int, now: Date = Date()) throws -> RecordingManifest {
    lock.lock()
    defer { lock.unlock() }
    try fm.createDirectory(at: directory(for: id), withIntermediateDirectories: true, attributes: Self.protection)
    let m = RecordingManifest(
      version: RecordingManifest.currentVersion, id: id, noteId: noteId, createdAt: now, updatedAt: now,
      state: .recording, sampleRate: sampleRate, chunks: [])
    try write(m)
    return m
  }

  public func load(_ id: String) throws -> RecordingManifest {
    lock.lock()
    defer { lock.unlock() }
    return try loadUnlocked(id)
  }

  @discardableResult
  public func update(_ id: String, _ body: (inout RecordingManifest) throws -> Void) throws -> RecordingManifest {
    lock.lock()
    defer { lock.unlock() }
    var m = try loadUnlocked(id)
    try body(&m)
    m.updatedAt = Date()
    try write(m)
    return m
  }

  /// All readable manifests, newest first. A corrupt manifest is skipped, never deleted.
  public func all() -> [RecordingManifest] {
    lock.lock()
    defer { lock.unlock() }
    let ids = (try? fm.contentsOfDirectory(atPath: root.path)) ?? []
    return ids.compactMap { try? loadUnlocked($0) }.sorted { $0.createdAt > $1.createdAt }
  }

  private func loadUnlocked(_ id: String) throws -> RecordingManifest {
    let url = manifestURL(id)
    guard fm.fileExists(atPath: url.path) else { throw RecorderStoreError.notFound(id) }
    return try Self.decoder.decode(RecordingManifest.self, from: Data(contentsOf: url))
  }

  private func write(_ m: RecordingManifest) throws {
    let data = try Self.encoder.encode(m)
    #if os(iOS)
    try data.write(to: manifestURL(m.id), options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
    #else
    try data.write(to: manifestURL(m.id), options: [.atomic])
    #endif
  }

  // MARK: - Recovery

  /// Finds recordings that were cut off (crash, kill, reboot, battery) and makes them whole.
  /// Open chunks are closed using the bytes actually on disk. Nothing is ever discarded
  /// except zero-length chunks. `activeId` is the recording currently in progress, if any.
  @discardableResult
  public func recover(activeId: String?) throws -> [RecordingManifest] {
    var recovered: [RecordingManifest] = []
    for m in all() where (m.state == .recording || m.state == .paused) && m.id != activeId {
      let fixed = try update(m.id) { m in
        var kept: [ChunkRecord] = []
        for var chunk in m.chunks {
          if chunk.status == .open {
            let frames = try self.salvagePCM(at: self.url(for: m.id, file: chunk.pcmFile))
            guard frames > 0 else { continue }
            chunk.frames = frames
            chunk.status = .closed
          }
          kept.append(chunk)
        }
        m.chunks = kept
        m.state = .interrupted
      }
      recovered.append(fixed)
    }
    return recovered
  }

  /// Returns whole 16-bit frames on disk, trimming a trailing half-sample. Removes empty files.
  private func salvagePCM(at url: URL) throws -> Int {
    guard let size = (try? fm.attributesOfItem(atPath: url.path))?[.size] as? NSNumber else { return 0 }
    let bytes = size.intValue
    if bytes < 2 {
      try? fm.removeItem(at: url)
      return 0
    }
    if bytes % 2 != 0 {
      let h = try FileHandle(forWritingTo: url)
      try h.truncate(atOffset: UInt64(bytes - 1))
      try h.synchronize()
      try h.close()
    }
    return bytes / 2
  }

  /// Closed chunks waiting for encoding. Closed chunks are immutable, so this is safe
  /// even for the recording in progress.
  public func chunksNeedingEncode() -> [(id: String, chunk: ChunkRecord, sampleRate: Int)] {
    all().flatMap { m in
      m.chunks.filter { $0.status == .closed }.map { (id: m.id, chunk: $0, sampleRate: m.sampleRate) }
    }
  }

  // MARK: - Upload bookkeeping and deletion

  public func markUploaded(_ id: String, index: Int) throws {
    try update(id) { m in
      guard let i = m.chunks.firstIndex(where: { $0.index == index }), m.chunks[i].status == .encoded || m.chunks[i].status == .uploaded else {
        throw RecorderStoreError.invalidChunk(index)
      }
      m.chunks[i].status = .uploaded
    }
  }

  /// Deleting a recording that is not fully uploaded requires `force` (an explicit user confirmation).
  public func delete(_ id: String, force: Bool = false) throws {
    let m = try load(id)
    if !force && !m.isFullyUploaded { throw RecorderStoreError.notUploaded(id) }
    lock.lock()
    defer { lock.unlock() }
    try fm.removeItem(at: directory(for: id))
  }
}
