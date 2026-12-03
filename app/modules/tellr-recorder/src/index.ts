import { NativeModule, requireNativeModule } from 'expo';

export type RecordingState = 'recording' | 'paused' | 'stopped' | 'interrupted';
export type ChunkStatus = 'open' | 'closed' | 'encoded' | 'uploaded';
export type Phase = 'idle' | 'recording' | 'paused';
export type PermissionStatus = 'granted' | 'denied' | 'undetermined';

export type Chunk = {
  index: number;
  status: ChunkStatus;
  seconds: number;
  /** file:// URI of the verified .m4a, once encoded. */
  uri?: string;
  sha256?: string;
  bytes?: number;
};

export type Recording = {
  id: string;
  noteId?: string;
  state: RecordingState;
  /** ms since epoch */
  createdAt: number;
  durationSeconds: number;
  fullyUploaded: boolean;
  chunks: Chunk[];
};

export type Status = {
  phase: Phase;
  recordingId?: string;
  pauseReason?: string;
  recordedSeconds: number;
};

export type WarningCode =
  | 'silence'
  | 'sound_returned'
  | 'mic_stalled'
  | 'mic_restart_failed'
  | 'mic_failed'
  | 'input_changed'
  | 'input_lost'
  | 'media_services_reset'
  | 'write_failed'
  | 'disk_full';

export type TellrRecorderEvents = {
  /** ~20 Hz while recording. `level` is 0..1 for the waveform. */
  onLevel: (e: { level: number; dbfs: number; seconds: number }) => void;
  /** A chunk was closed (saved to disk) or encoded (ready to upload). */
  onChunk: (e: {
    recordingId: string;
    index: number;
    status: ChunkStatus;
    savedSeconds?: number;
    uri?: string;
    sha256?: string;
    bytes?: number;
  }) => void;
  onStateChange: (e: Status & { canResume?: boolean }) => void;
  onWarning: (e: { code: WarningCode; message?: string; recordingId?: string }) => void;
  /** A recording cut off by a crash, kill or reboot was found and made whole. */
  onRecovered: (e: Recording) => void;
};

declare class TellrRecorderModule extends NativeModule<TellrRecorderEvents> {
  getPermission(): PermissionStatus;
  requestPermission(): Promise<boolean>;
  start(noteId?: string | null): Promise<Recording>;
  pause(): Promise<Recording>;
  resume(): Promise<Recording>;
  stop(): Promise<Recording>;
  getStatus(): Status;
  /** Call once at launch. Returns recordings that were interrupted and recovered. */
  recover(): Promise<Recording[]>;
  listRecordings(): Promise<Recording[]>;
  /** Call after the server confirms the chunk's sha256. */
  markChunkUploaded(recordingId: string, index: number): Promise<void>;
  /** Throws unless every chunk is uploaded, or `force` (explicit user confirmation). */
  deleteRecording(recordingId: string, force: boolean): Promise<void>;
}

export default requireNativeModule<TellrRecorderModule>('TellrRecorder');
