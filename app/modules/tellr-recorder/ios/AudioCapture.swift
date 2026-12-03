import AVFoundation

enum CaptureError: Error {
  case noInput
  case converterUnavailable
}

/// Microphone → 16 kHz mono Int16 samples. Knows nothing about files.
final class AudioCapture {
  var onSamples: (([Int16]) -> Void)?
  /// Input hardware changed (Bluetooth connected/disconnected, sample rate change). Caller restarts.
  var onConfigurationChange: (() -> Void)?

  private let engine = AVAudioEngine()
  private let target: AVAudioFormat
  private var converter: AVAudioConverter?
  private var configObserver: NSObjectProtocol?
  private(set) var isRunning = false

  init(targetSampleRate: Double) {
    // Force-unwrap is safe: this is a valid fixed PCM format.
    target = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: targetSampleRate, channels: 1, interleaved: true)!
  }

  static func configureSession() throws {
    let session = AVAudioSession.sharedInstance()
    // playAndRecord so the interviewer can speak questions later (Walk mode) without switching sessions.
    try session.setCategory(.playAndRecord, mode: .default, options: [.allowBluetooth, .defaultToSpeaker])
    try session.setActive(true)
  }

  static func deactivateSession() {
    try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
  }

  func start() throws {
    let input = engine.inputNode
    let inFormat = input.outputFormat(forBus: 0)
    guard inFormat.sampleRate > 0, inFormat.channelCount > 0 else { throw CaptureError.noInput }
    guard let conv = AVAudioConverter(from: inFormat, to: target) else { throw CaptureError.converterUnavailable }
    if inFormat.channelCount > 1 { conv.channelMap = [0] }
    converter = conv

    input.installTap(onBus: 0, bufferSize: 4096, format: inFormat) { [weak self] buffer, _ in
      self?.convert(buffer)
    }
    configObserver = NotificationCenter.default.addObserver(
      forName: .AVAudioEngineConfigurationChange, object: engine, queue: nil
    ) { [weak self] _ in
      self?.onConfigurationChange?()
    }
    engine.prepare()
    do {
      try engine.start()
    } catch {
      input.removeTap(onBus: 0)
      throw error
    }
    isRunning = true
  }

  func stop() {
    guard isRunning else { return }
    engine.inputNode.removeTap(onBus: 0)
    engine.stop()
    if let o = configObserver { NotificationCenter.default.removeObserver(o) }
    configObserver = nil
    isRunning = false
  }

  private func convert(_ buffer: AVAudioPCMBuffer) {
    guard let converter else { return }
    let ratio = target.sampleRate / buffer.format.sampleRate
    let capacity = AVAudioFrameCount(Double(buffer.frameLength) * ratio) + 64
    guard let out = AVAudioPCMBuffer(pcmFormat: target, frameCapacity: capacity) else { return }

    var consumed = false
    var error: NSError?
    converter.convert(to: out, error: &error) { _, status in
      if consumed {
        status.pointee = .noDataNow
        return nil
      }
      consumed = true
      status.pointee = .haveData
      return buffer
    }
    guard error == nil, out.frameLength > 0, let ch = out.int16ChannelData?[0] else { return }
    onSamples?(Array(UnsafeBufferPointer(start: ch, count: Int(out.frameLength))))
  }
}
