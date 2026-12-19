import { type ReactNode, useEffect, useRef, useState } from 'react';
import { Animated, Easing, Platform, type StyleProp, View, type ViewStyle } from 'react-native';
import { useReducedMotion } from '../lib/useReducedMotion';

// The native driver is iOS/Android only; react-native-web animates in JS.
const native = Platform.OS !== 'web';
const easeOut = Easing.out(Easing.cubic);

/** Fades children in with a small rise. Remount (change `key`) to replay. */
export function FadeIn({
  children,
  delay = 0,
  rise = 8,
  duration = 380,
  style,
}: {
  children: ReactNode;
  delay?: number;
  rise?: number;
  duration?: number;
  style?: StyleProp<ViewStyle>;
}) {
  const reduced = useReducedMotion();
  const [p] = useState(() => new Animated.Value(0));
  useEffect(() => {
    const a = Animated.timing(p, { toValue: 1, duration: reduced ? 200 : duration, delay, easing: easeOut, useNativeDriver: native });
    a.start();
    return () => a.stop();
  }, [p, delay, duration, reduced]);
  const translateY = reduced ? 0 : p.interpolate({ inputRange: [0, 1], outputRange: [rise, 0] });
  return <Animated.View style={[style, { opacity: p, transform: [{ translateY }] }]}>{children}</Animated.View>;
}

/** Scales and fades a small element in on mount (checkmarks, badges). */
export function PopIn({ children }: { children: ReactNode }) {
  const reduced = useReducedMotion();
  const [p] = useState(() => new Animated.Value(reduced ? 1 : 0));
  useEffect(() => {
    if (reduced) return;
    const a = Animated.spring(p, { toValue: 1, speed: 22, bounciness: 9, useNativeDriver: native });
    a.start();
    return () => a.stop();
  }, [p, reduced]);
  const scale = p.interpolate({ inputRange: [0, 1], outputRange: [0.4, 1] });
  return <Animated.View style={{ opacity: p, transform: [{ scale }] }}>{children}</Animated.View>;
}

/** Counts a number up from 0 to `value` (ease-out). Renders through `render` so it can be formatted. */
export function CountUp({ value, duration = 900, delay = 150, render }: { value: number; duration?: number; delay?: number; render: (v: number) => ReactNode }) {
  const reduced = useReducedMotion();
  const [shown, setShown] = useState(reduced ? value : 0);
  useEffect(() => {
    if (reduced) {
      const id = requestAnimationFrame(() => setShown(value));
      return () => cancelAnimationFrame(id);
    }
    let raf = 0;
    const start = Date.now() + delay;
    const tick = () => {
      const k = Math.min(1, Math.max(0, (Date.now() - start) / duration));
      setShown(value * (1 - Math.pow(1 - k, 3)));
      if (k < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value, duration, delay, reduced]);
  return <>{render(shown)}</>;
}

/**
 * Odometer-style change: when `value` changes, the new content slides up into place.
 * The first render is static, so opening the app doesn't animate.
 */
export function Rolling({ value, children, height }: { value: string | number; children: ReactNode; height: number }) {
  const reduced = useReducedMotion();
  const [p] = useState(() => new Animated.Value(1));
  const first = useRef(true);
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    p.setValue(0);
    const a = Animated.timing(p, { toValue: 1, duration: reduced ? 200 : 520, easing: easeOut, useNativeDriver: native });
    a.start();
    return () => a.stop();
  }, [value, p, reduced]);
  const translateY = reduced ? 0 : p.interpolate({ inputRange: [0, 1], outputRange: [height * 0.45, 0] });
  return (
    <View style={{ height, overflow: 'hidden' }}>
      <Animated.View style={{ opacity: p, transform: [{ translateY }] }}>{children}</Animated.View>
    </View>
  );
}

/** Springy scale on a selection change (e.g. plan cards). */
export function useSelectSpring(selected: boolean) {
  const reduced = useReducedMotion();
  const [s] = useState(() => new Animated.Value(1));
  const prev = useRef(selected);
  useEffect(() => {
    if (prev.current === selected) return;
    prev.current = selected;
    if (!selected || reduced) return;
    s.setValue(0.97);
    const a = Animated.spring(s, { toValue: 1, speed: 18, bounciness: 10, useNativeDriver: native });
    a.start();
    return () => a.stop();
  }, [selected, s, reduced]);
  return s;
}

const PETALS = 6;

/**
 * Quiet celebration: one sage ring pulse plus a few petals drifting outward and fading.
 * Plays whenever `play` changes to a new non-null value. Never intercepts touches.
 */
export function Bloom({ play, color, size = 220 }: { play: number | null; color: string; size?: number }) {
  const reduced = useReducedMotion();
  const [p] = useState(() => new Animated.Value(0));
  const [active, setActive] = useState(false);
  useEffect(() => {
    if (play === null) return;
    const id = requestAnimationFrame(() => setActive(true));
    p.setValue(0);
    const a = Animated.timing(p, { toValue: 1, duration: reduced ? 600 : 1500, easing: Easing.out(Easing.quad), useNativeDriver: native });
    a.start(({ finished }) => finished && setActive(false));
    return () => {
      cancelAnimationFrame(id);
      a.stop();
    };
  }, [play, p, reduced]);

  if (!active) return null;
  const ringScale = p.interpolate({ inputRange: [0, 1], outputRange: [0.55, 1.35] });
  const ringOpacity = p.interpolate({ inputRange: [0, 0.15, 1], outputRange: [0, 0.55, 0] });
  return (
    <View pointerEvents="none" style={{ position: 'absolute', width: size, height: size, alignItems: 'center', justifyContent: 'center' }}>
      <Animated.View
        style={{
          position: 'absolute',
          width: size,
          height: size,
          borderRadius: size / 2,
          borderWidth: 2,
          borderColor: color,
          opacity: ringOpacity,
          transform: [{ scale: ringScale }],
        }}
      />
      {!reduced &&
        Array.from({ length: PETALS }, (_, i) => {
          const angle = (i / PETALS) * Math.PI * 2 - Math.PI / 2 + 0.3;
          const dist = size * 0.62;
          const tx = p.interpolate({ inputRange: [0, 1], outputRange: [0, Math.cos(angle) * dist] });
          const ty = p.interpolate({ inputRange: [0, 1], outputRange: [0, Math.sin(angle) * dist] });
          const o = p.interpolate({ inputRange: [0, 0.1, 0.7, 1], outputRange: [0, 0.9, 0.5, 0] });
          const rot = `${(angle * 180) / Math.PI + 90}deg`;
          return (
            <Animated.View
              key={i}
              style={{
                position: 'absolute',
                width: 8,
                height: 14,
                borderRadius: 6,
                backgroundColor: color,
                opacity: o,
                transform: [{ translateX: tx }, { translateY: ty }, { rotate: rot }],
              }}
            />
          );
        })}
    </View>
  );
}
