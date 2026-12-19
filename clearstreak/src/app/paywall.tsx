import * as WebBrowser from 'expo-web-browser';
import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Alert, Animated, Modal, Pressable, ScrollView, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useSelectSpring } from '../components/motion';
import { Button, Icon, Txt, tap, useSinglePress } from '../components/ui';
import { PRIVACY_URL, TERMS_URL } from '../lib/config';
import { habitById } from '../lib/habits';
import { canNotify, TRIAL_REMINDER_LEAD_DAYS } from '../lib/notifications';
import { loadPaywall, type PaywallData, type Plan, purchase, restorePurchases } from '../lib/purchases';
import { useStore } from '../lib/store';
import { MARGIN, radius, useTheme } from '../lib/theme';

/**
 * Hard paywall at the end of onboarding, built on conversion evidence:
 * - personalized headline that names the user's habit and goal
 * - trial timeline with a reminder promise ("Blinkist" pattern)
 * - annual preselected with weekly equivalent and savings vs weekly as the anchor
 * - "No payment due now" reassurance under the CTA
 * - one-time exit offer if the user backs out of the App Store sheet
 * Prices and products come from RevenueCat, so they can be changed or A/B tested remotely.
 */
export default function Paywall() {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const profile = useStore((s) => s.profile);
  const exitOfferSeen = useStore((s) => s.exitOfferSeen);
  const markExitOfferSeen = useStore((s) => s.markExitOfferSeen);

  const [data, setData] = useState<PaywallData | null | 'error'>(null);
  const [selected, setSelected] = useState<Plan['id']>('annual');
  const [busy, setBusy] = useState(false);
  // One latch for buy, restore and claim: StoreKit flows must never overlap or double-fire.
  const single = useSinglePress();
  const [showExit, setShowExit] = useState(false);
  const [remindable, setRemindable] = useState(true);

  const name = profile.habit === 'custom' && profile.customName ? profile.customName.toLowerCase() : habitById(profile.habit).label.toLowerCase();

  const load = useCallback(() => {
    loadPaywall()
      .then((d) => setData(d ?? 'error'))
      .catch(() => setData('error'));
  }, []);

  useEffect(() => {
    load();
    canNotify().then(setRemindable);
  }, [load]);

  const buy = async (plan: Plan, isExitOffer = false) => {
    setBusy(true);
    try {
      const outcome = await purchase(plan);
      if (outcome === 'pending') {
        Alert.alert('Purchase pending', 'Your purchase is waiting for approval. Clearstreak unlocks as soon as it goes through.');
        return;
      }
      if (outcome === 'cancelled' && !isExitOffer && !exitOfferSeen && data && data !== 'error' && data.exitOffer) {
        markExitOfferSeen();
        setShowExit(true);
      }
    } catch (e) {
      Alert.alert('Purchase didn’t go through', e instanceof Error ? e.message : 'Please try again.');
    } finally {
      setBusy(false);
    }
  };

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

  if (data === null || data === 'error') {
    return (
      <View style={{ flex: 1, backgroundColor: t.bg, alignItems: 'center', justifyContent: 'center', padding: MARGIN, gap: 16 }}>
        {data === null ? (
          <ActivityIndicator color={t.secondary} />
        ) : (
          <>
            <Txt variant="title" style={{ textAlign: 'center' }}>
              Couldn’t load plans
            </Txt>
            <Txt tone="secondary" style={{ textAlign: 'center' }}>
              Check your connection and try again.
            </Txt>
            <Button title="Try again" kind="secondary" onPress={() => (setData(null), load())} style={{ alignSelf: 'stretch', marginTop: 8 }} />
            <FooterLink label="Restore purchases" onPress={single(restore)} />
          </>
        )}
      </View>
    );
  }

  const plan = data.plans.find((p) => p.id === selected) ?? data.plans[0];
  const trial = plan.trialDays;
  const cta = trial ? (trial === 7 ? 'Start my free week' : `Start my ${trial}-day free trial`) : 'Continue';

  return (
    <View style={{ flex: 1, backgroundColor: t.bg }}>
      <ScrollView
        contentContainerStyle={{ paddingTop: insets.top + 40, paddingHorizontal: MARGIN, paddingBottom: 24 }}
        showsVerticalScrollIndicator={false}
      >
        <Txt variant="overline" tone="accent">
          Clearstreak Pro
        </Txt>
        <Txt variant="display" style={{ marginTop: 12 }}>
          Your {profile.goalDays} days without {name} start today.
        </Txt>

        <Timeline
          style={{ marginTop: 32 }}
          steps={
            trial
              ? [
                  { title: 'Today', body: 'Full access to everything. No payment now.' },
                  {
                    title: `Day ${trial - TRIAL_REMINDER_LEAD_DAYS}`,
                    body: remindable ? 'We’ll remind you before your trial ends.' : 'Cancel anytime in Settings, in two taps.',
                  },
                  { title: `Day ${trial}`, body: `Your plan begins at ${plan.priceString}/${plan.unit}.` },
                ]
              : [
                  { title: 'Today', body: `Full access to everything for ${plan.priceString}.` },
                  { title: `Every ${plan.unit}`, body: 'Renews automatically. Cancel anytime in Settings.' },
                  { title: `Day ${profile.goalDays}`, body: 'You reach your first goal.' },
                ]
          }
        />

        <View style={{ marginTop: 32, gap: 12 }}>
          {data.plans.map((p) => (
            <PlanOption key={p.id} plan={p} selected={p.id === plan.id} savings={p.id === 'annual' ? data.savingsPercent : null} onPress={() => setSelected(p.id)} />
          ))}
        </View>

        <Txt variant="footnote" tone="secondary" style={{ marginTop: 20 }}>
          {trial
            ? `Free for ${trial} days, then ${plan.priceString} per ${plan.unit}. `
            : `${plan.priceString} per ${plan.unit}. `}
          Renews automatically unless cancelled at least 24 hours before the end of the current period. Manage or cancel anytime in your Apple ID settings.
        </Txt>
      </ScrollView>

      <View style={{ paddingHorizontal: MARGIN, paddingTop: 12, paddingBottom: insets.bottom + 8, borderTopWidth: 1, borderTopColor: t.hairline, backgroundColor: t.bg }}>
        <Button title={busy ? 'One moment…' : cta} onPress={single(() => buy(plan))} disabled={busy} />
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 6, marginTop: 10 }}>
          <Icon name="checkmark" size={13} color={t.secondary} weight="semibold" />
          <Txt variant="footnote" tone="secondary">
            {trial ? 'No payment due now' : 'Cancel anytime'}
          </Txt>
        </View>
        <View style={{ flexDirection: 'row', justifyContent: 'center', gap: 24, marginTop: 4 }}>
          <FooterLink label="Restore" onPress={single(restore)} />
          <FooterLink label="Terms" onPress={() => WebBrowser.openBrowserAsync(TERMS_URL)} />
          <FooterLink label="Privacy" onPress={() => WebBrowser.openBrowserAsync(PRIVACY_URL)} />
        </View>
      </View>

      {data.exitOffer && (
        <ExitOffer
          visible={showExit}
          offer={data.exitOffer}
          regular={data.plans.find((p) => p.id === 'annual') ?? null}
          busy={busy}
          onClaim={single(() => {
            setShowExit(false);
            return buy(data.exitOffer!, true);
          })}
          onDismiss={() => setShowExit(false)}
        />
      )}
    </View>
  );
}

function Timeline({ steps, style }: { steps: { title: string; body: string }[]; style?: object }) {
  const t = useTheme();
  return (
    <View style={style}>
      {steps.map((s, i) => {
        const last = i === steps.length - 1;
        return (
          <View key={s.title} style={{ flexDirection: 'row', gap: 16 }}>
            <View style={{ width: 12, alignItems: 'center' }}>
              <View
                style={{
                  width: 12,
                  height: 12,
                  marginTop: 5,
                  borderRadius: 6,
                  backgroundColor: i === 0 ? t.accent : t.bg,
                  borderWidth: 2,
                  borderColor: i === 0 ? t.accent : t.tertiary,
                }}
              />
              {!last && <View style={{ flex: 1, width: 2, marginVertical: 4, backgroundColor: t.track }} />}
            </View>
            <View style={{ flex: 1, paddingBottom: last ? 0 : 20 }}>
              <Txt variant="headline">{s.title}</Txt>
              <Txt variant="callout" tone="secondary" style={{ marginTop: 2 }}>
                {s.body}
              </Txt>
            </View>
          </View>
        );
      })}
    </View>
  );
}

function PlanOption({ plan, selected, savings, onPress }: { plan: Plan; selected: boolean; savings: number | null; onPress: () => void }) {
  const t = useTheme();
  const title = plan.unit === 'year' ? 'Yearly' : 'Weekly';
  const sub =
    plan.unit === 'year'
      ? plan.trialDays
        ? `${plan.trialDays} days free, then ${plan.priceString}/year`
        : `${plan.priceString} billed yearly`
      : 'Billed weekly';
  const right = plan.unit === 'year' && plan.perWeekString ? plan.perWeekString : plan.priceString;
  const scale = useSelectSpring(selected);
  return (
    <Animated.View style={{ transform: [{ scale }] }}>
      <Pressable
        accessibilityRole="radio"
        accessibilityState={{ checked: selected }}
        onPress={() => {
          tap();
          onPress();
        }}
        style={{
          flexDirection: 'row',
          alignItems: 'center',
          gap: 14,
          minHeight: 76,
          paddingHorizontal: 16,
          paddingVertical: 14,
          borderRadius: radius.md,
          borderCurve: 'continuous',
          backgroundColor: t.surface,
          borderWidth: 1.5,
          borderColor: selected ? t.ink : 'transparent',
        }}
      >
        <View
          style={{
            width: 22,
            height: 22,
            borderRadius: 11,
            borderWidth: selected ? 7 : 1.5,
            borderColor: selected ? t.ink : t.tertiary,
            backgroundColor: t.surface,
          }}
        />
        <View style={{ flex: 1 }}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <Txt variant="headline">{title}</Txt>
            {savings !== null && (
              <View style={{ backgroundColor: t.accentSoft, borderRadius: radius.pill, paddingHorizontal: 8, paddingVertical: 2 }}>
                <Txt variant="footnote" tone="accent" style={{ fontWeight: '600' }}>
                  Save {savings}%
                </Txt>
              </View>
            )}
          </View>
          <Txt variant="footnote" tone="secondary" style={{ marginTop: 2 }}>
            {sub}
          </Txt>
        </View>
        <View style={{ alignItems: 'flex-end' }}>
          <Txt variant="headline">{right}</Txt>
          <Txt variant="footnote" tone="secondary">
            per week
          </Txt>
        </View>
      </Pressable>
    </Animated.View>
  );
}

function ExitOffer({
  visible,
  offer,
  regular,
  busy,
  onClaim,
  onDismiss,
}: {
  visible: boolean;
  offer: Plan;
  regular: Plan | null;
  busy: boolean;
  onClaim: () => void;
  onDismiss: () => void;
}) {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const off = regular && regular.price > offer.price ? Math.round((1 - offer.price / regular.price) * 100) : null;
  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onDismiss}>
      <View style={{ flex: 1, justifyContent: 'flex-end', backgroundColor: 'rgba(0,0,0,0.35)' }}>
        <View
          style={{
            backgroundColor: t.bg,
            borderTopLeftRadius: 28,
            borderTopRightRadius: 28,
            borderCurve: 'continuous',
            paddingHorizontal: MARGIN,
            paddingTop: 32,
            paddingBottom: insets.bottom + 16,
          }}
        >
          <Txt variant="overline" tone="accent">
            A one-time offer
          </Txt>
          <Txt variant="display" style={{ marginTop: 12 }}>
            Your first year for {offer.priceString}.
          </Txt>
          <Txt tone="secondary" style={{ marginTop: 12 }}>
            {off ? `That’s ${off}% off, ` : ''}
            {offer.perWeekString ? `just ${offer.perWeekString} a week` : 'our lowest price'}
            {offer.trialDays ? `, with ${offer.trialDays} days free to start.` : '.'} You won’t see this offer again.
          </Txt>
          <Button title={offer.trialDays ? 'Claim offer and start free' : 'Claim offer'} onPress={onClaim} disabled={busy} style={{ marginTop: 28 }} />
          <Button title="No thanks" kind="plain" onPress={onDismiss} style={{ marginTop: 6 }} />
        </View>
      </View>
    </Modal>
  );
}

function FooterLink({ label, onPress }: { label: string; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} hitSlop={8} accessibilityRole="link" style={{ minHeight: 44, justifyContent: 'center' }}>
      <Txt variant="footnote" tone="secondary">
        {label}
      </Txt>
    </Pressable>
  );
}
