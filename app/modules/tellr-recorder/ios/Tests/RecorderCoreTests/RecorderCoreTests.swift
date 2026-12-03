import AVFoundation
import XCTest

@testable import RecorderCore

final class RecorderCoreTests: XCTestCase {
  var root: URL!
  var store: RecordingStore!

  override func setUpWithError() throws {
    root = FileManager.default.temporaryDirectory.appendingPathComponent("tellr-tests-\(UUID().uuidString)")
    store = try RecordingStore(root: root)
  }

  override func tearDownWithError() throws {
    try? FileManager.default.removeItem(at: root)
  }

  private func samples(_ count: Int, value: Int16 = 1000) -> [Int16] { Array(repeating: value, count: count) }

  private func fileSize(_ id: String, _ file: String) -> Int {
    let attrs = try? FileManager.default.attributesOfItem(atPath: store.url(for: id, file: file).path)
    return (attrs?[.size] as? NSNumber)?.intValue ?? -1
  }

  // MARK: - Chunking

  func testRotatesChunksAtFixedLengthAcrossUnevenBuffers() throws {
    let m = try store.create(sampleRate: 1000)
    let sink = try ChunkedPCMSink(store: store, recordingId: m.id, chunkSeconds: 5)
    var closed: [Int] = []
    sink.onChunkClosed = { closed.append($0.index) }

    for size in [3000, 1500, 4000, 3500] { try sink.append(samples(size)) }  // 12,000 frames
    XCTAssertEqual(closed, [0, 1])
    XCTAssertEqual(sink.recordedSeconds, 12, accuracy: 0.0001)

    try sink.finish()
    let saved = try store.load(m.id)
    XCTAssertEqual(saved.state, .stopped)
    XCTAssertEqual(saved.chunks.map(\.frames), [5000, 5000, 2000])
    XCTAssertTrue(saved.chunks.allSatisfy { $0.status == .closed })
    XCTAssertEqual(fileSize(m.id, saved.chunks[2].pcmFile), 4000)
    XCTAssertEqual(saved.durationSeconds, 12, accuracy: 0.0001)
  }

  func testPauseResumeContinuesChunkIndexes() throws {
    let m = try store.create(sampleRate: 1000)
    let sink = try ChunkedPCMSink(store: store, recordingId: m.id, chunkSeconds: 5)
    try sink.append(samples(2000))
    try sink.closeChunk()  // pause
    try sink.closeChunk()  // idempotent
    try sink.append(samples(1000))  // resume
    try sink.finish()
    let saved = try store.load(m.id)
    XCTAssertEqual(saved.chunks.map(\.index), [0, 1])
    XCTAssertEqual(saved.chunks.map(\.frames), [2000, 1000])
  }

  func testEmptyChunkIsNotKept() throws {
    let m = try store.create(sampleRate: 1000)
    let sink = try ChunkedPCMSink(store: store, recordingId: m.id, chunkSeconds: 5)
    try sink.append(samples(5000))  // exactly one chunk, closes itself
    try sink.finish()
    XCTAssertEqual(try store.load(m.id).chunks.count, 1)
  }

  // MARK: - Crash recovery

  func testRecoversOpenChunkFromBytesOnDiskAfterCrash() throws {
    let m = try store.create(sampleRate: 1000)
    do {
      let sink = try ChunkedPCMSink(store: store, recordingId: m.id, chunkSeconds: 5)
      try sink.append(samples(7300))
      // Simulated crash: sink goes away without finish().
    }
    // A torn write leaves half a sample at the end.
    let pcm = store.url(for: m.id, file: ChunkRecord(index: 1).pcmFile)
    let h = try FileHandle(forWritingTo: pcm)
    _ = try h.seekToEnd()
    try h.write(contentsOf: Data([0x7F]))
    try h.close()

    let relaunched = try RecordingStore(root: root)
    let recovered = try relaunched.recover(activeId: nil)
    XCTAssertEqual(recovered.map(\.id), [m.id])
    let saved = try relaunched.load(m.id)
    XCTAssertEqual(saved.state, .interrupted)
    XCTAssertEqual(saved.chunks.map(\.frames), [5000, 2300])
    XCTAssertEqual(saved.chunks.map(\.status), [.closed, .closed])
    XCTAssertEqual(fileSize(m.id, saved.chunks[1].pcmFile), 4600)  // half-sample trimmed
  }

  func testRecoveryDropsZeroLengthOpenChunkAndKeepsTheRest() throws {
    let m = try store.create(sampleRate: 1000)
    do {
      let sink = try ChunkedPCMSink(store: store, recordingId: m.id, chunkSeconds: 5)
      try sink.append(samples(5000))  // chunk 0 closed; chunk 1 not opened yet
      try sink.append([])
    }
    // Simulate a crash right after chunk 2 was registered but before any byte was written.
    try store.update(m.id) { $0.chunks.append(ChunkRecord(index: 1)) }
    FileManager.default.createFile(atPath: store.url(for: m.id, file: ChunkRecord(index: 1).pcmFile).path, contents: nil)

    try store.recover(activeId: nil)
    let saved = try store.load(m.id)
    XCTAssertEqual(saved.chunks.map(\.index), [0])
    XCTAssertEqual(saved.state, .interrupted)
  }

  func testRecoverySkipsTheActiveRecording() throws {
    let m = try store.create(sampleRate: 1000)
    XCTAssertTrue(try store.recover(activeId: m.id).isEmpty)
    XCTAssertEqual(try store.load(m.id).state, .recording)
  }

  func testCorruptManifestIsSkippedNotDeleted() throws {
    let good = try store.create(sampleRate: 1000)
    let badDir = root.appendingPathComponent("bad")
    try FileManager.default.createDirectory(at: badDir, withIntermediateDirectories: true)
    try Data("{not json".utf8).write(to: badDir.appendingPathComponent("manifest.json"))
    XCTAssertEqual(store.all().map(\.id), [good.id])
    XCTAssertTrue(FileManager.default.fileExists(atPath: badDir.path))
  }

  // MARK: - Upload and delete

  func testDeleteRequiresUploadOrForce() throws {
    let m = try store.create(sampleRate: 1000)
    let sink = try ChunkedPCMSink(store: store, recordingId: m.id, chunkSeconds: 5)
    try sink.append(samples(1000))
    try sink.finish()
    XCTAssertThrowsError(try store.delete(m.id)) { XCTAssertEqual($0 as? RecorderStoreError, .notUploaded(m.id)) }
    XCTAssertThrowsError(try store.markUploaded(m.id, index: 0))  // must be encoded first

    try store.update(m.id) { $0.chunks[0].status = .encoded }
    try store.markUploaded(m.id, index: 0)
    XCTAssertTrue(try store.load(m.id).isFullyUploaded)
    try store.delete(m.id)
    XCTAssertFalse(FileManager.default.fileExists(atPath: store.directory(for: m.id).path))
  }

  // MARK: - Encoding

  func testEncodesClosedChunksToVerifiedAACAndDeletesPCM() throws {
    let rate = 16_000
    let m = try store.create(sampleRate: rate)
    let sink = try ChunkedPCMSink(store: store, recordingId: m.id, chunkSeconds: 5)
    let sine = (0..<(rate * 2)).map { i in Int16(12_000 * sin(2 * Double.pi * 440 * Double(i) / Double(rate))) }
    try sink.append(sine)
    try sink.finish()

    let done = EncodeWorker.processPending(store: store)
    XCTAssertEqual(done.count, 1)
    let chunk = try store.load(m.id).chunks[0]
    XCTAssertEqual(chunk.status, .encoded)
    XCTAssertEqual(chunk.encodedFile, "chunk_00000.m4a")
    XCTAssertEqual(chunk.sha256?.count, 64)
    XCTAssertGreaterThan(chunk.encodedBytes ?? 0, 1000)
    XCTAssertFalse(FileManager.default.fileExists(atPath: store.url(for: m.id, file: chunk.pcmFile).path))

    let decoded = try AVAudioFile(forReading: store.url(for: m.id, file: "chunk_00000.m4a"))
    XCTAssertEqual(Double(decoded.length) / decoded.fileFormat.sampleRate, 2, accuracy: 0.3)
    XCTAssertTrue(EncodeWorker.processPending(store: store).isEmpty)  // nothing left
  }

  // MARK: - Signals

  func testLevelMeter() {
    XCTAssertEqual(LevelMeter.rmsDBFS([]), LevelMeter.silenceDB)
    XCTAssertEqual(LevelMeter.rmsDBFS(samples(100, value: 0)), LevelMeter.silenceDB)
    XCTAssertEqual(LevelMeter.normalized(dbfs: LevelMeter.silenceDB), 0)
    let loud = (0..<1600).map { i in Int16(32_000 * sin(2 * Double.pi * Double(i) / 16)) }
    XCTAssertEqual(LevelMeter.rmsDBFS(loud), -3.2, accuracy: 0.3)
    XCTAssertEqual(LevelMeter.normalized(dbfs: -30), 0.5, accuracy: 0.001)
    XCTAssertEqual(LevelMeter.normalized(dbfs: 5), 1)
  }

  func testSilenceTrackerFiresOnceAndRecovers() {
    var t = SilenceTracker(thresholdDB: -50, after: 8)
    XCTAssertNil(t.update(dbfs: -70, now: 0))
    XCTAssertNil(t.update(dbfs: -70, now: 7.9))
    XCTAssertEqual(t.update(dbfs: -70, now: 8), .silenceStarted)
    XCTAssertNil(t.update(dbfs: -70, now: 20))
    XCTAssertEqual(t.update(dbfs: -20, now: 21), .soundReturned)
    XCTAssertNil(t.update(dbfs: -20, now: 22))
  }

  func testWatchdog() {
    var w = Watchdog(stallAfter: 8, now: 100)
    XCTAssertFalse(w.isStalled(107.9))
    XCTAssertTrue(w.isStalled(108))
    w.feed(108)
    XCTAssertFalse(w.isStalled(110))
  }
}
