import AsyncStorage from '@react-native-async-storage/async-storage';
import { Directory, File, Paths } from 'expo-file-system';
import { Platform } from 'react-native';
import { create } from 'zustand';
import { createJSONStorage, persist } from 'zustand/middleware';

/**
 * "Why I'm doing this" wall: photos and notes, kept only on this device.
 *
 * Photos are copied into the app's Documents/wall folder, because picker URIs are temporary.
 * We store the file NAME, not the absolute path: iOS changes the app container path on
 * updates and reinstalls, so absolute file:// URIs go stale.
 */
export type WallEntry =
  | { id: string; kind: 'photo'; file: string; aspect: number; caption: string; createdAt: number }
  | { id: string; kind: 'note'; text: string; createdAt: number };

type WallState = {
  entries: WallEntry[];
  addNote: (text: string) => void;
  addPhoto: (sourceUri: string, aspect: number, caption: string) => Promise<void>;
  remove: (id: string) => void;
};

const isWeb = Platform.OS === 'web';
const newId = () => `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`;

function wallDir() {
  const dir = new Directory(Paths.document, 'wall');
  if (!dir.exists) dir.create({ intermediates: true });
  return dir;
}

/** Resolves a photo entry to a displayable URI. On web the "file" is the data URI itself. */
export function photoUri(entry: Extract<WallEntry, { kind: 'photo' }>) {
  if (isWeb) return entry.file;
  return new File(Paths.document, 'wall', entry.file).uri;
}

async function persistImage(sourceUri: string, id: string): Promise<string> {
  if (isWeb) return sourceUri;
  const ext = (sourceUri.split('?')[0].split('.').pop() ?? 'jpg').toLowerCase();
  const name = `${id}.${ext.length <= 4 ? ext : 'jpg'}`;
  await new File(sourceUri).copy(new File(wallDir(), name));
  return name;
}

function deleteImage(file: string) {
  if (isWeb) return;
  try {
    const f = new File(Paths.document, 'wall', file);
    if (f.exists) f.delete();
  } catch {
    // Already gone; nothing to clean up.
  }
}

/**
 * The photo just picked, handed to the composer in memory (a data URI on web is far too long
 * for route params).
 */
export type PendingPhoto = { uri: string; aspect: number };
let pending: PendingPhoto | null = null;
export const setPendingPhoto = (p: PendingPhoto | null) => {
  pending = p;
};
export const getPendingPhoto = () => pending;

export const useWall = create<WallState>()(
  persist(
    (set, get) => ({
      entries: [],

      addNote: (text) => {
        const clean = text.trim();
        if (!clean) return;
        set({ entries: [{ id: newId(), kind: 'note', text: clean, createdAt: Date.now() }, ...get().entries] });
      },

      addPhoto: async (sourceUri, aspect, caption) => {
        const id = newId();
        const file = await persistImage(sourceUri, id);
        const safeAspect = Number.isFinite(aspect) && aspect > 0 ? Math.min(2, Math.max(0.5, aspect)) : 0.8;
        set({ entries: [{ id, kind: 'photo', file, aspect: safeAspect, caption: caption.trim(), createdAt: Date.now() }, ...get().entries] });
      },

      remove: (id) => {
        const entry = get().entries.find((e) => e.id === id);
        if (entry?.kind === 'photo') deleteImage(entry.file);
        set({ entries: get().entries.filter((e) => e.id !== id) });
      },
    }),
    {
      name: 'clearstreak-wall-v1',
      version: 1,
      storage: createJSONStorage(() => AsyncStorage),
      partialize: ({ entries }) => ({ entries }),
    },
  ),
);
