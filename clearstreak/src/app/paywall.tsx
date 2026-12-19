import * as WebBrowser from 'expo-web-browser';
import { useEffect, useState } from 'react';
import { Alert, Pressable, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Button, Card, Txt } from '../components/ui';
import { PRIVACY_URL, TERMS_URL } from '../lib/config';
import { money } from '../lib/format';
import { habitById } from '../lib/habits';
import { purchasesAvailable, restorePurchases, showPaywall, usePro } from '../lib/purchases';
import { useStore } from '../lib/store';
import { colors } from '../lib/theme';

/**
 * Hard paywall gate. The actual purchase UI is RevenueCat's remotely configured paywall,
 * so pricing, copy and layout can be A/B tested without an App Store release.
 */
export default function Paywall() {
  const insets = useSafeAreaInsets();
  const profile = useStore((s) => s.profile);
  const devUnlock = usePro((s) => s.devUnlock);
  const [busy, setBusy] = useState(false);
  const name = profile.habit === 'custom' ? profile.customName : habitById(profile.habit).label;
  const yearlySaved = (profile.costPerWeek / 7) * 365;

  const open = async () => {
    if (!purchasesAvailable) {
      if (__DEV__) devUnlock();
      else Alert.alert('Store unavailable', 'Please try again in a moment.');
      return;
    }
    setBusy(true);
    try {
      await showPaywall();
    } catch (e) {
      Alert.alert('Something went wrong', e instanceof Error ? e.message : 'Please try again.');
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    // Present right after onboarding, when intent is highest.
    if (purchasesAvailable) showPaywall().catch(() => {});
  }, []);

  const restore = async () => {
    setBusy(true);
    try {
      const ok = await restorePurchases();
      if (!ok) Alert.alert('Nothing to restore', 'No active subscription was found for this Apple ID.');
    } catch (e) {
      Alert.alert('Restore failed', e instanceof Error ? e.message : 'Please try again.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={{ flex: 1, backgroundColor: colors.bg, paddingTop: insets.top + 24, paddingBottom: insets.bottom + 12, paddingHorizontal: 22 }}>
      <View style={{ flex: 1, justifyContent: 'center' }}>
        <Txt style={{ fontSize: 56 }}>{habitById(profile.habit).emoji}</Txt>
        <Txt variant="title" style={{ marginTop: 12 }}>
          Your {profile.goalDays}-day plan to quit {name.toLowerCase()} is ready
        </Txt>
        <Txt variant="muted" style={{ marginTop: 10 }}>
          Unlock Clearstreak Pro to start your streak, use Urge SOS and see your trigger insights.
        </Txt>
        {yearlySaved > 0 && (
          <Card style={{ marginTop: 22 }}>
            <Txt variant="small">QUITTING SAVES YOU ABOUT</Txt>
            <Txt style={{ fontSize: 32, fontWeight: '800', color: colors.accent, marginTop: 4 }}>{money(yearlySaved)} / year</Txt>
          </Card>
        )}
      </View>
      <Button title={busy ? 'Loading…' : 'Continue'} onPress={open} disabled={busy} />
      {!purchasesAvailable && __DEV__ && (
        <Txt variant="small" style={{ textAlign: 'center', marginTop: 8 }}>
          Dev build without EXPO_PUBLIC_REVENUECAT_IOS_KEY: Continue unlocks for testing.
        </Txt>
      )}
      <View style={{ flexDirection: 'row', justifyContent: 'center', gap: 22, marginTop: 14 }}>
        <Link label="Restore" onPress={restore} />
        <Link label="Terms" onPress={() => WebBrowser.openBrowserAsync(TERMS_URL)} />
        <Link label="Privacy" onPress={() => WebBrowser.openBrowserAsync(PRIVACY_URL)} />
      </View>
    </View>
  );
}

function Link({ label, onPress }: { label: string; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} hitSlop={10}>
      <Txt variant="small" style={{ textDecorationLine: 'underline' }}>
        {label}
      </Txt>
    </Pressable>
  );
}
