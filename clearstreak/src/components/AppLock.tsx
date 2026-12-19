import * as LocalAuthentication from 'expo-local-authentication';
import { useCallback, useEffect, useRef, useState } from 'react';
import { AppState, Platform, StyleSheet, View } from 'react-native';
import { useStore } from '../lib/store';
import { colors } from '../lib/theme';
import { Button, Txt } from './ui';

/** Face ID privacy lock: covers the app on launch and whenever it returns from background. */
export function AppLock() {
  const enabled = useStore((s) => s.settings.lockEnabled) && Platform.OS !== 'web';
  const [locked, setLocked] = useState(enabled);
  const busy = useRef(false);

  const unlock = useCallback(async () => {
    if (busy.current) return;
    busy.current = true;
    try {
      const res = await LocalAuthentication.authenticateAsync({ promptMessage: 'Unlock Clearstreak' });
      if (res.success) setLocked(false);
    } finally {
      busy.current = false;
    }
  }, []);

  useEffect(() => {
    if (!enabled) return;
    if (locked) unlock();
    const sub = AppState.addEventListener('change', (state) => {
      if (state === 'background') setLocked(true);
      if (state === 'active') unlock();
    });
    return () => sub.remove();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled]);

  if (!enabled || !locked) return null;
  return (
    <View style={[StyleSheet.absoluteFill, styles.wrap]}>
      <Txt style={{ fontSize: 44 }}>🔒</Txt>
      <Txt variant="h2" style={{ marginTop: 12 }}>
        Clearstreak is locked
      </Txt>
      <Button title="Unlock" onPress={unlock} style={{ marginTop: 24, width: 200 }} />
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { backgroundColor: colors.bg, alignItems: 'center', justifyContent: 'center' },
});
