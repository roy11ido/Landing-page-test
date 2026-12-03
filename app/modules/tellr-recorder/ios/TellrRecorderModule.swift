import AVFoundation
import ExpoModulesCore

public final class TellrRecorderModule: Module {
  private var controller: RecorderController?

  private func ctl() throws -> RecorderController {
    if let controller { return controller }
    let c = try RecorderController(root: RecorderController.defaultRoot())
    c.emit = { [weak self] name, body in self?.sendEvent(name, body) }
    controller = c
    return c
  }

  private func dict(_ m: RecordingManifest) throws -> [String: Any] {
    RecorderController.dict(m, store: try ctl().store)
  }

  public func definition() -> ModuleDefinition {
    Name("TellrRecorder")

    Events("onLevel", "onChunk", "onStateChange", "onWarning", "onRecovered")

    OnCreate {
      _ = try? self.ctl()
    }

    Function("getPermission") { () -> String in
      switch AVAudioSession.sharedInstance().recordPermission {
      case .granted: return "granted"
      case .denied: return "denied"
      default: return "undetermined"
      }
    }

    AsyncFunction("requestPermission") { (promise: Promise) in
      AVAudioSession.sharedInstance().requestRecordPermission { granted in
        promise.resolve(granted)
      }
    }

    AsyncFunction("start") { (noteId: String?) -> [String: Any] in
      try self.dict(try self.ctl().start(noteId: noteId))
    }

    AsyncFunction("pause") { () -> [String: Any] in
      try self.dict(try self.ctl().pause())
    }

    AsyncFunction("resume") { () -> [String: Any] in
      try self.dict(try self.ctl().resume())
    }

    AsyncFunction("stop") { () -> [String: Any] in
      try self.dict(try self.ctl().stop())
    }

    Function("getStatus") { () -> [String: Any] in
      try self.ctl().status().compactMapValues { $0 }
    }

    AsyncFunction("recover") { () -> [[String: Any]] in
      try self.ctl().recover().map { try self.dict($0) }
    }

    AsyncFunction("listRecordings") { () -> [[String: Any]] in
      try self.ctl().list().map { try self.dict($0) }
    }

    AsyncFunction("markChunkUploaded") { (id: String, index: Int) in
      try self.ctl().markUploaded(id: id, index: index)
    }

    AsyncFunction("deleteRecording") { (id: String, force: Bool) in
      try self.ctl().delete(id: id, force: force)
    }
  }
}
