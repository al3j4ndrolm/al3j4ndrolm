import * as Haptics from 'expo-haptics';
import { SymbolView } from 'expo-symbols';
import { type ReactNode, useCallback, useRef, useState } from 'react';
import { Animated, Platform, Pressable, Text, type TextProps, type TextStyle, View, type ViewStyle } from 'react-native';
import { fonts, MARGIN, radius, useTheme } from '../lib/theme';
import { useReducedMotion } from '../lib/useReducedMotion';
import { PopIn } from './motion';

export const tap = () => {
  if (Platform.OS !== 'web') Haptics.selectionAsync();
};

const PRESS_COOLDOWN_MS = 500;

/**
 * Guards a handler against double taps: repeat presses are ignored while an async handler
 * is still running, and for a short cooldown after a sync one (navigation, logging).
 */
export function useSinglePress() {
  const busy = useRef(false);
  return useCallback(<A extends unknown[]>(fn: (...args: A) => unknown) => {
    return (...args: A) => {
      if (busy.current) return;
      busy.current = true;
      const release = () => {
        busy.current = false;
      };
      try {
        const result = fn(...args);
        if (result instanceof Promise) result.then(release, release);
        else setTimeout(release, PRESS_COOLDOWN_MS);
      } catch (e) {
        release();
        throw e;
      }
    };
  }, []);
}

/**
 * Type scale (HIG sizes). Display styles use the serif; UI text uses SF Pro.
 * Line heights are always set explicitly so large text never clips or overlaps.
 * Instrument Serif's glyph box is ~1.225em tall, so serif line heights are ≥ 1.25× the size.
 */
const type = {
  hero: { fontFamily: fonts.serif, fontSize: 112, lineHeight: 144, letterSpacing: -2 },
  display: { fontFamily: fonts.serif, fontSize: 40, lineHeight: 50, letterSpacing: -0.4 },
  title: { fontFamily: fonts.serif, fontSize: 32, lineHeight: 40, letterSpacing: -0.2 },
  number: { fontFamily: fonts.serif, fontSize: 30, lineHeight: 36 },
  headline: { fontSize: 17, lineHeight: 22, fontWeight: '600' },
  body: { fontSize: 17, lineHeight: 24 },
  callout: { fontSize: 15, lineHeight: 20 },
  footnote: { fontSize: 13, lineHeight: 18 },
  overline: { fontSize: 12, lineHeight: 16, fontWeight: '600', letterSpacing: 1.2, textTransform: 'uppercase' },
} satisfies Record<string, TextStyle>;

export type TypeVariant = keyof typeof type;

export function Txt({
  variant = 'body',
  tone = 'ink',
  style,
  ...rest
}: TextProps & { variant?: TypeVariant; tone?: 'ink' | 'secondary' | 'tertiary' | 'accent' | 'danger' }) {
  const t = useTheme();
  return <Text {...rest} style={[type[variant], { color: t[tone] }, style]} />;
}

type IconName = 'checkmark' | 'chevron.right' | 'chevron.left' | 'xmark' | 'lock.fill' | 'leaf' | 'wind' | 'chart.line.uptrend.xyaxis' | 'bell' | 'circle';
const webGlyph: Record<IconName, string> = {
  checkmark: '✓',
  'chevron.right': '›',
  'chevron.left': '‹',
  xmark: '✕',
  'lock.fill': '●',
  leaf: '•',
  wind: '•',
  'chart.line.uptrend.xyaxis': '•',
  bell: '•',
  circle: '○',
};

/** SF Symbols on iOS, a typographic glyph elsewhere (preview only). */
export function Icon({ name, size = 17, color, weight = 'regular' }: { name: IconName; size?: number; color: string; weight?: 'regular' | 'medium' | 'semibold' }) {
  if (Platform.OS === 'ios') return <SymbolView name={name} size={size} tintColor={color} weight={weight} style={{ width: size, height: size }} />;
  return (
    <View style={{ width: size, height: size, alignItems: 'center', justifyContent: 'center', overflow: 'visible' }} accessible={false}>
      <Text aria-hidden style={{ fontSize: size, lineHeight: Math.ceil(size * 1.4), color, textAlign: 'center' }}>
        {webGlyph[name]}
      </Text>
    </View>
  );
}

export function Button({
  title,
  onPress,
  kind = 'primary',
  disabled,
  style,
}: {
  title: string;
  /** May return a Promise: further presses are ignored until it settles. */
  onPress: () => void | Promise<unknown>;
  kind?: 'primary' | 'secondary' | 'plain';
  disabled?: boolean;
  style?: ViewStyle;
}) {
  const t = useTheme();
  const single = useSinglePress();
  const reduced = useReducedMotion();
  const [scale] = useState(() => new Animated.Value(1));
  const bg = kind === 'primary' ? t.ink : kind === 'secondary' ? t.track : 'transparent';
  const fg = kind === 'primary' ? t.onInk : kind === 'secondary' ? t.ink : t.secondary;
  // Physical press feel: a soft spring to 98% and back (opacity only with Reduce Motion).
  const springTo = (v: number) => {
    if (reduced || kind === 'plain') return;
    Animated.spring(scale, { toValue: v, speed: 40, bounciness: v === 1 ? 6 : 0, useNativeDriver: Platform.OS !== 'web' }).start();
  };
  return (
    <Animated.View style={[style, { transform: [{ scale }] }]}>
      <Pressable
        accessibilityRole="button"
        accessibilityState={{ disabled }}
        disabled={disabled}
        onPressIn={() => springTo(0.98)}
        onPressOut={() => springTo(1)}
        onPress={single(() => {
          tap();
          return onPress();
        })}
        style={({ pressed }) => ({
          height: kind === 'plain' ? 44 : 56,
          borderRadius: radius.pill,
          alignItems: 'center',
          justifyContent: 'center',
          paddingHorizontal: 24,
          backgroundColor: bg,
          opacity: disabled ? 0.3 : pressed ? 0.8 : 1,
        })}
      >
        <Text style={{ fontSize: 17, lineHeight: 22, fontWeight: kind === 'plain' ? '500' : '600', color: fg }}>{title}</Text>
      </Pressable>
    </Animated.View>
  );
}

/** Full-width list row with a hairline divider and optional trailing accessory. */
export function Row({
  label,
  onPress,
  selected,
  trailing,
  detail,
  first,
  inset = 0,
  danger,
}: {
  label: string;
  onPress?: () => void | Promise<unknown>;
  selected?: boolean;
  trailing?: ReactNode;
  detail?: string;
  first?: boolean;
  inset?: number;
  danger?: boolean;
}) {
  const t = useTheme();
  const single = useSinglePress();
  const content = (
    <View style={{ minHeight: 56, flexDirection: 'row', alignItems: 'center', paddingVertical: 14, gap: 12 }}>
      <Txt style={{ flex: 1, fontWeight: selected ? '600' : '400' }} tone={danger ? 'danger' : 'ink'}>
        {label}
      </Txt>
      {detail !== undefined && <Txt tone="secondary">{detail}</Txt>}
      {selected !== undefined && (
        <View style={{ width: 20, alignItems: 'center' }}>
          {selected && (
            <PopIn>
              <Icon name="checkmark" color={t.accent} weight="semibold" />
            </PopIn>
          )}
        </View>
      )}
      {trailing}
    </View>
  );
  return (
    <View style={{ borderTopWidth: first ? 0 : 1, borderTopColor: t.hairline, marginLeft: inset }}>
      {onPress ? (
        <Pressable
          accessibilityRole={selected !== undefined ? 'checkbox' : 'button'}
          accessibilityState={selected !== undefined ? { checked: selected } : undefined}
          onPress={single(() => {
            tap();
            return onPress();
          })}
          style={({ pressed }) => ({ opacity: pressed ? 0.5 : 1, marginLeft: -inset, paddingLeft: inset })}
        >
          {content}
        </Pressable>
      ) : (
        content
      )}
    </View>
  );
}

/** iOS inset-grouped section. */
export function Group({ title, children, footer }: { title?: string; children: ReactNode; footer?: string }) {
  const t = useTheme();
  return (
    <View style={{ marginTop: 32 }}>
      {title && (
        <Txt variant="overline" tone="secondary" style={{ marginBottom: 8 }}>
          {title}
        </Txt>
      )}
      <View style={{ backgroundColor: t.surface, borderRadius: radius.md, borderCurve: 'continuous', paddingHorizontal: 16 }}>{children}</View>
      {footer && (
        <Txt variant="footnote" tone="secondary" style={{ marginTop: 8 }}>
          {footer}
        </Txt>
      )}
    </View>
  );
}

export function Hairline({ style }: { style?: ViewStyle }) {
  const t = useTheme();
  return <View style={[{ height: 1, backgroundColor: t.hairline }, style]} />;
}

export function ProgressLine({ value, height = 3 }: { value: number; height?: number }) {
  const t = useTheme();
  const v = Math.min(1, Math.max(0, value));
  return (
    <View style={{ height, borderRadius: height, backgroundColor: t.track, overflow: 'hidden' }}>
      <View style={{ width: `${v * 100}%`, height, borderRadius: height, backgroundColor: t.accent }} />
    </View>
  );
}

/**
 * Row of 2–3 number + caption pairs between hairlines: equal-width, centered columns
 * divided by short vertical hairlines, so spacing reads as deliberate whatever the values.
 */
export function Metrics({ items }: { items: { value: string; label: string }[] }) {
  const t = useTheme();
  return (
    <View style={{ borderTopWidth: 1, borderBottomWidth: 1, borderColor: t.hairline, flexDirection: 'row', paddingVertical: 20 }}>
      {items.map((m, i) => (
        <View
          key={m.label}
          style={{ flex: 1, alignItems: 'center', borderLeftWidth: i === 0 ? 0 : 1, borderLeftColor: t.hairline, paddingHorizontal: 8 }}
        >
          <Txt variant="number" numberOfLines={1} adjustsFontSizeToFit>
            {m.value}
          </Txt>
          <Txt variant="footnote" tone="secondary" style={{ marginTop: 2 }} numberOfLines={1}>
            {m.label}
          </Txt>
        </View>
      ))}
    </View>
  );
}

export const screenPadding = { paddingHorizontal: MARGIN };
