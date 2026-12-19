import * as LocalAuthentication from 'expo-local-authentication';
import { useCallback, useEffect, useRef, useState } from 'react';
import { AppState, Platform, StyleSheet, View } from 'react-native';
import { useStore } from '../lib/store';
import { useTheme } from '../lib/theme';
import { Button, Icon, Txt } from './ui';

/** Face ID privacy lock: covers the app on launch and whenever it returns from background. */
export function AppLock() {
  const t = useTheme();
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
    <View style={[StyleSheet.absoluteFill, { backgroundColor: t.bg, alignItems: 'center', justifyContent: 'center', gap: 16 }]}>
      <Icon name="lock.fill" size={28} color={t.secondary} />
      <Txt variant="title">Locked</Txt>
      <Button title="Unlock" onPress={unlock} style={{ marginTop: 8, width: 180 }} />
    </View>
  );
}
