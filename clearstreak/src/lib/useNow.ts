import { useEffect, useState } from 'react';
import { useIsFocused } from 'expo-router';

/** Current time, ticking every `intervalMs` while the screen is focused. */
export function useNow(intervalMs = 1000) {
  const focused = useIsFocused();
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!focused) return;
    const tick = () => setNow(Date.now());
    const first = setTimeout(tick, 0); // refresh immediately on refocus
    const t = setInterval(tick, intervalMs);
    return () => {
      clearTimeout(first);
      clearInterval(t);
    };
  }, [focused, intervalMs]);
  return now;
}
