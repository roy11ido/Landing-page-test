import AVFoundation
import Foundation

enum RecorderError: Error, CustomStringConvertible {
  case alreadyRecording
  case notRecording
  case notPaused
  case diskFull
  case permissionDenied

  var description: String {
    switch self {
    case .alreadyRecording: return "A recording is already in progress."
    case .notRecording: return "Not recording."
    case .notPaused: return "Not paused."
    case .diskFull: return "Not enough free space to record safely (needs 50 MB)."
    case .permissionDenied: return "Microphone permission was denied."
    }
  }
}

/// Owns one recording at a time. All state changes run on `queue`.
/// Events: onLevel, onChunk, onStateChange, onWarning, onRecovered.
final class RecorderController {
  enum Phase: String { case idle, recording, paused }

  static let sampleRate = 16_000
  static let chunkSeconds = 5.0

  let store: RecordingStore
  var emit: ((String, [String: Any?]) -> Void)?

  private let queue = DispatchQueue(label: "app.tellr.recorder")
  private let encodeQueue = DispatchQueue(label: "app.tellr.recorder.encode", qos: .utility)
  private var capture: AudioCapture?
  private var sink: ChunkedPCMSink?
  private var phase: Phase = .idle
  private var activeId: String?
  private var pauseReason: String?
  private var watchdog = Watchdog(stallAfter: 8)
  private var silence = SilenceTracker()
  private var timer: DispatchSourceTimer?
  private var restartAttempts = 0
  private var lastLevelEmit: TimeInterval = 0
  private var observers: [NSObjectProtocol] = []

  private var now: TimeInterval { ProcessInfo.processInfo.systemUptime }

  static func defaultRoot() -> URL {
    let base = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
    return base.appendingPathComponent("Recordings", isDirectory: true)
  }

  init(root: URL) throws {
    store = try RecordingStore(root: root)
    observeSession()
  }

  deinit {
    for o in observers { NotificationCenter.default.removeObserver(o) }
  }

  // MARK: - Public API (called from the module, any thread)

  func start(noteId: String?) throws -> RecordingManifest {
    try queue.sync {
      guard phase == .idle else { throw RecorderError.alreadyRecording }
      guard AVAudioSession.sharedInstance().recordPermission == .granted else { throw RecorderError.permissionDenied }
      guard DiskSpace.hasRoom(at: store.root) else { throw RecorderError.diskFull }
      try AudioCapture.configureSession()
      let m = try store.create(noteId: noteId, sampleRate: Self.sampleRate)
      let s = try ChunkedPCMSink(store: store, recordingId: m.id, chunkSeconds: Self.chunkSeconds)
      s.onChunkClosed = { [weak self] chunk in self?.chunkClosed(chunk) }
      sink = s
      activeId = m.id
      do {
        try beginCapture()
      } catch {
        try? s.finish(state: .stopped)
        sink = nil
        activeId = nil
        throw error
      }
      phase = .recording
      silence.reset()
      startTimer()
      emitState()
      return m
    }
  }

  func pause() throws -> RecordingManifest {
    try queue.sync {
      guard phase == .recording, let id = activeId else { throw RecorderError.notRecording }
      try pauseLocked(reason: "user")
      return try store.load(id)
    }
  }

  func resume() throws -> RecordingManifest {
    try queue.sync {
      guard phase == .paused, let id = activeId else { throw RecorderError.notPaused }
      try AudioCapture.configureSession()
      try beginCapture()
      try sink?.setState(.recording)
      phase = .recording
      pauseReason = nil
      silence.reset()
      emitState()
      return try store.load(id)
    }
  }

  func stop() throws -> RecordingManifest {
    try queue.sync {
      guard phase != .idle, let id = activeId else { throw RecorderError.notRecording }
      stopCapture()
      try sink?.finish(state: .stopped)
      sink = nil
      activeId = nil
      phase = .idle
      pauseReason = nil
      timer?.cancel()
      timer = nil
      AudioCapture.deactivateSession()
      emitState(recordingId: id)
      encodePending()
      return try store.load(id)
    }
  }

  func status() -> [String: Any?] {
    queue.sync {
      [
        "phase": phase.rawValue,
        "recordingId": activeId,
        "pauseReason": pauseReason,
        "recordedSeconds": sink?.recordedSeconds ?? 0,
      ]
    }
  }

  /// Run at launch: close out recordings cut off by a crash/kill/reboot, then encode leftovers.
  func recover() throws -> [RecordingManifest] {
    let recovered = try queue.sync { try store.recover(activeId: activeId) }
    for m in recovered {
      emit?("onRecovered", Self.dict(m, store: store).mapValues { $0 as Any? })
    }
    queue.async { self.encodePending() }
    return recovered
  }

  func list() -> [RecordingManifest] { store.all() }

  func markUploaded(id: String, index: Int) throws { try store.markUploaded(id, index: index) }

  func delete(id: String, force: Bool) throws {
    try queue.sync {
      if id == activeId { throw RecorderError.alreadyRecording }
      try store.delete(id, force: force)
    }
  }

  // MARK: - Capture

  private func beginCapture() throws {
    let cap = AudioCapture(targetSampleRate: Double(Self.sampleRate))
    cap.onSamples = { [weak self] samples in
      self?.queue.async { self?.handle(samples) }
    }
    cap.onConfigurationChange = { [weak self] in
      self?.queue.async { self?.restartCapture(reason: "input_changed") }
    }
    try cap.start()
    capture = cap
    watchdog.feed(now)
  }

  private func stopCapture() {
    capture?.stop()
    capture = nil
  }

  private func restartCapture(reason: String) {
    guard phase == .recording else { return }
    stopCapture()
    do {
      try AudioCapture.configureSession()
      try beginCapture()
      emitWarning(reason, detail: "Microphone restarted.")
    } catch {
      emitWarning("mic_restart_failed", detail: "\(error)")
    }
  }

  private func handle(_ samples: [Int16]) {
    guard phase == .recording, let sink else { return }
    do {
      try sink.append(samples)
    } catch {
      emitWarning("write_failed", detail: "\(error)")
      try? pauseLocked(reason: "write_failed")
      return
    }
    let t = now
    watchdog.feed(t)
    restartAttempts = 0

    let db = LevelMeter.rmsDBFS(samples)
    switch silence.update(dbfs: db, now: t) {
    case .silenceStarted?: emitWarning("silence", detail: "We can't hear you. Check the microphone.")
    case .soundReturned?: emitWarning("sound_returned", detail: nil)
    case nil: break
    }
    if t - lastLevelEmit >= 0.05 {
      lastLevelEmit = t
      emit?("onLevel", ["level": LevelMeter.normalized(dbfs: db), "dbfs": db, "seconds": sink.recordedSeconds])
    }
  }

  private func chunkClosed(_ chunk: ChunkRecord) {
    guard let id = activeId else { return }
    emit?("onChunk", [
      "recordingId": id, "index": chunk.index, "status": chunk.status.rawValue,
      "savedSeconds": sink?.recordedSeconds ?? 0,
    ])
    if !DiskSpace.hasRoom(at: store.root) {
      emitWarning("disk_full", detail: "Storage almost full. Recording paused and saved.")
      // Async: we may be inside sink.append(); pausing there would re-open a chunk.
      queue.async { try? self.pauseLocked(reason: "disk_full") }
    }
    encodePending()
  }

  private func pauseLocked(reason: String) throws {
    guard phase == .recording else { return }
    stopCapture()
    try sink?.closeChunk()
    try sink?.setState(.paused)
    phase = .paused
    pauseReason = reason
    emitState()
  }

  // MARK: - Watchdog

  private func startTimer() {
    timer?.cancel()
    let t = DispatchSource.makeTimerSource(queue: queue)
    t.schedule(deadline: .now() + 2, repeating: 2)
    t.setEventHandler { [weak self] in self?.tick() }
    t.resume()
    timer = t
  }

  private func tick() {
    guard phase == .recording, watchdog.isStalled(now) else { return }
    restartAttempts += 1
    if restartAttempts > 3 {
      emitWarning("mic_failed", detail: "The microphone stopped responding. Your recording is saved.")
      try? pauseLocked(reason: "mic_failed")
      return
    }
    restartCapture(reason: "mic_stalled")
    watchdog.feed(now)
  }

  // MARK: - Encoding

  private func encodePending() {
    encodeQueue.async { [weak self] in
      guard let self else { return }
      for item in EncodeWorker.processPending(store: self.store) {
        self.emit?("onChunk", [
          "recordingId": item.id, "index": item.chunk.index, "status": item.chunk.status.rawValue,
          "uri": self.store.url(for: item.id, file: item.chunk.encodedFile ?? "").absoluteString,
          "sha256": item.chunk.sha256, "bytes": item.chunk.encodedBytes,
        ])
      }
    }
  }

  // MARK: - Session events

  private func observeSession() {
    let nc = NotificationCenter.default
    let session = AVAudioSession.sharedInstance()

    observers.append(nc.addObserver(forName: AVAudioSession.interruptionNotification, object: session, queue: nil) { [weak self] note in
      guard let self,
        let raw = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
        let type = AVAudioSession.InterruptionType(rawValue: raw)
      else { return }
      self.queue.async {
        switch type {
        case .began:
          // Phone call, Siri, alarm: save and pause. Never auto-resume (privacy).
          try? self.pauseLocked(reason: "interruption")
        case .ended:
          if self.phase == .paused && self.pauseReason == "interruption" {
            self.emitState(extra: ["canResume": true])
          }
        @unknown default:
          break
        }
      }
    })

    observers.append(nc.addObserver(forName: AVAudioSession.routeChangeNotification, object: session, queue: nil) { [weak self] note in
      guard let self,
        let raw = note.userInfo?[AVAudioSessionRouteChangeReasonKey] as? UInt,
        AVAudioSession.RouteChangeReason(rawValue: raw) == .oldDeviceUnavailable
      else { return }
      self.queue.async {
        if self.phase == .recording { self.emitWarning("input_lost", detail: "Headset disconnected. Switched to the phone microphone.") }
      }
    })

    observers.append(nc.addObserver(forName: AVAudioSession.mediaServicesWereResetNotification, object: session, queue: nil) { [weak self] _ in
      guard let self else { return }
      self.queue.async {
        // All audio objects are invalid after a reset. Rebuild.
        self.capture = nil
        self.restartCapture(reason: "media_services_reset")
      }
    })
  }

  // MARK: - Events

  private func emitState(recordingId: String? = nil, extra: [String: Any?] = [:]) {
    var body: [String: Any?] = [
      "phase": phase.rawValue,
      "recordingId": recordingId ?? activeId,
      "pauseReason": pauseReason,
      "recordedSeconds": sink?.recordedSeconds ?? 0,
    ]
    extra.forEach { body[$0.key] = $0.value }
    emit?("onStateChange", body)
  }

  private func emitWarning(_ code: String, detail: String?) {
    emit?("onWarning", ["code": code, "message": detail, "recordingId": activeId])
  }

  static func dict(_ m: RecordingManifest, store: RecordingStore) -> [String: Any] {
    let body: [String: Any?] = [
      "id": m.id,
      "noteId": m.noteId,
      "state": m.state.rawValue,
      "createdAt": m.createdAt.timeIntervalSince1970 * 1000,
      "durationSeconds": m.durationSeconds,
      "fullyUploaded": m.isFullyUploaded,
      "chunks": m.chunks.map { c -> [String: Any] in
        let chunk: [String: Any?] = [
          "index": c.index,
          "status": c.status.rawValue,
          "seconds": Double(c.frames) / Double(m.sampleRate),
          "uri": c.encodedFile.map { store.url(for: m.id, file: $0).absoluteString },
          "sha256": c.sha256,
          "bytes": c.encodedBytes,
        ]
        return chunk.compactMapValues { $0 }
      },
    ]
    // Expo converts plain dictionaries; drop nils instead of passing Optional values.
    return body.compactMapValues { $0 }
  }
}
