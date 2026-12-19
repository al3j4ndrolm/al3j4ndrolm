import Constants from 'expo-constants';
import * as LocalAuthentication from 'expo-local-authentication';
import * as StoreReview from 'expo-store-review';
import * as WebBrowser from 'expo-web-browser';
import type { ReactNode } from 'react';
import { Alert, Linking, Pressable, ScrollView, Switch, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Card, Chip, Txt } from '../../components/ui';
import { MANAGE_SUBSCRIPTIONS_URL, PRIVACY_URL, SUPPORT_EMAIL, TERMS_URL } from '../../lib/config';
import { requestNotificationPermission } from '../../lib/notifications';
import { restorePurchases } from '../../lib/purchases';
import { useStore } from '../../lib/store';
import { colors } from '../../lib/theme';

const TIMES = [8, 12, 18, 21];
const fmtHour = (h: number) => `${h % 12 || 12} ${h < 12 ? 'AM' : 'PM'}`;

export default function Settings() {
  const insets = useSafeAreaInsets();
  const settings = useStore((s) => s.settings);
  const update = useStore((s) => s.updateSettings);
  const resetAll = useStore((s) => s.resetAll);

  const toggleReminders = async (on: boolean) => {
    if (on && !(await requestNotificationPermission())) {
      Alert.alert('Notifications are off', 'Enable notifications for Clearstreak in iOS Settings.', [
        { text: 'Cancel', style: 'cancel' },
        { text: 'Open Settings', onPress: () => Linking.openSettings() },
      ]);
      return;
    }
    update({ remindersOn: on });
  };

  const toggleLock = async (on: boolean) => {
    if (on) {
      const ok = (await LocalAuthentication.hasHardwareAsync()) && (await LocalAuthentication.isEnrolledAsync());
      if (!ok) {
        Alert.alert('Face ID not set up', 'Set up Face ID or a passcode in iOS Settings first.');
        return;
      }
      const res = await LocalAuthentication.authenticateAsync({ promptMessage: 'Turn on app lock' });
      if (!res.success) return;
    }
    update({ lockEnabled: on });
  };

  const restore = async () => {
    try {
      const ok = await restorePurchases();
      Alert.alert(ok ? 'Restored' : 'Nothing to restore', ok ? 'Your subscription is active.' : 'No active subscription was found.');
    } catch (e) {
      Alert.alert('Restore failed', e instanceof Error ? e.message : 'Please try again.');
    }
  };

  const confirmReset = () =>
    Alert.alert('Erase all data?', 'This deletes your streak, history and answers from this device. It cannot be undone.', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Erase', style: 'destructive', onPress: resetAll },
    ]);

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: colors.bg }}
      contentContainerStyle={{ paddingTop: insets.top + 12, paddingHorizontal: 20, paddingBottom: insets.bottom + 100 }}
    >
      <Txt variant="title">Settings</Txt>

      <Section title="Reminders">
        <Row label="Daily check-in">
          <Switch value={settings.remindersOn} onValueChange={toggleReminders} trackColor={{ true: colors.accent }} />
        </Row>
        {settings.remindersOn && (
          <View style={{ flexDirection: 'row', gap: 8, flexWrap: 'wrap', paddingTop: 4, paddingBottom: 8 }}>
            {TIMES.map((h) => (
              <Chip key={h} label={fmtHour(h)} selected={settings.reminderHour === h} onPress={() => update({ reminderHour: h })} />
            ))}
          </View>
        )}
      </Section>

      <Section title="Privacy">
        <Row label="Face ID lock">
          <Switch value={settings.lockEnabled} onValueChange={toggleLock} trackColor={{ true: colors.accent }} />
        </Row>
        <Txt variant="small" style={{ paddingBottom: 8 }}>
          Everything stays on this device. No account, no tracking.
        </Txt>
      </Section>

      <Section title="Subscription">
        <Link label="Manage subscription" onPress={() => Linking.openURL(MANAGE_SUBSCRIPTIONS_URL)} />
        <Link label="Restore purchases" onPress={restore} />
      </Section>

      <Section title="About">
        <Link label="Rate Clearstreak" onPress={() => StoreReview.requestReview()} />
        <Link label="Contact support" onPress={() => Linking.openURL(`mailto:${SUPPORT_EMAIL}?subject=Clearstreak`)} />
        <Link label="Privacy policy" onPress={() => WebBrowser.openBrowserAsync(PRIVACY_URL)} />
        <Link label="Terms of use" onPress={() => WebBrowser.openBrowserAsync(TERMS_URL)} />
      </Section>

      <Section title="Data">
        <Link label="Erase all data" danger onPress={confirmReset} />
      </Section>

      <Txt variant="small" style={{ textAlign: 'center', marginTop: 24 }}>
        Clearstreak {Constants.expoConfig?.version}
      </Txt>
    </ScrollView>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <View style={{ marginTop: 22 }}>
      <Txt variant="small" style={{ marginBottom: 8, letterSpacing: 1, fontWeight: '700' }}>
        {title.toUpperCase()}
      </Txt>
      <Card style={{ paddingVertical: 4 }}>{children}</Card>
    </View>
  );
}

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingVertical: 10 }}>
      <Txt>{label}</Txt>
      {children}
    </View>
  );
}

function Link({ label, onPress, danger }: { label: string; onPress: () => void; danger?: boolean }) {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => ({ paddingVertical: 14, opacity: pressed ? 0.6 : 1 })}>
      <Txt style={{ color: danger ? colors.danger : colors.text }}>{label}</Txt>
    </Pressable>
  );
}
