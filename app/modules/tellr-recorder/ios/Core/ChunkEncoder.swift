import AVFoundation
import CryptoKit
import Foundation

public enum ChunkEncoderError: Error, Equatable {
  case empty
  case bufferAllocation
  case verifyFailed(expected: Int, got: Int)
}

/// Encodes a closed PCM chunk to AAC (.m4a), verifies it decodes, then hashes it.
public enum ChunkEncoder {
  public struct Result: Equatable {
    public let bytes: Int
    public let sha256: String
    public let frames: Int
  }

  /// AAC tolerance: encoder priming/padding can shift the decoded length slightly.
  static let frameTolerance = 4096

  public static func encode(pcmURL: URL, to outURL: URL, sampleRate: Double, bitRate: Int = 24_000) throws -> Result {
    let data = try Data(contentsOf: pcmURL)
    let frames = data.count / 2
    guard frames > 0 else { throw ChunkEncoderError.empty }

    guard let format = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: sampleRate, channels: 1, interleaved: true),
      let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(frames)),
      let dst = buffer.int16ChannelData?[0]
    else { throw ChunkEncoderError.bufferAllocation }
    buffer.frameLength = AVAudioFrameCount(frames)
    data.withUnsafeBytes { raw in
      if let base = raw.baseAddress { memcpy(dst, base, frames * 2) }
    }

    // Write to a temporary name (keeping the .m4a extension, which picks the container).
    let tmpURL = outURL.deletingLastPathComponent()
      .appendingPathComponent(outURL.deletingPathExtension().lastPathComponent + ".partial.m4a")
    try? FileManager.default.removeItem(at: tmpURL)
    try writeAAC(buffer: buffer, to: tmpURL, sampleRate: sampleRate, bitRate: bitRate)

    let decoded = Int(try AVAudioFile(forReading: tmpURL).length)
    guard abs(decoded - frames) <= frameTolerance else {
      try? FileManager.default.removeItem(at: tmpURL)
      throw ChunkEncoderError.verifyFailed(expected: frames, got: decoded)
    }

    if FileManager.default.fileExists(atPath: outURL.path) { try FileManager.default.removeItem(at: outURL) }
    try FileManager.default.moveItem(at: tmpURL, to: outURL)
    let encoded = try Data(contentsOf: outURL)
    return Result(bytes: encoded.count, sha256: sha256Hex(encoded), frames: frames)
  }

  private static func writeAAC(buffer: AVAudioPCMBuffer, to url: URL, sampleRate: Double, bitRate: Int) throws {
    let settings: [String: Any] = [
      AVFormatIDKey: kAudioFormatMPEG4AAC,
      AVSampleRateKey: sampleRate,
      AVNumberOfChannelsKey: 1,
      AVEncoderBitRateKey: bitRate,
    ]
    // The file is finalized when it is deallocated at the end of this scope.
    let file = try AVAudioFile(forWriting: url, settings: settings, commonFormat: .pcmFormatInt16, interleaved: true)
    try file.write(from: buffer)
  }

  public static func sha256Hex(_ data: Data) -> String {
    SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
  }
}

/// Encodes every closed chunk (including closed chunks of the recording in progress).
public enum EncodeWorker {
  /// Returns the chunks it encoded. Failures are left as `.closed` and retried next time.
  @discardableResult
  public static func processPending(store: RecordingStore) -> [(id: String, chunk: ChunkRecord)] {
    var done: [(id: String, chunk: ChunkRecord)] = []
    for item in store.chunksNeedingEncode() {
      let pcmURL = store.url(for: item.id, file: item.chunk.pcmFile)
      let outName = item.chunk.defaultEncodedFile
      do {
        let result = try ChunkEncoder.encode(
          pcmURL: pcmURL, to: store.url(for: item.id, file: outName), sampleRate: Double(item.sampleRate))
        var updated: ChunkRecord?
        try store.update(item.id) { m in
          guard let i = m.chunks.firstIndex(where: { $0.index == item.chunk.index }) else { return }
          m.chunks[i].status = .encoded
          m.chunks[i].encodedFile = outName
          m.chunks[i].encodedBytes = result.bytes
          m.chunks[i].sha256 = result.sha256
          updated = m.chunks[i]
        }
        // PCM is deleted only after the verified m4a is recorded in the manifest.
        try? FileManager.default.removeItem(at: pcmURL)
        if let updated { done.append((item.id, updated)) }
      } catch {
        continue
      }
    }
    return done
  }
}
