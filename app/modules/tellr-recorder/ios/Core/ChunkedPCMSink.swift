import Foundation

/// Writes 16-bit mono PCM into fixed-length chunk files.
///
/// Raw PCM is used for the chunk being written because it survives a crash at any byte:
/// recovery only needs the file size. Compressed formats (m4a) are unreadable until finalized.
/// Closed chunks are encoded to AAC later by `EncodeWorker`.
public final class ChunkedPCMSink {
  public let store: RecordingStore
  public let recordingId: String
  public let sampleRate: Int
  public let chunkFrames: Int
  /// Called after a chunk is closed, fsynced and recorded in the manifest.
  public var onChunkClosed: ((ChunkRecord) -> Void)?

  private var handle: FileHandle?
  private var currentIndex: Int?
  private var framesInChunk = 0
  private var framesBefore: Int
  private var lastSync: TimeInterval
  private let syncInterval: TimeInterval
  private let clock: () -> TimeInterval

  /// Seconds of audio safely written so far, including the open chunk.
  public var recordedSeconds: Double { Double(framesBefore + framesInChunk) / Double(sampleRate) }

  public init(
    store: RecordingStore, recordingId: String, chunkSeconds: Double = 5, syncInterval: TimeInterval = 1,
    clock: @escaping () -> TimeInterval = { ProcessInfo.processInfo.systemUptime }
  ) throws {
    let m = try store.load(recordingId)
    self.store = store
    self.recordingId = recordingId
    self.sampleRate = m.sampleRate
    self.chunkFrames = max(1, Int(chunkSeconds * Double(m.sampleRate)))
    self.framesBefore = m.totalFrames
    self.syncInterval = syncInterval
    self.clock = clock
    self.lastSync = clock()
  }

  public func append(_ samples: [Int16]) throws {
    var offset = 0
    while offset < samples.count {
      if handle == nil { try openChunk() }
      let n = min(chunkFrames - framesInChunk, samples.count - offset)
      // Apple platforms are little-endian; files are 16-bit LE PCM.
      let data = samples[offset..<(offset + n)].withUnsafeBytes { Data($0) }
      try handle?.write(contentsOf: data)
      framesInChunk += n
      offset += n
      if framesInChunk >= chunkFrames { try closeChunk() }
    }
    if let h = handle, clock() - lastSync >= syncInterval {
      try h.synchronize()
      lastSync = clock()
    }
  }

  /// Closes the open chunk (if any). Safe to call repeatedly. Used on pause, stop and interruptions.
  public func closeChunk() throws {
    guard let h = handle, let index = currentIndex else { return }
    try h.synchronize()
    try h.close()
    handle = nil
    currentIndex = nil
    let frames = framesInChunk
    framesInChunk = 0
    framesBefore += frames
    let pcmURL = store.url(for: recordingId, file: ChunkRecord(index: index).pcmFile)

    var closed: ChunkRecord?
    try store.update(recordingId) { m in
      guard let i = m.chunks.firstIndex(where: { $0.index == index }) else { return }
      if frames == 0 {
        m.chunks.remove(at: i)
      } else {
        m.chunks[i].frames = frames
        m.chunks[i].status = .closed
        closed = m.chunks[i]
      }
    }
    if frames == 0 { try? FileManager.default.removeItem(at: pcmURL) }
    if let closed { onChunkClosed?(closed) }
  }

  /// Closes the open chunk and sets the final state.
  public func finish(state: RecordingState = .stopped) throws {
    try closeChunk()
    try store.update(recordingId) { $0.state = state }
  }

  public func setState(_ state: RecordingState) throws {
    try store.update(recordingId) { $0.state = state }
  }

  private func openChunk() throws {
    var index = 0
    try store.update(recordingId) { m in
      index = (m.chunks.map(\.index).max() ?? -1) + 1
      m.chunks.append(ChunkRecord(index: index))
    }
    let url = store.url(for: recordingId, file: ChunkRecord(index: index).pcmFile)
    guard FileManager.default.createFile(atPath: url.path, contents: nil, attributes: RecordingStore.protection) else {
      throw CocoaError(.fileWriteUnknown)
    }
    handle = try FileHandle(forWritingTo: url)
    currentIndex = index
    framesInChunk = 0
  }
}
