import Constants from 'expo-constants';
import * as LocalAuthentication from 'expo-local-authentication';
import * as StoreReview from 'expo-store-review';
import * as WebBrowser from 'expo-web-browser';
import { Alert, Linking, ScrollView, Switch, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Group, Icon, Row, Txt, useSinglePress } from '../../components/ui';
import { MANAGE_SUBSCRIPTIONS_URL, PRIVACY_URL, SUPPORT_EMAIL, TERMS_URL } from '../../lib/config';
import { requestNotificationPermission } from '../../lib/notifications';
import { restorePurchases } from '../../lib/purchases';
import { useStore } from '../../lib/store';
import { MARGIN, useTheme } from '../../lib/theme';

const TIMES = [8, 12, 18, 21];
const fmtHour = (h: number) => `${h % 12 || 12}:00 ${h < 12 ? 'AM' : 'PM'}`;

export default function Settings() {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const settings = useStore((s) => s.settings);
  const update = useStore((s) => s.updateSettings);
  const resetAll = useStore((s) => s.resetAll);
  // One system prompt at a time: a second flick while Face ID / permission is up is ignored.
  const single = useSinglePress();
  const chevron = <Icon name="chevron.right" size={14} color={t.tertiary} weight="semibold" />;

  /** Any reminder toggle: turning one on asks for permission first, or points to iOS Settings. */
  const toggleNotify = (key: 'remindersOn' | 'riskNudges' | 'milestoneAlerts') => async (on: boolean) => {
    if (on && !(await requestNotificationPermission())) {
      Alert.alert('Notifications are off', 'Turn on notifications for Clearstreak in Settings.', [
        { text: 'Cancel', style: 'cancel' },
        { text: 'Open Settings', onPress: () => Linking.openSettings() },
      ]);
      return;
    }
    update({ [key]: on });
  };
  const notifySwitch = (key: 'remindersOn' | 'riskNudges' | 'milestoneAlerts') => (
    <Switch value={settings[key]} onValueChange={single(toggleNotify(key))} trackColor={{ true: t.accent }} />
  );

  const toggleLock = async (on: boolean) => {
    if (on) {
      const ok = (await LocalAuthentication.hasHardwareAsync()) && (await LocalAuthentication.isEnrolledAsync());
      if (!ok) {
        Alert.alert('Face ID isn’t set up', 'Set up Face ID or a passcode in Settings first.');
        return;
      }
      const res = await LocalAuthentication.authenticateAsync({ promptMessage: 'Turn on Face ID lock' });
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

  const confirmErase = () =>
    Alert.alert('Erase all data?', 'Your streak, history and answers will be permanently deleted from this iPhone.', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Erase', style: 'destructive', onPress: resetAll },
    ]);

  const pickTime = () =>
    Alert.alert('Reminder time', undefined, [
      ...TIMES.map((h) => ({ text: fmtHour(h), onPress: () => update({ reminderHour: h }) })),
      { text: 'Cancel', style: 'cancel' as const },
    ]);

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: t.bg }}
      contentContainerStyle={{ paddingTop: insets.top + 16, paddingHorizontal: MARGIN, paddingBottom: insets.bottom + 96 }}
      showsVerticalScrollIndicator={false}
    >
      <Txt variant="display">Settings</Txt>

      <Group title="Reminders" footer="Never more than two a day. Hard-moment heads-ups begin once you’ve logged a few urges.">
        <Row first label="Daily check-in" trailing={notifySwitch('remindersOn')} />
        {settings.remindersOn && <Row label="Time" detail={fmtHour(settings.reminderHour)} trailing={chevron} onPress={pickTime} />}
        <Row label="Hard moments" trailing={notifySwitch('riskNudges')} />
        <Row label="Milestones" trailing={notifySwitch('milestoneAlerts')} />
      </Group>

      <Group title="Feel" footer="Soft chimes for milestones, resisted urges and breathing. They follow your silent switch.">
        <Row first label="Sounds" trailing={<Switch value={settings.soundsOn} onValueChange={(on) => update({ soundsOn: on })} trackColor={{ true: t.accent }} />} />
      </Group>

      <Group title="Privacy" footer="Everything stays on this iPhone. No account, no tracking.">
        <Row first label="Face ID lock" trailing={<Switch value={settings.lockEnabled} onValueChange={single(toggleLock)} trackColor={{ true: t.accent }} />} />
      </Group>

      <Group title="Subscription">
        <Row first label="Manage subscription" trailing={chevron} onPress={() => Linking.openURL(MANAGE_SUBSCRIPTIONS_URL)} />
        <Row label="Restore purchases" trailing={chevron} onPress={restore} />
      </Group>

      <Group title="About">
        <Row first label="Rate Clearstreak" trailing={chevron} onPress={() => StoreReview.requestReview()} />
        <Row label="Contact support" trailing={chevron} onPress={() => Linking.openURL(`mailto:${SUPPORT_EMAIL}?subject=Clearstreak`)} />
        <Row label="Privacy policy" trailing={chevron} onPress={() => WebBrowser.openBrowserAsync(PRIVACY_URL)} />
        <Row label="Terms of use" trailing={chevron} onPress={() => WebBrowser.openBrowserAsync(TERMS_URL)} />
      </Group>

      <Group>
        <Row first label="Erase all data" danger onPress={confirmErase} />
      </Group>

      <View style={{ alignItems: 'center', marginTop: 32 }}>
        <Txt variant="footnote" tone="secondary">
          Clearstreak {Constants.expoConfig?.version}
        </Txt>
      </View>
    </ScrollView>
  );
}
