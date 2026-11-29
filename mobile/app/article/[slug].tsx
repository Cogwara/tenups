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
import { apiFetch, formatDate, formatNumber } from "@/lib/api";
import { useAuthStore } from "@/lib/authStore";
import {
  cacheArticleOffline,
  getOfflineArticle,
  removeOfflineArticle,
} from "@/lib/offlineCache";
import { GlassCard, LiquidBackground } from "@/components/GlassCard";
import {
  YouTubeMobilePlayer,
  extractYouTubeVideoId,
} from "@/components/YouTubeMobilePlayer";
import { TENUPS_COLORS } from "@/theme/glass";
import type { ArticleDetail } from "@/types/tenups";

export default function MobileArticleScreen() {
  const { slug } = useLocalSearchParams<{ slug: string | string[] }>();
  const articleSlug = Array.isArray(slug) ? slug[0] : slug;
  const router = useRouter();
  const isDark = useColorScheme() === "dark";
  const { accessToken, refreshSession } = useAuthStore();

  const [article, setArticle] = useState<ArticleDetail | null>(null);
  const [offlineMode, setOfflineMode] = useState(false);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [reloadNonce, setReloadNonce] = useState(0);
  const [liked, setLiked] = useState(false);
  const [likes, setLikes] = useState(0);
  const [saved, setSaved] = useState(false);
  const [votedId, setVotedId] = useState<string | null>(null);

  useEffect(() => {
    if (!articleSlug) {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    setErrorMsg(null);
    (async () => {
      try {
        let live: ArticleDetail;
        try {
          live = await apiFetch<ArticleDetail>(`/articles/${articleSlug}/`, {
            token: accessToken,
          });
        } catch (authErr) {
          if (accessToken) {
            // Token may have expired: try refreshing silently and fall back to public fetch
            const freshToken = await refreshSession().catch(() => null);
            live = await apiFetch<ArticleDetail>(`/articles/${articleSlug}/`, {
              token: freshToken,
            });
          } else {
            throw authErr;
          }
        }
        if (!active) return;
        setArticle(live);
        setLiked(live.is_liked);
        setLikes(live.likes);
        setSaved(live.is_saved);
        setVotedId(live.user_voted_item_id);
        setOfflineMode(false);
      } catch (err) {
        const cached = await getOfflineArticle(articleSlug);
        if (!active) return;
        if (cached) {
          setArticle(cached);
          setSaved(true);
          setOfflineMode(true);
        } else {
          setErrorMsg(err instanceof Error ? err.message : "Could not load article.");
        }
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [articleSlug, accessToken, reloadNonce, refreshSession]);

  const handleLike = async () => {
    if (!article) return;
    if (!accessToken) {
      router.push("/login");
      return;
    }
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    try {
      const res = await apiFetch<{ liked: boolean; likes: number }>(
        `/articles/${article.id}/like/`,
        { method: "POST", token: accessToken }
      );
      setLiked(res.liked);
      setLikes(res.likes);
    } catch {
      // ignore
    }
  };

  const handleSaveOffline = async () => {
    if (!article) return;
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    if (saved) {
      await removeOfflineArticle(article.slug);
      if (accessToken) {
        apiFetch(`/reader/saved/${article.id}/`, { method: "DELETE", token: accessToken }).catch(() => {});
      }
      setSaved(false);
    } else {
      await cacheArticleOffline(article);
      if (accessToken) {
        apiFetch("/reader/saved/", {
          method: "POST",
          token: accessToken,
          body: JSON.stringify({ article_id: article.id }),
        }).catch(() => {});
      }
      setSaved(true);
      Alert.alert("Saved Offline", "This Top 10 ranking is now cached for offline reading.");
    }
  };

  const handleShare = async () => {
    if (!article) return;
    const url = `https://tenups.vercel.app/article/${article.slug}`;
    await Share.share({
      title: article.title,
      message: `${article.title} — Read on TENUPS: ${url}`,
      url,
    });
    apiFetch(`/articles/${article.id}/share/`, {
      method: "POST",
      body: JSON.stringify({ platform: "mobile_share" }),
    }).catch(() => {});
  };

  const handleVote = async (rankingItemId: string) => {
    if (!article || votedId) return;
    Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    try {
      await apiFetch("/reader/votes/", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify({ article_id: article.id, ranking_item_id: rankingItemId }),
      });
      setVotedId(rankingItemId);
      Alert.alert("Vote Recorded", "Recorded in the Reader Poll (independent of TENUPS editorial rankings).");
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

  if (!article) {
    return (
      <LiquidBackground>
        <SafeAreaView style={styles.center}>
          <Text style={{ color: isDark ? "#FFF" : TENUPS_COLORS.navy, fontSize: 17, fontWeight: "800" }}>
            Unable to load article
          </Text>
          {errorMsg ? (
            <Text style={{ color: "#94A3B8", fontSize: 13, textAlign: "center", paddingHorizontal: 32 }}>
              {errorMsg}
            </Text>
          ) : null}
          <View style={{ flexDirection: "row", gap: 10 }}>
            <Pressable
              onPress={() => setReloadNonce((n) => n + 1)}
              style={styles.backBtn}
            >
              <Text style={{ color: "#FFF", fontWeight: "800" }}>Try Again</Text>
            </Pressable>
            <Pressable
              onPress={() => router.back()}
              style={[styles.backBtn, { backgroundColor: "rgba(148,163,184,0.28)" }]}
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

  return (
    <LiquidBackground>
      <SafeAreaView style={{ flex: 1 }} edges={["top"]}>
        {/* Floating Liquid Glass Top Bar */}
        <View style={styles.topBar}>
          <Pressable onPress={() => router.back()} style={styles.glassIconBtn}>
            <Ionicons name="chevron-back" size={22} color={isDark ? "#FFF" : TENUPS_COLORS.navy} />
          </Pressable>
          <View style={styles.topActions}>
            <Pressable onPress={handleLike} style={styles.glassIconBtn}>
              <Ionicons name={liked ? "heart" : "heart-outline"} size={20} color={liked ? "#EF4444" : isDark ? "#FFF" : TENUPS_COLORS.navy} />
            </Pressable>
            <Pressable onPress={handleSaveOffline} style={styles.glassIconBtn}>
              <Ionicons name={saved ? "bookmark" : "bookmark-outline"} size={20} color={saved ? TENUPS_COLORS.orange : isDark ? "#FFF" : TENUPS_COLORS.navy} />
            </Pressable>
            <Pressable onPress={handleShare} style={styles.glassIconBtn}>
              <Ionicons name="share-outline" size={20} color={isDark ? "#FFF" : TENUPS_COLORS.navy} />
            </Pressable>
          </View>
        </View>

        <ScrollView contentContainerStyle={styles.scroll}>
          {offlineMode && (
            <View style={styles.offlineBanner}>
              <Text style={styles.offlineText}>Offline Reading Mode — Cached on Device</Text>
            </View>
          )}

          <Text style={styles.catLabel}>{article.category?.name?.toUpperCase()}</Text>
          <Text style={[styles.title, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
            {article.title}
          </Text>
          {article.subtitle ? (
            <Text style={[styles.subtitle, { color: isDark ? "#CBD5E1" : "#475569" }]}>
              {article.subtitle}
            </Text>
          ) : null}

          <View style={styles.metaRow}>
            <Text style={styles.metaText}>{formatDate(article.published_at)}</Text>
            <Text style={styles.metaText}>• {article.reading_time} min read</Text>
            <Text style={styles.metaText}>• {formatNumber(article.views)} views</Text>
            <Text style={styles.metaText}>• {likes} likes</Text>
          </View>

          {article.featured_image ? (
            <Image source={{ uri: article.featured_image }} style={styles.heroImg} resizeMode="cover" />
          ) : null}

          <Text style={[styles.intro, { color: isDark ? "#E2E8F0" : "#1E293B" }]}>
            {article.introduction}
          </Text>

          {/* 10 -> 1 Ranked Countdown */}
          {article.ranking_items.map((item) => {
            const ytVideoId = extractYouTubeVideoId(item.source, item.supporting_stats);
            const isLogoOrFlag =
              item.image?.includes("flagcdn.com") ||
              item.image?.includes("avatars.githubusercontent.com");
            return (
              <GlassCard key={item.id} radius={26} style={{ marginBottom: 16 }}>
                <Pressable
                  onPress={() => {
                    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
                    router.push(`/item/${article.slug}/${item.number}` as never);
                  }}
                  style={styles.rankHeader}
                >
                  <View style={styles.rankBadge}>
                    <Text style={styles.rankNum}>#{item.number}</Text>
                  </View>
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.rankTitle, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
                      {item.title}
                    </Text>
                    {item.subtitle ? (
                      <Text style={{ fontSize: 12, color: "#64748B", marginTop: 2 }}>{item.subtitle}</Text>
                    ) : null}
                  </View>
                  <Ionicons name="chevron-forward" size={18} color={TENUPS_COLORS.orange} />
                </Pressable>

                {ytVideoId ? (
                  <YouTubeMobilePlayer
                    videoId={ytVideoId}
                    title={item.title}
                    thumbnailUrl={item.image}
                  />
                ) : item.image ? (
                  <View style={[styles.rankImgWrap, isLogoOrFlag && styles.logoBg]}>
                    <Image
                      source={{ uri: item.image }}
                      style={isLogoOrFlag ? styles.logoImg : styles.rankImg}
                      resizeMode={isLogoOrFlag ? "contain" : "cover"}
                    />
                  </View>
                ) : null}

                <View style={{ padding: 16, gap: 10 }}>
                  <Text style={[styles.rankDesc, { color: isDark ? "#CBD5E1" : "#334155" }]}>
                    {item.description}
                  </Text>

                  {item.key_facts?.length > 0 && (
                    <View style={styles.factsBox}>
                      {item.key_facts.map((fact, idx) => (
                        <Text key={idx} style={[styles.factText, { color: isDark ? "#E2E8F0" : "#1E293B" }]}>
                          • {fact}
                        </Text>
                      ))}
                    </View>
                  )}

                  <View style={styles.rankFooter}>
                    <Pressable
                      onPress={() => {
                        Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
                        router.push(`/item/${article.slug}/${item.number}` as never);
                      }}
                      style={[styles.votePill, { backgroundColor: "rgba(249,115,22,0.16)" }]}
                    >
                      <Text style={[styles.votePillText, { color: TENUPS_COLORS.orange }]}>
                        More Details →
                      </Text>
                    </Pressable>

                    {article.allow_reader_voting && (
                      <Pressable
                        disabled={Boolean(votedId)}
                        onPress={() => handleVote(item.id)}
                        style={[
                          styles.votePill,
                          votedId === item.id && { backgroundColor: TENUPS_COLORS.orange },
                        ]}
                      >
                        <Text
                          style={[
                            styles.votePillText,
                            votedId === item.id && { color: "#FFF" },
                          ]}
                        >
                          {votedId === item.id ? "Voted #1 ✓" : "Vote #1"}
                        </Text>
                      </Pressable>
                    )}
                  </View>
                </View>
              </GlassCard>
            );
          })}

          {article.conclusion ? (
            <GlassCard darkSurface radius={26} style={{ padding: 20, marginTop: 8 }}>
              <Text style={{ color: TENUPS_COLORS.orange, fontWeight: "900", fontSize: 13, marginBottom: 6 }}>
                EDITORIAL CONCLUSION
              </Text>
              <Text style={{ color: "#E2E8F0", fontSize: 14, lineHeight: 21 }}>
                {article.conclusion}
              </Text>
            </GlassCard>
          ) : null}
        </ScrollView>
      </SafeAreaView>
    </LiquidBackground>
  );
}

const styles = StyleSheet.create({
  center: { flex: 1, justifyContent: "center", alignItems: "center", gap: 14 },
  backBtn: { backgroundColor: TENUPS_COLORS.orange, paddingHorizontal: 20, paddingVertical: 10, borderRadius: 99 },
  topBar: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  topActions: { flexDirection: "row", gap: 8 },
  glassIconBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: "rgba(148,163,184,0.22)",
    alignItems: "center",
    justifyContent: "center",
  },
  scroll: { paddingHorizontal: 16, paddingBottom: 48 },
  offlineBanner: {
    backgroundColor: "rgba(249,115,22,0.18)",
    padding: 10,
    borderRadius: 14,
    marginBottom: 12,
  },
  offlineText: { color: TENUPS_COLORS.orange, fontSize: 12, fontWeight: "800", textAlign: "center" },
  catLabel: { color: TENUPS_COLORS.orange, fontSize: 11, fontWeight: "900", letterSpacing: 1.2 },
  title: { fontSize: 26, fontWeight: "900", lineHeight: 32, marginTop: 6 },
  subtitle: { fontSize: 15, lineHeight: 22, marginTop: 8 },
  metaRow: { flexDirection: "row", flexWrap: "wrap", gap: 6, marginVertical: 12 },
  metaText: { fontSize: 11, fontWeight: "600", color: "#64748B" },
  heroImg: { width: "100%", height: 220, borderRadius: 24, marginBottom: 16, backgroundColor: "#1E293B" },
  intro: { fontSize: 15, lineHeight: 23, marginBottom: 20 },
  rankHeader: { flexDirection: "row", alignItems: "center", gap: 12, padding: 16 },
  rankBadge: {
    width: 44,
    height: 44,
    borderRadius: 16,
    backgroundColor: TENUPS_COLORS.orange,
    alignItems: "center",
    justifyContent: "center",
  },
  rankNum: { color: "#FFF", fontSize: 16, fontWeight: "900" },
  rankTitle: { fontSize: 18, fontWeight: "800", lineHeight: 23 },
  rankImgWrap: { width: "100%", height: 200, backgroundColor: "#0F172A" },
  logoBg: { padding: 20, alignItems: "center", justifyContent: "center", backgroundColor: "#0F172A" },
  rankImg: { width: "100%", height: "100%" },
  logoImg: { width: "100%", height: "100%", borderRadius: 12 },
  rankDesc: { fontSize: 14, lineHeight: 21 },
  factsBox: {
    backgroundColor: "rgba(249,115,22,0.1)",
    borderRadius: 16,
    padding: 12,
    gap: 4,
  },
  factText: { fontSize: 12, lineHeight: 17, fontWeight: "600" },
  rankFooter: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingTop: 8,
    borderTopWidth: 1,
    borderTopColor: "rgba(148,163,184,0.18)",
  },
  sourceLink: { color: TENUPS_COLORS.orange, fontSize: 12, fontWeight: "800" },
  votePill: {
    backgroundColor: "rgba(148,163,184,0.2)",
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 99,
  },
  votePillText: { fontSize: 11, fontWeight: "800", color: "#64748B" },
});
