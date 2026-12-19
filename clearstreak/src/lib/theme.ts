import { useColorScheme } from 'react-native';

/**
 * Calm, warm palette. One accent (sage), used only for progress and selection.
 * Primary actions use ink-on-paper, never a loud color.
 */
const light = {
  bg: '#F5F3EE',
  surface: '#FFFFFF',
  ink: '#1C1C1A',
  secondary: '#6F6B64',
  tertiary: '#A9A49B',
  hairline: 'rgba(28,28,26,0.10)',
  track: 'rgba(28,28,26,0.08)',
  accent: '#55775F',
  accentSoft: 'rgba(85,119,95,0.14)',
  onInk: '#F5F3EE',
  danger: '#B4493F',
};

const dark: typeof light = {
  bg: '#111110',
  surface: '#1B1B19',
  ink: '#F2EFE9',
  secondary: '#9D978E',
  tertiary: '#66625C',
  hairline: 'rgba(242,239,233,0.10)',
  track: 'rgba(242,239,233,0.10)',
  accent: '#9CBCA4',
  accentSoft: 'rgba(156,188,164,0.16)',
  onInk: '#111110',
  danger: '#E07A70',
};

export type Palette = typeof light;

export function useTheme(): Palette {
  return useColorScheme() === 'dark' ? dark : light;
}

/** Serif for display moments only; SF Pro (system) for everything else. */
export const fonts = {
  serif: 'InstrumentSerif_400Regular',
  serifItalic: 'InstrumentSerif_400Regular_Italic',
};

/** 8-pt grid. Screen margin follows iOS readable-content margins. */
export const space = { xs: 4, sm: 8, md: 16, lg: 24, xl: 32, xxl: 48 } as const;
export const MARGIN = 24;
export const radius = { sm: 12, md: 16, lg: 24, pill: 999 } as const;
