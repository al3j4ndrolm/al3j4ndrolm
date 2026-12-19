import * as ImagePicker from 'expo-image-picker';
import { router } from 'expo-router';
import { SymbolView } from 'expo-symbols';
import { useRef, useState } from 'react';
import {
  ActionSheetIOS,
  Alert,
  Image,
  Linking,
  Modal,
  Platform,
  Pressable,
  ScrollView,
  Text,
  View,
  useWindowDimensions,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { FadeIn } from '../../components/motion';
import { Button, Row, Txt, tap } from '../../components/ui';
import { useStore } from '../../lib/store';
import { fonts, MARGIN, radius, useTheme } from '../../lib/theme';
import { photoUri, setPendingPhoto, useWall, type WallEntry } from '../../lib/wall';

const GAP = 16;
const FRAME = 8; // polaroid border
const isIOS = Platform.OS === 'ios';
const isWeb = Platform.OS === 'web';

type Choice = 'library' | 'camera' | 'note';

export default function Why() {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const { width } = useWindowDimensions();
  const entries = useWall((s) => s.entries);
  const addNote = useWall((s) => s.addNote);
  const remove = useWall((s) => s.remove);
  const reasons = useStore((s) => s.profile.reasons);
  const [sheetOpen, setSheetOpen] = useState(false);
  // Measured card heights (keyed by id and width) keep the two columns truly balanced.
  const [measured, setMeasured] = useState<Record<string, number>>({});
  const busy = useRef(false);

  const colWidth = Math.floor((Math.min(width, 700) - MARGIN * 2 - GAP) / 2);
  const columns = layout(entries, colWidth, measured);
  const onMeasure = (key: string, h: number) => setMeasured((m) => (Math.abs((m[key] ?? 0) - h) < 1 ? m : { ...m, [key]: h }));
  const unusedReasons = reasons.filter((r) => !entries.some((e) => e.kind === 'note' && e.text === r));

  const run = async (choice: Choice) => {
    if (busy.current) return;
    busy.current = true;
    try {
      if (choice === 'note') {
        router.push({ pathname: '/why-new', params: { kind: 'note' } });
        return;
      }
      if (choice === 'camera') {
        const perm = await ImagePicker.requestCameraPermissionsAsync();
        if (!perm.granted) {
          Alert.alert('Camera access is off', 'Allow camera access for Clearstreak in Settings.', [
            { text: 'Cancel', style: 'cancel' },
            { text: 'Open Settings', onPress: () => Linking.openSettings() },
          ]);
          return;
        }
      }
      const options: ImagePicker.ImagePickerOptions = { mediaTypes: ['images'], quality: 0.8, base64: isWeb };
      const res = choice === 'camera' ? await ImagePicker.launchCameraAsync(options) : await ImagePicker.launchImageLibraryAsync(options);
      if (res.canceled || !res.assets?.[0]) return;
      const a = res.assets[0];
      const uri = isWeb && a.base64 ? `data:${a.mimeType ?? 'image/jpeg'};base64,${a.base64}` : a.uri;
      setPendingPhoto({ uri, aspect: a.width && a.height ? a.width / a.height : 0.8 });
      router.push({ pathname: '/why-new', params: { kind: 'photo' } });
    } catch (e) {
      Alert.alert('Couldn’t open that', e instanceof Error ? e.message : 'Please try again.');
    } finally {
      busy.current = false;
    }
  };

  const openAdd = () => {
    tap();
    if (isIOS) {
      ActionSheetIOS.showActionSheetWithOptions(
        { options: ['Choose photo', 'Take photo', 'Write a note', 'Cancel'], cancelButtonIndex: 3, userInterfaceStyle: undefined },
        (i) => {
          if (i < 3) run((['library', 'camera', 'note'] as const)[i]);
        },
      );
    } else {
      setSheetOpen(true);
    }
  };

  const confirmDelete = (entry: WallEntry) => {
    const doDelete = () => remove(entry.id);
    if (isWeb) {
      if (typeof window !== 'undefined' && window.confirm('Remove this from your wall?')) doDelete();
      return;
    }
    const ask = () =>
      Alert.alert('Remove from your wall?', undefined, [
        { text: 'Cancel', style: 'cancel' },
        { text: 'Remove', style: 'destructive', onPress: doDelete },
      ]);
    if (isIOS) {
      ActionSheetIOS.showActionSheetWithOptions({ options: ['Remove', 'Cancel'], destructiveButtonIndex: 0, cancelButtonIndex: 1 }, (i) => {
        if (i === 0) ask();
      });
    } else ask();
  };

  return (
    <View style={{ flex: 1, backgroundColor: t.bg }}>
      <ScrollView
        contentContainerStyle={{ flexGrow: 1, paddingTop: insets.top + 16, paddingHorizontal: MARGIN, paddingBottom: insets.bottom + 96 }}
        showsVerticalScrollIndicator={false}
      >
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
          <Txt variant="display">Why</Txt>
          <Pressable
            onPress={openAdd}
            accessibilityRole="button"
            accessibilityLabel="Add to your wall"
            hitSlop={6}
            style={({ pressed }) => ({
              width: 44,
              height: 44,
              borderRadius: 22,
              alignItems: 'center',
              justifyContent: 'center',
              backgroundColor: t.surface,
              opacity: pressed ? 0.6 : 1,
            })}
          >
            {isIOS ? (
              <SymbolView name="plus" size={18} tintColor={t.ink} weight="medium" style={{ width: 18, height: 18 }} />
            ) : (
              <Text style={{ fontSize: 24, lineHeight: 26, color: t.ink, textAlign: 'center' }}>+</Text>
            )}
          </Pressable>
        </View>
        <Txt tone="secondary" style={{ marginTop: 8 }}>
          {entries.length ? 'What you’re doing this for.' : 'Pin the people, places and promises that keep you going.'}
        </Txt>

        {entries.length === 0 ? (
          <EmptyState reasons={unusedReasons} onAddReason={addNote} onAdd={openAdd} />
        ) : (
          <View style={{ flexDirection: 'row', gap: GAP, marginTop: 28, alignItems: 'flex-start' }}>
            {columns.map((col, ci) => (
              <View key={ci} style={{ width: colWidth, gap: GAP + 4 }}>
                {col.map(({ entry, index }) => (
                  <FadeIn key={entry.id} delay={Math.min(index, 8) * 40} rise={10}>
                    <WallCard
                      entry={entry}
                      width={colWidth}
                      tilt={TILTS[index % TILTS.length]}
                      onLongPress={() => confirmDelete(entry)}
                      onHeight={(h) => onMeasure(`${entry.id}:${colWidth}`, h)}
                    />
                  </FadeIn>
                ))}
              </View>
            ))}
          </View>
        )}
      </ScrollView>

      {!isIOS && (
        <Modal visible={sheetOpen} transparent animationType="fade" onRequestClose={() => setSheetOpen(false)}>
          <Pressable style={{ flex: 1, justifyContent: 'flex-end', backgroundColor: 'rgba(0,0,0,0.3)' }} onPress={() => setSheetOpen(false)}>
            <View style={{ backgroundColor: t.bg, borderTopLeftRadius: 28, borderTopRightRadius: 28, paddingHorizontal: MARGIN, paddingTop: 16, paddingBottom: insets.bottom + 16 }}>
              {(
                [
                  ['library', 'Choose photo'],
                  ['camera', 'Take photo'],
                  ['note', 'Write a note'],
                ] as const
              ).map(([k, label], i) => (
                <Row
                  key={k}
                  first={i === 0}
                  label={label}
                  onPress={() => {
                    setSheetOpen(false);
                    run(k);
                  }}
                />
              ))}
              <Button title="Cancel" kind="plain" onPress={() => setSheetOpen(false)} style={{ marginTop: 4 }} />
            </View>
          </Pressable>
        </Modal>
      )}
    </View>
  );
}

const TILTS = [-1.2, 0.8, 1.2, -0.8];

/** Estimated card height, used until the real height has been measured. */
function estimate(entry: WallEntry, colWidth: number) {
  if (entry.kind === 'photo') return FRAME + (colWidth - FRAME * 2) / entry.aspect + (entry.caption ? 52 : 28);
  const lines = Math.max(1, Math.round((entry.text.length * 8.4) / (colWidth - 36) + 0.35));
  return 52 + lines * 27;
}

/** Greedy masonry: each card goes to the currently shorter column, preserving order. */
function layout(entries: WallEntry[], colWidth: number, measured: Record<string, number>) {
  const cols: { entry: WallEntry; index: number }[][] = [[], []];
  const heights = [0, 0];
  entries.forEach((entry, index) => {
    const h = measured[`${entry.id}:${colWidth}`] ?? estimate(entry, colWidth);
    // Ties go to the right column, so a fresh wall starts left, right, left…
    const c = heights[0] < heights[1] || (heights[0] === heights[1] && index % 2 === 0) ? 0 : 1;
    cols[c].push({ entry, index });
    heights[c] += h + GAP;
  });
  return cols;
}

function Pin() {
  const t = useTheme();
  return <View style={{ alignSelf: 'center', width: 8, height: 8, borderRadius: 4, backgroundColor: t.accent, opacity: 0.55 }} />;
}

export function WallCard({
  entry,
  width,
  tilt = 0,
  onLongPress,
  onHeight,
}: {
  entry: WallEntry;
  width: number;
  tilt?: number;
  onLongPress?: () => void;
  onHeight?: (h: number) => void;
}) {
  const t = useTheme();
  const shadow = { boxShadow: '0px 6px 18px rgba(28,28,26,0.07), 0px 1px 2px rgba(28,28,26,0.05)' };
  return (
    <Pressable
      onLongPress={onLongPress}
      onLayout={onHeight ? (e) => onHeight(e.nativeEvent.layout.height) : undefined}
      delayLongPress={350}
      accessibilityRole="image"
      accessibilityLabel={entry.kind === 'note' ? entry.text : entry.caption || 'Photo'}
      accessibilityHint="Long press to remove"
      style={({ pressed }) => [
        {
          width,
          backgroundColor: t.surface,
          borderRadius: radius.md,
          borderCurve: 'continuous',
          transform: [{ rotate: `${tilt}deg` }, { scale: pressed ? 0.98 : 1 }],
        },
        shadow,
      ]}
    >
      {entry.kind === 'photo' ? (
        <View style={{ padding: FRAME }}>
          <Image
            source={{ uri: photoUri(entry) }}
            style={{ width: width - FRAME * 2, height: (width - FRAME * 2) / entry.aspect, borderRadius: radius.md - FRAME, backgroundColor: t.track }}
            resizeMode="cover"
          />
          <View style={{ minHeight: 20, justifyContent: 'center', paddingTop: entry.caption ? 10 : 0, paddingHorizontal: 4, paddingBottom: entry.caption ? 6 : 0 }}>
            {!!entry.caption && (
              <Txt style={{ fontFamily: fonts.serifItalic, fontSize: 17, lineHeight: 22 }} numberOfLines={3}>
                {entry.caption}
              </Txt>
            )}
          </View>
        </View>
      ) : (
        <View style={{ paddingHorizontal: 18, paddingTop: 14, paddingBottom: 20 }}>
          <Pin />
          <Txt style={{ fontFamily: fonts.serifItalic, fontSize: 21, lineHeight: 27, marginTop: 10 }}>{entry.text}</Txt>
        </View>
      )}
    </Pressable>
  );
}

function EmptyState({ reasons, onAddReason, onAdd }: { reasons: string[]; onAddReason: (r: string) => void; onAdd: () => void }) {
  const t = useTheme();
  return (
    <View style={{ flex: 1, justifyContent: 'center', paddingVertical: 40 }}>
      <Txt variant="display" style={{ fontFamily: fonts.serifItalic }}>
        What are you doing this for?
      </Txt>
      <Txt tone="secondary" style={{ marginTop: 12 }}>
        A face, a place, a promise. Pin it here, and we’ll show it to you when a craving hits.
      </Txt>

      {reasons.length > 0 && (
        <>
          <Txt variant="overline" tone="secondary" style={{ marginTop: 32, marginBottom: 12 }}>
            From your answers
          </Txt>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 10 }}>
            {reasons.map((r) => (
              <Pressable
                key={r}
                onPress={() => {
                  tap();
                  onAddReason(r);
                }}
                accessibilityRole="button"
                accessibilityLabel={`Pin “${r}”`}
                style={({ pressed }) => ({
                  minHeight: 44,
                  flexDirection: 'row',
                  alignItems: 'center',
                  gap: 8,
                  paddingHorizontal: 16,
                  borderRadius: radius.pill,
                  backgroundColor: t.surface,
                  opacity: pressed ? 0.6 : 1,
                })}
              >
                <Txt tone="accent" style={{ fontSize: 17, lineHeight: 20 }}>
                  +
                </Txt>
                <Txt style={{ fontFamily: fonts.serifItalic, fontSize: 19, lineHeight: 24 }}>{r}</Txt>
              </Pressable>
            ))}
          </View>
        </>
      )}

      <Button title="Add a photo or note" onPress={onAdd} style={{ marginTop: 32 }} />
    </View>
  );
}
