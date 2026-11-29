import React, { useState } from "react";
import {
  ActivityIndicator,
  Image,
  Linking,
  Pressable,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { WebView } from "react-native-webview";
import { Ionicons } from "@expo/vector-icons";
import * as Haptics from "expo-haptics";

export function extractYouTubeVideoId(
  url?: string | null,
  stats?: Record<string, string | number> | null
): string | null {
  const fromStats = stats?.youtube_video_id;
  if (typeof fromStats === "string" && /^[A-Za-z0-9_-]{11}$/.test(fromStats)) {
    return fromStats;
  }
  if (!url) return null;
  const patterns = [
    /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/shorts\/)([A-Za-z0-9_-]{11})/,
  ];
  for (const re of patterns) {
    const match = url.match(re);
    if (match?.[1]) return match[1];
  }
  return null;
}

interface Props {
  videoId: string;
  title: string;
  thumbnailUrl?: string;
}

export function YouTubeMobilePlayer({ videoId, title, thumbnailUrl }: Props) {
  const [playing, setPlaying] = useState(false);
  const [loading, setLoading] = useState(true);
  const poster = thumbnailUrl || `https://i.ytimg.com/vi/${videoId}/hqdefault.jpg`;
  const embedUrl = `https://www.youtube.com/embed/${videoId}?autoplay=1&playsinline=1&rel=0&modestbranding=1`;

  if (playing) {
    return (
      <View style={styles.container}>
        <WebView
          source={{
            uri: embedUrl,
            headers: { Referer: "https://tenups.vercel.app" },
          }}
          style={styles.webview}
          allowsFullscreenVideo
          allowsInlineMediaPlayback
          mediaPlaybackRequiresUserAction={false}
          javaScriptEnabled
          domStorageEnabled
          onLoadEnd={() => setLoading(false)}
        />
        {loading && (
          <View style={styles.loadingOverlay} pointerEvents="none">
            <ActivityIndicator color="#EF4444" size="large" />
          </View>
        )}
      </View>
    );
  }

  return (
    <Pressable
      onPress={() => {
        Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
        setPlaying(true);
      }}
      accessibilityLabel={`Play YouTube video: ${title}`}
      style={styles.container}
    >
      <Image source={{ uri: poster }} style={styles.poster} resizeMode="cover" />
      <View style={styles.scrim} />

      <View style={styles.topBadge}>
        <Ionicons name="logo-youtube" size={14} color="#EF4444" />
        <Text style={styles.topBadgeText}>Tap to Play</Text>
      </View>

      <Pressable
        onPress={(e) => {
          e.stopPropagation();
          Linking.openURL(`https://www.youtube.com/watch?v=${videoId}`);
        }}
        style={styles.externalPill}
      >
        <Ionicons name="open-outline" size={13} color="#FFF" />
      </Pressable>

      <View style={styles.playButtonOuter}>
        <View style={styles.playButtonInner}>
          <Ionicons name="play" size={28} color="#FFF" style={{ marginLeft: 3 }} />
        </View>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  container: {
    width: "100%",
    aspectRatio: 16 / 9,
    backgroundColor: "#000",
    overflow: "hidden",
    position: "relative",
    justifyContent: "center",
    alignItems: "center",
  },
  poster: {
    ...StyleSheet.absoluteFill,
    width: "100%",
    height: "100%",
  },
  scrim: {
    ...StyleSheet.absoluteFill,
    backgroundColor: "rgba(15, 23, 42, 0.28)",
  },
  webview: {
    width: "100%",
    height: "100%",
    backgroundColor: "#000",
  },
  loadingOverlay: {
    ...StyleSheet.absoluteFill,
    backgroundColor: "rgba(0,0,0,0.45)",
    justifyContent: "center",
    alignItems: "center",
  },
  topBadge: {
    position: "absolute",
    top: 12,
    left: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 5,
    backgroundColor: "rgba(15, 23, 42, 0.72)",
    borderWidth: 1,
    borderColor: "rgba(255,255,255,0.22)",
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 99,
  },
  topBadgeText: {
    color: "#FFF",
    fontSize: 11,
    fontWeight: "800",
    letterSpacing: 0.3,
  },
  externalPill: {
    position: "absolute",
    top: 12,
    right: 12,
    width: 30,
    height: 30,
    borderRadius: 15,
    backgroundColor: "rgba(15, 23, 42, 0.72)",
    borderWidth: 1,
    borderColor: "rgba(255,255,255,0.22)",
    alignItems: "center",
    justifyContent: "center",
  },
  playButtonOuter: {
    width: 72,
    height: 72,
    borderRadius: 36,
    backgroundColor: "rgba(255,255,255,0.22)",
    borderWidth: 1.5,
    borderColor: "rgba(255,255,255,0.55)",
    alignItems: "center",
    justifyContent: "center",
  },
  playButtonInner: {
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: "rgba(239, 68, 68, 0.92)",
    alignItems: "center",
    justifyContent: "center",
  },
});
