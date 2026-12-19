import { type AudioPlayer, createAudioPlayer, setAudioModeAsync } from 'expo-audio';
import { Platform } from 'react-native';
import { useStore } from './store';

/** Original, synthesized UI sounds (see ENHANCEMENTS.md). Each is under one second. */
const SOURCES = {
  resisted: require('../../assets/sounds/resisted.m4a'),
  milestone: require('../../assets/sounds/milestone.m4a'),
  breath: require('../../assets/sounds/breath.m4a'),
  tap: require('../../assets/sounds/tap.m4a'),
} as const;

export type SoundName = keyof typeof SOURCES;

const VOLUME: Record<SoundName, number> = { resisted: 0.7, milestone: 0.75, breath: 0.45, tap: 0.5 };

const players: Partial<Record<SoundName, AudioPlayer>> = {};
let modeSet = false;

function player(name: SoundName) {
  if (!modeSet) {
    modeSet = true;
    // Ambient behaviour: obeys the silent switch and mixes with the user's music instead of stopping it.
    setAudioModeAsync({ playsInSilentMode: false, interruptionMode: 'mixWithOthers', shouldPlayInBackground: false }).catch(() => {});
  }
  let p = players[name];
  if (!p) {
    p = createAudioPlayer(SOURCES[name]);
    p.volume = VOLUME[name];
    players[name] = p;
  }
  return p;
}

/** Plays a UI sound if Sounds is on. No-op on web and never throws. */
export function play(name: SoundName) {
  if (Platform.OS === 'web' || !useStore.getState().settings.soundsOn) return;
  try {
    const p = player(name);
    p.seekTo(0).catch(() => {});
    p.play();
  } catch {
    // Sound is decoration: never let it break the flow.
  }
}
