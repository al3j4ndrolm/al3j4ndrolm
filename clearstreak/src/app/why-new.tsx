import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { Alert, Image, KeyboardAvoidingView, Pressable, ScrollView, TextInput, View, useWindowDimensions } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Hairline, Txt } from '../components/ui';
import { fonts, MARGIN, radius, useTheme } from '../lib/theme';
import { getPendingPhoto, setPendingPhoto, useWall } from '../lib/wall';

const NOTE_MAX = 200;
const CAPTION_MAX = 80;

/** Composer for a new wall entry: a photo with an optional caption, or a short note. */
export default function WhyNew() {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const { width } = useWindowDimensions();
  const { kind } = useLocalSearchParams<{ kind?: string }>();
  const isPhoto = kind === 'photo';
  const [photo] = useState(() => (isPhoto ? getPendingPhoto() : null));
  const [text, setText] = useState('');
  const [saving, setSaving] = useState(false);
  const addNote = useWall((s) => s.addNote);
  const addPhoto = useWall((s) => s.addPhoto);

  // A photo composer opened without a picked photo (e.g. state lost) has nothing to show.
  useEffect(() => {
    if (isPhoto && !photo) router.back();
  }, [isPhoto, photo]);

  const canSave = !saving && (isPhoto ? !!photo : text.trim().length > 0);

  const save = async () => {
    if (!canSave) return;
    setSaving(true);
    try {
      if (isPhoto && photo) {
        await addPhoto(photo.uri, photo.aspect, text);
        setPendingPhoto(null);
      } else {
        addNote(text);
      }
      router.back();
    } catch (e) {
      setSaving(false);
      Alert.alert('Couldn’t save', e instanceof Error ? e.message : 'Please try again.');
    }
  };

  const previewWidth = Math.min(width, 700) - MARGIN * 2;
  const previewHeight = photo ? Math.min(360, previewWidth / photo.aspect) : 0;

  return (
    <KeyboardAvoidingView behavior="padding" style={{ flex: 1, backgroundColor: t.bg }}>
      <View style={{ height: 56, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingHorizontal: MARGIN - 8, marginTop: 8 }}>
        <HeaderButton label="Cancel" onPress={() => router.back()} />
        <Txt variant="headline">{isPhoto ? 'New photo' : 'New note'}</Txt>
        <HeaderButton label={saving ? 'Saving…' : 'Save'} bold disabled={!canSave} onPress={save} />
      </View>
      <Hairline />

      <ScrollView
        contentContainerStyle={{ paddingHorizontal: MARGIN, paddingTop: 24, paddingBottom: insets.bottom + 24 }}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        {isPhoto && photo ? (
          <>
            <View style={{ backgroundColor: t.surface, borderRadius: radius.md, borderCurve: 'continuous', padding: 8 }}>
              <Image
                source={{ uri: photo.uri }}
                style={{ width: previewWidth - 16, height: previewHeight, borderRadius: radius.md - 8, backgroundColor: t.track }}
                resizeMode="cover"
              />
            </View>
            <TextInput
              value={text}
              onChangeText={setText}
              placeholder="Add a caption (optional)"
              placeholderTextColor={t.tertiary}
              maxLength={CAPTION_MAX}
              returnKeyType="done"
              onSubmitEditing={save}
              style={{ marginTop: 20, minHeight: 44, fontFamily: fonts.serifItalic, fontSize: 21, lineHeight: 26, color: t.ink }}
            />
            <Hairline />
          </>
        ) : (
          <>
            <TextInput
              value={text}
              onChangeText={setText}
              placeholder="I’m doing this because…"
              placeholderTextColor={t.tertiary}
              multiline
              autoFocus
              maxLength={NOTE_MAX}
              style={{
                minHeight: 180,
                fontFamily: fonts.serifItalic,
                fontSize: 26,
                lineHeight: 34,
                color: t.ink,
                textAlignVertical: 'top',
              }}
            />
            <Txt variant="footnote" tone="tertiary" style={{ textAlign: 'right', marginTop: 8 }}>
              {text.length}/{NOTE_MAX}
            </Txt>
          </>
        )}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

function HeaderButton({ label, onPress, bold, disabled }: { label: string; onPress: () => void; bold?: boolean; disabled?: boolean }) {
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      accessibilityRole="button"
      accessibilityState={{ disabled }}
      hitSlop={8}
      style={({ pressed }) => ({ minWidth: 64, minHeight: 44, paddingHorizontal: 8, justifyContent: 'center', opacity: disabled ? 0.35 : pressed ? 0.6 : 1 })}
    >
      <Txt variant={bold ? 'headline' : 'body'} style={{ textAlign: bold ? 'right' : 'left' }}>
        {label}
      </Txt>
    </Pressable>
  );
}
