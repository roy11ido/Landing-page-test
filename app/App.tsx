// Recorder test harness: the Capture + Live recording screens (plan §3.2), stripped down.
// Used to run the device test matrix in TESTING.md before the real UI exists.
import { useEvent, useEventListener } from 'expo';
import { StatusBar } from 'expo-status-bar';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Alert, FlatList, Pressable, SafeAreaView, StyleSheet, Text, View } from 'react-native';
import Recorder, { type Recording } from './modules/tellr-recorder/src';

const BARS = 40;

function fmt(seconds: number) {
  const s = Math.floor(seconds);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

export default function App() {
  const state = useEvent(Recorder, 'onStateChange', Recorder.getStatus());
  const [levels, setLevels] = useState<number[]>(() => Array(BARS).fill(0));
  const [elapsed, setElapsed] = useState(0);
  const [savedSeconds, setSavedSeconds] = useState(0);
  const [warning, setWarning] = useState<string | null>(null);
  const [recovered, setRecovered] = useState<Recording[]>([]);
  const [recordings, setRecordings] = useState<Recording[]>([]);
  const busy = useRef(false);

  const phase = state?.phase ?? 'idle';

  const refresh = useCallback(async () => setRecordings(await Recorder.listRecordings()), []);

  useEffect(() => {
    Recorder.recover().then(setRecovered).then(refresh);
  }, [refresh]);

  useEventListener(Recorder, 'onLevel', ({ level, seconds }) => {
    setElapsed(seconds);
    setLevels((prev) => [...prev.slice(1), level]);
  });
  useEventListener(Recorder, 'onChunk', (e) => {
    if (e.status === 'closed' && e.savedSeconds != null) setSavedSeconds(e.savedSeconds);
    if (e.status === 'encoded') refresh();
  });
  useEventListener(Recorder, 'onWarning', (e) => {
    setWarning(e.code === 'sound_returned' ? null : e.message ?? e.code);
  });

  async function run(action: () => Promise<unknown>) {
    if (busy.current) return;
    busy.current = true;
    try {
      await action();
    } catch (err) {
      Alert.alert('Recorder', err instanceof Error ? err.message : String(err));
    } finally {
      busy.current = false;
      refresh();
    }
  }

  async function onRecordPress() {
    if (phase === 'idle') {
      if (Recorder.getPermission() !== 'granted' && !(await Recorder.requestPermission())) {
        Alert.alert('Microphone', 'Tellr needs the microphone to record. Enable it in Settings.');
        return;
      }
      setSavedSeconds(0);
      setElapsed(0);
      setWarning(null);
      return run(() => Recorder.start(null));
    }
    return run(() => Recorder.stop());
  }

  const recording = phase === 'recording';
  const paused = phase === 'paused';

  return (
    <SafeAreaView style={styles.screen}>
      <StatusBar style="dark" />
      {recovered.length > 0 && (
        <View style={styles.banner}>
          <Text style={styles.bannerText}>
            We recovered {recovered.length} recording{recovered.length > 1 ? 's' : ''} (
            {recovered.map((r) => fmt(r.durationSeconds)).join(', ')}).
          </Text>
          <Pressable onPress={() => setRecovered([])}>
            <Text style={styles.link}>OK</Text>
          </Pressable>
        </View>
      )}

      <View style={styles.center}>
        <Text style={styles.timer}>{fmt(elapsed)}</Text>
        <View style={styles.wave} accessibilityLabel="Input level">
          {levels.map((l, i) => (
            <View key={i} style={[styles.bar, { height: 4 + l * 56, opacity: recording ? 1 : 0.3 }]} />
          ))}
        </View>
        <Text style={styles.saved}>
          {phase === 'idle' ? ' ' : `✓ Saved on your phone · ${fmt(savedSeconds)}`}
        </Text>
        {paused && <Text style={styles.warn}>Paused{state?.pauseReason === 'interruption' ? ' for a call' : ''}. Tap Resume.</Text>}
        {warning && <Text style={styles.warn}>{warning}</Text>}

        <Pressable
          onPress={onRecordPress}
          accessibilityRole="button"
          accessibilityLabel={phase === 'idle' ? 'Start recording' : 'Stop recording'}
          hitSlop={12}
          style={[styles.record, phase !== 'idle' && styles.recordActive]}>
          <View style={phase === 'idle' ? styles.dot : styles.square} />
        </Pressable>

        {phase !== 'idle' && (
          <Pressable onPress={() => run(() => (paused ? Recorder.resume() : Recorder.pause()))} hitSlop={12}>
            <Text style={styles.link}>{paused ? 'Resume' : 'Pause'}</Text>
          </Pressable>
        )}
      </View>

      <FlatList
        style={styles.list}
        data={recordings}
        keyExtractor={(r) => r.id}
        renderItem={({ item }) => (
          <Text style={styles.row}>
            {new Date(item.createdAt).toLocaleTimeString()} · {fmt(item.durationSeconds)} · {item.state} ·{' '}
            {item.chunks.filter((c) => c.status === 'encoded' || c.status === 'uploaded').length}/{item.chunks.length} encoded
          </Text>
        )}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: '#faf7f2' },
  banner: { margin: 16, padding: 12, borderRadius: 10, backgroundColor: '#e8f3ec', flexDirection: 'row', gap: 12, alignItems: 'center' },
  bannerText: { flex: 1, color: '#1d1b18' },
  center: { alignItems: 'center', paddingTop: 48, gap: 16 },
  timer: { fontSize: 48, fontVariant: ['tabular-nums'], color: '#1d1b18' },
  wave: { flexDirection: 'row', alignItems: 'center', height: 64, gap: 3 },
  bar: { width: 4, borderRadius: 2, backgroundColor: '#d9481c' },
  saved: { color: '#2f7d4f', fontSize: 15 },
  warn: { color: '#b4501c', fontSize: 15, textAlign: 'center', paddingHorizontal: 24 },
  record: { width: 96, height: 96, borderRadius: 48, backgroundColor: '#d9481c', alignItems: 'center', justifyContent: 'center', marginTop: 16 },
  recordActive: { backgroundColor: '#1d1b18' },
  dot: { width: 36, height: 36, borderRadius: 18, backgroundColor: '#fff' },
  square: { width: 32, height: 32, borderRadius: 6, backgroundColor: '#d9481c' },
  link: { color: '#d9481c', fontSize: 17, fontWeight: '600', padding: 8 },
  list: { marginTop: 24, paddingHorizontal: 16 },
  row: { paddingVertical: 8, color: '#6b645a', fontSize: 14 },
});
