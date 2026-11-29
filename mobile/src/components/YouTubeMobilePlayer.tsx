import React, { useState } from "react";
import {
  ActivityIndicator,
  Image,
  Linking,
  Modal,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  View,
  useWindowDimensions,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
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
  const [modalVisible, setModalVisible] = useState(false);
  const [loading, setLoading] = useState(true);
  const { width, height } = useWindowDimensions();
  const isLandscape = width > height;

  const poster = thumbnailUrl || `https://i.ytimg.com/vi/${videoId}/hqdefault.jpg`;
  const watchUrl = `https://www.youtube.com/watch?v=${videoId}`;
  const embedUrl = `https://www.youtube.com/embed/${videoId}?autoplay=1&playsinline=1&rel=0&modestbranding=1&fs=1`;

  // Explicit pixel dimensions avoid Android WebView 0-height GPU texture bugs.
  const playerWidth = width;
  const playerHeight = isLandscape
    ? Math.max(220, height - 64)
    : Math.round(width * (9 / 16));

  const openPlayer = () => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    setLoading(true);
    setModalVisible(true);
  };

  const closePlayer = () => {
    setModalVisible(false);
    setLoading(true);
  };

  return (
    <>
      <Pressable
        onPress={openPlayer}
        accessibilityLabel={`Play YouTube video: ${title}`}
        style={styles.posterCard}
      >
        <Image source={{ uri: poster }} style={styles.poster} resizeMode="cover" />
        <View style={styles.scrim} />

        <View style={styles.topBadge}>
          <Ionicons name="logo-youtube" size={14} color="#EF4444" />
          <Text style={styles.topBadgeText}>Tap to Watch</Text>
        </View>

        <Pressable
          onPress={(e) => {
            e.stopPropagation();
            Linking.openURL(watchUrl);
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

      {/*
        Dedicated hardware-accelerated Modal avoids Android's black-video bug
        caused by rendering a WebView video surface inside BlurView / overflow:hidden / ScrollView.
      */}
      <Modal
        visible={modalVisible}
        animationType="fade"
        presentationStyle="fullScreen"
        hardwareAccelerated
        supportedOrientations={["portrait", "landscape"]}
        onRequestClose={closePlayer}
      >
        <SafeAreaView style={styles.modalSafe} edges={["top", "bottom"]}>
          <View style={styles.modalHeader}>
            <Pressable onPress={closePlayer} style={styles.closeBtn}>
              <Ionicons name="close" size={22} color="#FFF" />
              <Text style={styles.closeBtnText}>Close</Text>
            </Pressable>
            <Pressable
              onPress={() => Linking.openURL(watchUrl)}
              style={styles.ytAppBtn}
            >
              <Ionicons name="logo-youtube" size={16} color="#EF4444" />
              <Text style={styles.ytAppBtnText}>Open in YouTube</Text>
            </Pressable>
          </View>

          <View style={styles.stage}>
            <View
              style={{
                width: playerWidth,
                height: playerHeight,
                backgroundColor: "#000",
              }}
            >
              {modalVisible && (
                <WebView
                  source={{
                    uri: embedUrl,
                    headers: { Referer: "https://tenups.vercel.app" },
                  }}
                  style={[
                    styles.webview,
                    Platform.OS === "android" && { opacity: 0.99 },
                  ]}
                  androidLayerType="hardware"
                  renderToHardwareTextureAndroid
                  allowsFullscreenVideo
                  allowsInlineMediaPlayback
                  mediaPlaybackRequiresUserAction={false}
                  javaScriptEnabled
                  domStorageEnabled
                  thirdPartyCookiesEnabled
                  mixedContentMode="always"
                  setSupportMultipleWindows={false}
                  onLoadEnd={() => setLoading(false)}
                />
              )}
              {loading && (
                <View style={styles.loadingOverlay} pointerEvents="none">
                  <ActivityIndicator color="#EF4444" size="large" />
                </View>
              )}
            </View>

            {!isLandscape && (
              <View style={styles.captionBox}>
                <Text style={styles.captionBadge}>PLAYING ON TENUPS</Text>
                <Text style={styles.captionTitle} numberOfLines={3}>
                  {title}
                </Text>
              </View>
            )}
          </View>
        </SafeAreaView>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  posterCard: {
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
  modalSafe: {
    flex: 1,
    backgroundColor: "#060B16",
  },
  modalHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  closeBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    backgroundColor: "rgba(255,255,255,0.14)",
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 99,
  },
  closeBtnText: {
    color: "#FFF",
    fontSize: 13,
    fontWeight: "800",
  },
  ytAppBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    backgroundColor: "rgba(255,255,255,0.12)",
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 99,
  },
  ytAppBtnText: {
    color: "#FFF",
    fontSize: 12,
    fontWeight: "700",
  },
  stage: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
  },
  webview: {
    flex: 1,
    backgroundColor: "#000",
  },
  loadingOverlay: {
    ...StyleSheet.absoluteFill,
    backgroundColor: "rgba(0,0,0,0.45)",
    justifyContent: "center",
    alignItems: "center",
  },
  captionBox: {
    width: "100%",
    paddingHorizontal: 20,
    paddingTop: 20,
    gap: 6,
  },
  captionBadge: {
    color: "#F97316",
    fontSize: 11,
    fontWeight: "900",
    letterSpacing: 1.2,
  },
  captionTitle: {
    color: "#F8FAFC",
    fontSize: 18,
    fontWeight: "800",
    lineHeight: 24,
  },
});
