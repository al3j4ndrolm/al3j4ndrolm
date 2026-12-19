import * as LocalAuthentication from 'expo-local-authentication';
import { router } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import { AppState, Platform, StyleSheet, View } from 'react-native';
import { create } from 'zustand';
import { useStore } from '../lib/store';
import { useTheme } from '../lib/theme';
import { Button, Icon, Txt } from './ui';

/** Live lock state for code outside this component (e.g. notification taps wait for unlock). */
export const useAppLocked = create<{ locked: boolean }>(() => ({ locked: false }));

/** Face ID privacy lock: covers the app on launch and whenever it returns from background. */
export function AppLock() {
  const t = useTheme();
  const enabled = useStore((s) => s.settings.lockEnabled) && Platform.OS !== 'web';
  const [locked, setLockedState] = useState(enabled);
  // Mirrors `locked` for the AppState listener, which must not re-prompt once unlocked.
  const lockedRef = useRef(enabled);
  const busy = useRef(false);
  // Shown while inactive so the app-switcher snapshot never captures private content.
  const [covered, setCovered] = useState(false);

  const setLocked = useCallback((v: boolean) => {
    lockedRef.current = v;
    useAppLocked.setState({ locked: v });
    setLockedState(v);
  }, []);

  const unlock = useCallback(async () => {
    if (busy.current || !lockedRef.current) return;
    busy.current = true;
    try {
      const res = await LocalAuthentication.authenticateAsync({ promptMessage: 'Unlock Clearstreak' });
      if (res.success) setLocked(false);
    } finally {
      busy.current = false;
    }
  }, [setLocked]);

  useEffect(() => {
    // Publish the initial state before any parent effect (e.g. notification routing) reads it.
    useAppLocked.setState({ locked: enabled && lockedRef.current });
    if (!enabled) return;
    if (lockedRef.current) unlock();
    const sub = AppState.addEventListener('change', (state) => {
      setCovered(state !== 'active');
      if (state === 'background') {
        setLocked(true);
        // Natively presented sheets (SOS, slip, why) sit above this overlay; close them so
        // nothing private shows before Face ID succeeds.
        if (router.canDismiss()) router.dismissAll();
      }
      // The Face ID prompt itself sends the app inactive → active; only prompt when locked.
      if (state === 'active' && lockedRef.current) unlock();
    });
    return () => sub.remove();
  }, [enabled, unlock, setLocked]);

  if (!enabled || (!locked && !covered)) return null;
  if (!locked) return <View style={[StyleSheet.absoluteFill, { backgroundColor: t.bg }]} />;
  return (
    <View style={[StyleSheet.absoluteFill, { backgroundColor: t.bg, alignItems: 'center', justifyContent: 'center', gap: 16 }]}>
      <Icon name="lock.fill" size={28} color={t.secondary} />
      <Txt variant="title">Locked</Txt>
      <Button title="Unlock" onPress={unlock} style={{ marginTop: 8, width: 180 }} />
    </View>
  );
}
