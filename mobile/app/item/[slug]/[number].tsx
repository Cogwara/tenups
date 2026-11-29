import React, { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Alert,
  Image,
  Linking,
  Pressable,
  ScrollView,
  Share,
  StyleSheet,
  Text,
  View,
  useColorScheme,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useLocalSearchParams, useRouter } from "expo-router";
import * as Haptics from "expo-haptics";
import { Ionicons } from "@expo/vector-icons";
import { apiFetch } from "@/lib/api";
import { useAuthStore } from "@/lib/authStore";
import { GlassCard, LiquidBackground } from "@/components/GlassCard";
import {
  YouTubeMobilePlayer,
  extractYouTubeVideoId,
} from "@/components/YouTubeMobilePlayer";
import { TENUPS_COLORS } from "@/theme/glass";
import type { RankingItemDetailResponse } from "@/types/tenups";

export default function MobileRankItemDetailScreen() {
  const params = useLocalSearchParams<{
    slug: string | string[];
    number: string | string[];
  }>();
  const slug = Array.isArray(params.slug) ? params.slug[0] : params.slug;
  const numStr = Array.isArray(params.number) ? params.number[0] : params.number;

  const router = useRouter();
  const isDark = useColorScheme() === "dark";
  const { accessToken } = useAuthStore();

  const [data, setData] = useState<RankingItemDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [votedId, setVotedId] = useState<string | null>(null);
  const [votes, setVotes] = useState(0);
  const [reloadNonce, setReloadNonce] = useState(0);

  useEffect(() => {
    if (!slug || !numStr) return;
    let active = true;
    setLoading(true);
    setErrorMsg(null);
    apiFetch<RankingItemDetailResponse>(`/articles/${slug}/items/${numStr}/`, {
      token: accessToken,
    })
      .then((res) => {
        if (!active) return;
        setData(res);
        setVotedId(res.comparison.user_voted_item_id);
        setVotes(res.comparison.reader_votes_count);
      })
      .catch((err) => {
        if (!active) return;
        setErrorMsg(err instanceof Error ? err.message : "Could not load details.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [slug, numStr, accessToken, reloadNonce]);

  const handleShare = async () => {
    if (!data) return;
    const url = `https://tenups.vercel.app/article/${data.article.slug}/rank/${data.item.number}`;
    await Share.share({
      title: `#${data.item.number} ${data.item.title}`,
      message: `#${data.item.number}: ${data.item.title} (${data.article.title}) — ${url}`,
      url,
    });
  };

  const handleVote = async () => {
    if (!data || votedId) return;
    Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    try {
      await apiFetch("/reader/votes/", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({
          article_id: data.article.id,
          ranking_item_id: data.item.id,
        }),
      });
      setVotedId(data.item.id);
      setVotes((v) => v + 1);
      Alert.alert("Vote Recorded", "Recorded in the TENUPS Reader Poll.");
    } catch (e) {
      Alert.alert("Reader Poll", e instanceof Error ? e.message : "Could not record vote.");
    }
  };

  if (loading) {
    return (
      <LiquidBackground>
        <SafeAreaView style={styles.center}>
          <ActivityIndicator color={TENUPS_COLORS.orange} size="large" />
        </SafeAreaView>
      </LiquidBackground>
    );
  }

  if (!data) {
    return (
      <LiquidBackground>
        <SafeAreaView style={styles.center}>
          <Text style={{ color: isDark ? "#FFF" : TENUPS_COLORS.navy, fontSize: 16, fontWeight: "800" }}>
            Unable to load item details
          </Text>
          {errorMsg ? (
            <Text style={{ color: "#94A3B8", fontSize: 12, textAlign: "center", paddingHorizontal: 28 }}>
              {errorMsg}
            </Text>
          ) : null}
          <View style={{ flexDirection: "row", gap: 10 }}>
            <Pressable onPress={() => setReloadNonce((n) => n + 1)} style={styles.primaryBtn}>
              <Text style={{ color: "#FFF", fontWeight: "800" }}>Try Again</Text>
            </Pressable>
            <Pressable
              onPress={() => router.back()}
              style={[styles.primaryBtn, { backgroundColor: "rgba(148,163,184,0.28)" }]}
            >
              <Text style={{ color: isDark ? "#FFF" : TENUPS_COLORS.navy, fontWeight: "800" }}>
                Go Back
              </Text>
            </Pressable>
          </View>
        </SafeAreaView>
      </LiquidBackground>
    );
  }

  const { item, extended_info, article, comparison, navigation } = data;
  const ytVideoId = extractYouTubeVideoId(item.source, item.supporting_stats);
  const heroImage = item.image || extended_info.fallback_image || "";
  const isLogoOrFlag =
    heroImage.includes("flagcdn.com") ||
    heroImage.includes("avatars.githubusercontent.com");

  const visibleStats = Object.entries(item.supporting_stats || {}).filter(
    ([k]) => k !== "youtube_video_id"
  );
  const allFacts = [
    ...(item.key_facts || []),
    ...(extended_info.extra_facts || []),
  ];

  const openRank = (rankNum: number) => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    router.replace(`/item/${article.slug}/${rankNum}` as never);
  };

  return (
    <LiquidBackground>
      <SafeAreaView style={{ flex: 1 }} edges={["top"]}>
        {/* Top Floating Glass Bar */}
        <View style={styles.topBar}>
          <Pressable onPress={() => router.back()} style={styles.glassIconBtn}>
            <Ionicons name="chevron-back" size={22} color={isDark ? "#FFF" : TENUPS_COLORS.navy} />
          </Pressable>
          <View style={styles.rankChipTop}>
            <Text style={styles.rankChipTopText}>
              RANK #{item.number} OF {comparison.total_items}
            </Text>
          </View>
          <Pressable onPress={handleShare} style={styles.glassIconBtn}>
            <Ionicons name="share-outline" size={20} color={isDark ? "#FFF" : TENUPS_COLORS.navy} />
          </Pressable>
        </View>

        <ScrollView contentContainerStyle={styles.scroll}>
          <Text style={styles.parentLabel} numberOfLines={2}>
            {article.title}
          </Text>

          {/* Hero Card */}
          <GlassCard radius={28} style={{ marginBottom: 16 }}>
            <View style={styles.heroTop}>
              <View style={styles.badgesRow}>
                <View style={styles.rankPill}>
                  <Text style={styles.rankPillText}>#{item.number}</Text>
                </View>
                {comparison.is_top_pick ? (
                  <View style={styles.goldPill}>
                    <Ionicons name="trophy" size={12} color="#F59E0B" />
                    <Text style={styles.goldPillText}>#1 Top Ranked</Text>
                  </View>
                ) : comparison.is_podium ? (
                  <View style={styles.goldPill}>
                    <Ionicons name="ribbon" size={12} color="#10B981" />
                    <Text style={[styles.goldPillText, { color: "#10B981" }]}>Top 3 Podium</Text>
                  </View>
                ) : null}
              </View>

              <Text style={[styles.title, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
                {item.title}
              </Text>
              {(item.subtitle || extended_info.headline) ? (
                <Text style={{ fontSize: 13, color: isDark ? "#94A3B8" : "#475569", marginTop: 4 }}>
                  {item.subtitle || extended_info.headline}
                </Text>
              ) : null}
            </View>

            {ytVideoId ? (
              <YouTubeMobilePlayer
                videoId={ytVideoId}
                title={item.title}
                thumbnailUrl={heroImage}
              />
            ) : heroImage ? (
              <View style={[styles.mediaWrap, isLogoOrFlag && styles.logoBg]}>
                <Image
                  source={{ uri: heroImage }}
                  style={isLogoOrFlag ? styles.logoImg : styles.mediaImg}
                  resizeMode={isLogoOrFlag ? "contain" : "cover"}
                />
              </View>
            ) : null}

            <View style={styles.sectionPad}>
              <Text style={styles.secEyebrow}>WHY IT RANKS #{item.number}</Text>
              <Text style={[styles.bodyText, { color: isDark ? "#E2E8F0" : "#1E293B" }]}>
                {item.description}
              </Text>

              {article.allow_reader_voting && (
                <Pressable
                  disabled={Boolean(votedId)}
                  onPress={handleVote}
                  style={[
                    styles.voteCta,
                    votedId === item.id && { backgroundColor: "#16A34A" },
                  ]}
                >
                  <Ionicons
                    name={votedId === item.id ? "checkmark-circle" : "thumbs-up"}
                    size={16}
                    color="#FFF"
                  />
                  <Text style={styles.voteCtaText}>
                    {votedId === item.id
                      ? `Voted #1 (${votes})`
                      : `Vote #${item.number} as Your #1${votes > 0 ? ` (${votes})` : ""}`}
                  </Text>
                </Pressable>
              )}
            </View>
          </GlassCard>

          {/* Metrics Grid */}
          {visibleStats.length > 0 && (
            <GlassCard radius={24} style={{ padding: 16, marginBottom: 16 }}>
              <Text style={styles.secEyebrow}>KEY METRICS &amp; SNAPSHOT</Text>
              <View style={styles.statsGrid}>
                {visibleStats.map(([k, v]) => (
                  <View
                    key={k}
                    style={[
                      styles.statTile,
                      {
                        backgroundColor: isDark
                          ? "rgba(255,255,255,0.06)"
                          : "rgba(15,23,42,0.05)",
                      },
                    ]}
                  >
                    <Text style={styles.statKey}>{k.toUpperCase()}</Text>
                    <Text
                      style={[
                        styles.statVal,
                        { color: isDark ? "#FFF" : TENUPS_COLORS.navy },
                      ]}
                    >
                      {String(v)}
                    </Text>
                  </View>
                ))}
              </View>
            </GlassCard>
          )}

          {/* Extended Live Background Profile */}
          {extended_info.extended_summary ? (
            <GlassCard radius={24} style={{ padding: 18, marginBottom: 16 }}>
              <View style={styles.extHeader}>
                <Text style={styles.secEyebrow}>IN-DEPTH BACKGROUND</Text>
                {extended_info.provider ? (
                  <Text style={styles.providerPill}>{extended_info.provider}</Text>
                ) : null}
              </View>
              {extended_info.headline ? (
                <Text style={[styles.extHeadline, { color: isDark ? "#CBD5E1" : "#475569" }]}>
                  {extended_info.headline}
                </Text>
              ) : null}
              <Text style={[styles.bodyText, { color: isDark ? "#E2E8F0" : "#1E293B", marginTop: 8 }]}>
                {extended_info.extended_summary}
              </Text>
              {extended_info.reference_url ? (
                <Pressable
                  onPress={() => Linking.openURL(extended_info.reference_url)}
                  style={styles.refBtn}
                >
                  <Text style={styles.refBtnText}>
                    {extended_info.reference_label || "Read Full Reference"} ↗
                  </Text>
                </Pressable>
              ) : null}
            </GlassCard>
          ) : null}

          {/* Verified Facts */}
          {allFacts.length > 0 && (
            <GlassCard radius={24} style={{ padding: 18, marginBottom: 16 }}>
              <Text style={styles.secEyebrow}>VERIFIED FACTS &amp; HIGHLIGHTS</Text>
              <View style={{ gap: 8, marginTop: 10 }}>
                {allFacts.map((fact, idx) => (
                  <View key={idx} style={styles.factRow}>
                    <Ionicons name="checkmark-circle" size={16} color="#16A34A" style={{ marginTop: 2 }} />
                    <Text style={[styles.factText, { color: isDark ? "#E2E8F0" : "#1E293B" }]}>
                      {fact}
                    </Text>
                  </View>
                ))}
              </View>
            </GlassCard>
          )}

          {/* Primary Source Link */}
          {item.source ? (
            <GlassCard darkSurface radius={22} style={{ padding: 16, marginBottom: 18 }}>
              <Text style={{ color: "#94A3B8", fontSize: 11, fontWeight: "800" }}>
                PRIMARY SOURCE
              </Text>
              <Pressable
                onPress={() => Linking.openURL(item.source)}
                style={{ marginTop: 6, flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}
              >
                <Text style={{ color: "#FFF", fontSize: 14, fontWeight: "700", flex: 1 }}>
                  {item.source_name || "Verify Original Source"}
                </Text>
                <Text style={{ color: TENUPS_COLORS.orange, fontWeight: "900", fontSize: 12 }}>
                  Open ↗
                </Text>
              </Pressable>
            </GlassCard>
          ) : null}

          {/* Prev / Next Rank Stepper */}
          <View style={styles.stepperRow}>
            {navigation.lower_rank ? (
              <Pressable
                onPress={() => openRank(navigation.lower_rank!.number)}
                style={[
                  styles.stepBtn,
                  {
                    backgroundColor: isDark ? "rgba(30,41,59,0.8)" : "rgba(255,255,255,0.88)",
                  },
                ]}
              >
                <Text style={styles.stepLabel}>← RANK #{navigation.lower_rank.number}</Text>
                <Text
                  style={[styles.stepTitle, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}
                  numberOfLines={1}
                >
                  {navigation.lower_rank.title}
                </Text>
              </Pressable>
            ) : (
              <View style={{ flex: 1 }} />
            )}

            {navigation.higher_rank ? (
              <Pressable
                onPress={() => openRank(navigation.higher_rank!.number)}
                style={[
                  styles.stepBtn,
                  {
                    backgroundColor: TENUPS_COLORS.orange,
                    alignItems: "flex-end",
                  },
                ]}
              >
                <Text style={[styles.stepLabel, { color: "#FFEDD5" }]}>
                  NEXT #{navigation.higher_rank.number} →
                </Text>
                <Text style={[styles.stepTitle, { color: "#FFF" }]} numberOfLines={1}>
                  {navigation.higher_rank.title}
                </Text>
              </Pressable>
            ) : (
              <View style={{ flex: 1 }} />
            )}
          </View>

          {/* Jump to Any Rank Strip */}
          <Text style={[styles.jumpTitle, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
            Jump to Any Rank in This Top {navigation.all_ranks.length}
          </Text>
          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={{ gap: 8, paddingBottom: 24 }}
          >
            {navigation.all_ranks.map((entry) => {
              const active = entry.number === item.number;
              return (
                <Pressable
                  key={entry.id}
                  onPress={() => !active && openRank(entry.number)}
                  style={[
                    styles.jumpPill,
                    {
                      backgroundColor: active
                        ? TENUPS_COLORS.orange
                        : isDark
                          ? "rgba(30,41,59,0.75)"
                          : "rgba(255,255,255,0.85)",
                    },
                  ]}
                >
                  <Text
                    style={{
                      color: active ? "#FFF" : isDark ? "#E2E8F0" : TENUPS_COLORS.navy,
                      fontWeight: "800",
                      fontSize: 12,
                    }}
                    numberOfLines={1}
                  >
                    #{entry.number} {entry.title.slice(0, 18)}
                  </Text>
                </Pressable>
              );
            })}
          </ScrollView>
        </ScrollView>
      </SafeAreaView>
    </LiquidBackground>
  );
}

const styles = StyleSheet.create({
  center: { flex: 1, justifyContent: "center", alignItems: "center", gap: 14 },
  primaryBtn: {
    backgroundColor: TENUPS_COLORS.orange,
    paddingHorizontal: 18,
    paddingVertical: 10,
    borderRadius: 99,
  },
  topBar: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  glassIconBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: "rgba(148,163,184,0.22)",
    alignItems: "center",
    justifyContent: "center",
  },
  rankChipTop: {
    backgroundColor: "rgba(249,115,22,0.18)",
    paddingHorizontal: 14,
    paddingVertical: 6,
    borderRadius: 99,
  },
  rankChipTopText: {
    color: TENUPS_COLORS.orange,
    fontSize: 11,
    fontWeight: "900",
    letterSpacing: 0.8,
  },
  scroll: { paddingHorizontal: 16, paddingBottom: 40 },
  parentLabel: {
    fontSize: 12,
    fontWeight: "700",
    color: "#94A3B8",
    marginBottom: 10,
  },
  heroTop: { padding: 18 },
  badgesRow: { flexDirection: "row", alignItems: "center", gap: 8, marginBottom: 10 },
  rankPill: {
    backgroundColor: TENUPS_COLORS.orange,
    paddingHorizontal: 12,
    paddingVertical: 5,
    borderRadius: 12,
  },
  rankPillText: { color: "#FFF", fontSize: 14, fontWeight: "900" },
  goldPill: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    backgroundColor: "rgba(245,158,11,0.16)",
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 99,
  },
  goldPillText: { color: "#F59E0B", fontSize: 11, fontWeight: "800" },
  title: { fontSize: 24, fontWeight: "900", lineHeight: 30 },
  mediaWrap: { width: "100%", height: 220, backgroundColor: "#0F172A" },
  logoBg: { padding: 22, alignItems: "center", justifyContent: "center" },
  mediaImg: { width: "100%", height: "100%" },
  logoImg: { width: "100%", height: "100%", borderRadius: 14 },
  sectionPad: { padding: 18, gap: 10 },
  secEyebrow: {
    fontSize: 10,
    fontWeight: "900",
    letterSpacing: 1.3,
    color: TENUPS_COLORS.orange,
  },
  bodyText: { fontSize: 15, lineHeight: 23 },
  voteCta: {
    marginTop: 6,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    backgroundColor: TENUPS_COLORS.orange,
    paddingVertical: 12,
    borderRadius: 16,
  },
  voteCtaText: { color: "#FFF", fontSize: 13, fontWeight: "800" },
  statsGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
    marginTop: 10,
  },
  statTile: {
    width: "48%",
    borderRadius: 14,
    padding: 12,
  },
  statKey: { fontSize: 9, fontWeight: "800", color: "#94A3B8", letterSpacing: 0.7 },
  statVal: { fontSize: 14, fontWeight: "800", marginTop: 3 },
  extHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  providerPill: {
    fontSize: 10,
    fontWeight: "700",
    color: "#94A3B8",
  },
  extHeadline: { fontSize: 12, fontWeight: "700", marginTop: 4 },
  refBtn: {
    marginTop: 14,
    alignSelf: "flex-start",
    backgroundColor: TENUPS_COLORS.navy,
    paddingHorizontal: 14,
    paddingVertical: 9,
    borderRadius: 99,
  },
  refBtnText: { color: "#FFF", fontSize: 12, fontWeight: "800" },
  factRow: { flexDirection: "row", alignItems: "flex-start", gap: 8 },
  factText: { flex: 1, fontSize: 13, lineHeight: 19, fontWeight: "600" },
  stepperRow: { flexDirection: "row", gap: 10, marginBottom: 20 },
  stepBtn: {
    flex: 1,
    padding: 14,
    borderRadius: 20,
    gap: 3,
  },
  stepLabel: { fontSize: 10, fontWeight: "900", color: "#94A3B8", letterSpacing: 0.6 },
  stepTitle: { fontSize: 13, fontWeight: "800" },
  jumpTitle: { fontSize: 14, fontWeight: "900", marginBottom: 10 },
  jumpPill: {
    paddingHorizontal: 14,
    paddingVertical: 9,
    borderRadius: 99,
  },
});
