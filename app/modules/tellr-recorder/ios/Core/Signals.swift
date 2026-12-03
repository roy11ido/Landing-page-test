import Foundation

/// Input level for the live waveform. Real RMS, not a decorative animation.
public enum LevelMeter {
  public static let silenceDB: Float = -160

  public static func rmsDBFS(_ samples: [Int16]) -> Float {
    guard !samples.isEmpty else { return silenceDB }
    var sum: Double = 0
    for s in samples {
      let v = Double(s) / 32768.0
      sum += v * v
    }
    let rms = (sum / Double(samples.count)).squareRoot()
    guard rms > 0 else { return silenceDB }
    return Float(20 * log10(rms))
  }

  /// Maps dBFS to 0...1 for drawing. `floor` and below is 0.
  public static func normalized(dbfs: Float, floor: Float = -60) -> Float {
    guard dbfs > floor else { return 0 }
    return min(1, (dbfs - floor) / -floor)
  }
}

/// "We can't hear you" detection: fires once after `after` seconds below `thresholdDB`.
public struct SilenceTracker {
  public enum Event: Equatable { case silenceStarted, soundReturned }

  public let thresholdDB: Float
  public let after: TimeInterval
  private var quietSince: TimeInterval?
  private var reported = false

  public init(thresholdDB: Float = -50, after: TimeInterval = 8) {
    self.thresholdDB = thresholdDB
    self.after = after
  }

  public mutating func update(dbfs: Float, now: TimeInterval) -> Event? {
    if dbfs >= thresholdDB {
      quietSince = nil
      if reported {
        reported = false
        return .soundReturned
      }
      return nil
    }
    let start = quietSince ?? now
    quietSince = start
    if !reported && now - start >= after {
      reported = true
      return .silenceStarted
    }
    return nil
  }

  public mutating func reset() {
    quietSince = nil
    reported = false
  }
}

/// Detects a stalled microphone: no samples delivered for `stallAfter` seconds while recording.
public struct Watchdog {
  public let stallAfter: TimeInterval
  public private(set) var lastFeed: TimeInterval

  public init(stallAfter: TimeInterval = 8, now: TimeInterval = 0) {
    self.stallAfter = stallAfter
    self.lastFeed = now
  }

  public mutating func feed(_ now: TimeInterval) { lastFeed = now }

  public func isStalled(_ now: TimeInterval) -> Bool { now - lastFeed >= stallAfter }
}

/// Free space check before and during recording.
public enum DiskSpace {
  public static let minimumFreeBytes: Int64 = 50 * 1024 * 1024

  public static func availableBytes(at url: URL) -> Int64? {
    let values = try? url.resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey])
    return values?.volumeAvailableCapacityForImportantUsage
  }

  public static func hasRoom(at url: URL, minimum: Int64 = minimumFreeBytes) -> Bool {
    // If the OS can't tell us, don't block recording.
    guard let free = availableBytes(at: url) else { return true }
    return free >= minimum
  }
}
