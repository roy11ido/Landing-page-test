# Recorder — device test matrix (plan §4.3)

Release rule: **0 lost seconds across the whole matrix, run on a real iPhone.** Simulators don't count:
they have no real interruptions, Bluetooth or background suspension.

## Setup

```bash
cd app && npm install
npx expo run:ios --device          # development build on a USB-connected iPhone (needs a Mac + Xcode)
# or, without a Mac:
npx eas-cli@latest build --profile development --platform ios
```

The test screen (App.tsx) shows: timer, live waveform, "✓ Saved on your phone · m:ss", pause reason,
warnings, recovery banner, and a list of recordings with encoded/total chunks.

**Pass condition for every row:** after the scenario, the recording's duration in the list equals the
time you actually spoke (±5 s for hard kills, ±1 s otherwise), and every chunk reaches `encoded`.

## Matrix

| # | Scenario | Steps | Expected |
|---|---|---|---|
| 1 | Locked screen, 30 min | Record, lock, pocket the phone, walk 30 min, unlock, stop | ~30:00, no gaps, waveform resumes live |
| 2 | Incoming call | Record, have someone call, answer 1 min, hang up | Paused "for a call", nothing after the call recorded, Resume works |
| 3 | Kill from app switcher | Record 1 min, swipe app away, reopen | Recovery banner shows ~1:00; recording state `interrupted` |
| 4 | Reboot mid-recording | Record 1 min, hold power → restart, reopen after unlock | Recovery banner ~1:00 (≤ 1 s lost to fsync interval) |
| 5 | Airplane mode end-to-end | Airplane on, record 3 min, stop | Full 3:00 locally, all chunks encoded (upload comes later) |
| 6 | Bluetooth drops | Record on AirPods, put them in the case | "Headset disconnected" warning, continues on phone mic, no gap > 1 s |
| 7 | Low battery / Low Power Mode | Enable Low Power Mode, record 10 min | ~10:00, no stalls |
| 8 | Disk nearly full | Fill storage to < 50 MB free, try to record | Start refused with a clear message; mid-recording → paused + saved |
| 9 | 60-minute recording | Record 60 min | 720 chunks, all encoded, ≈ 11 MB m4a total (24 kbps) |
| 10 | App update with pending chunks | Record, kill, install a new build, open | Recovery banner, chunks encoded |
| 11 | Siri mid-recording | Record, invoke Siri, dismiss | Paused (interruption), Resume works |
| 12 | Silence | Record, cover the mic 10 s | "We can't hear you" warning, clears when you speak |

## Log each run

| Date | Build | iOS | Device | Row | Spoke (s) | Saved (s) | Pass |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
