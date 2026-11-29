import React, { useCallback, useEffect, useState } from "react";
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View, useColorScheme } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { apiFetch } from "@/lib/api";
import { useAuthStore } from "@/lib/authStore";
import { listOfflineArticles } from "@/lib/offlineCache";
import { ArticleGlassCard } from "@/components/ArticleGlassCard";
import { GlassCard, LiquidBackground } from "@/components/GlassCard";
import { TENUPS_COLORS } from "@/theme/glass";
import type { ArticleDetail, ArticleSummary, PaginatedResponse } from "@/types/tenups";

export default function SavedScreen() {
  const router = useRouter();
  const isDark = useColorScheme() === "dark";
  const { accessToken } = useAuthStore();
  const [tab, setTab] = useState<"saved" | "history">("saved");
  const [savedItems, setSavedItems] = useState<ArticleSummary[]>([]);
  const [offlineItems, setOfflineItems] = useState<ArticleDetail[]>([]);
  const [historyItems, setHistoryItems] = useState<ArticleSummary[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = useCallback(async () => {
    const cached = await listOfflineArticles();
    setOfflineItems(cached);

    if (accessToken) {
      try {
        const [sRes, hRes] = await Promise.all([
          apiFetch<{ article: ArticleSummary }[]>("/reader/saved/", { token: accessToken }),
          apiFetch<PaginatedResponse<{ article: ArticleSummary }>>("/reader/history/", { token: accessToken }),
        ]);
        setSavedItems((sRes || []).map((x) => x.article));
        setHistoryItems((hRes.results || []).map((x) => x.article));
      } catch {
        // Offline fallback automatically displays offlineItems
      }
    }
    setRefreshing(false);
  }, [accessToken]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const displayedSaved = savedItems.length > 0 ? savedItems : offlineItems;

  return (
    <LiquidBackground>
      <SafeAreaView style={{ flex: 1 }} edges={["top"]}>
        <ScrollView
          contentContainerStyle={styles.container}
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              tintColor={TENUPS_COLORS.orange}
              onRefresh={() => {
                setRefreshing(true);
                loadData();
              }}
            />
          }
        >
          <Text style={[styles.heading, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
            Library &amp; Offline
          </Text>

          <View style={styles.toggleRow}>
            <Pressable
              onPress={() => setTab("saved")}
              style={[styles.toggleBtn, tab === "saved" && styles.toggleActive]}
            >
              <Text style={[styles.toggleText, tab === "saved" && { color: "#FFF" }]}>
                Saved ({displayedSaved.length})
              </Text>
            </Pressable>
            <Pressable
              onPress={() => setTab("history")}
              style={[styles.toggleBtn, tab === "history" && styles.toggleActive]}
            >
              <Text style={[styles.toggleText, tab === "history" && { color: "#FFF" }]}>
                History ({historyItems.length})
              </Text>
            </Pressable>
          </View>

          {tab === "saved" ? (
            displayedSaved.length > 0 ? (
              displayedSaved.map((art) => (
                <ArticleGlassCard
                  key={art.slug}
                  article={art}
                  onPress={() => router.push(`/article/${art.slug}`)}
                />
              ))
            ) : (
              <GlassCard style={{ padding: 22 }}>
                <Text style={[styles.emptyTitle, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
                  No Saved Articles Yet
                </Text>
                <Text style={{ color: "#64748B", fontSize: 13, marginTop: 4 }}>
                  Tap Save on any Top 10 article to cache it on your device for offline reading.
                </Text>
              </GlassCard>
            )
          ) : historyItems.length > 0 ? (
            historyItems.map((art) => (
              <ArticleGlassCard
                key={art.slug}
                article={art}
                onPress={() => router.push(`/article/${art.slug}`)}
              />
            ))
          ) : (
            <GlassCard style={{ padding: 22 }}>
              <Text style={{ color: "#64748B", fontSize: 13 }}>
                Sign in to sync your TENUPS reading history across web and mobile.
              </Text>
            </GlassCard>
          )}
        </ScrollView>
      </SafeAreaView>
    </LiquidBackground>
  );
}

const styles = StyleSheet.create({
  container: { paddingHorizontal: 16, paddingBottom: 110 },
  heading: { fontSize: 26, fontWeight: "900", marginVertical: 12 },
  toggleRow: { flexDirection: "row", gap: 10, marginBottom: 16 },
  toggleBtn: {
    flex: 1,
    paddingVertical: 10,
    borderRadius: 99,
    alignItems: "center",
    backgroundColor: "rgba(148,163,184,0.18)",
  },
  toggleActive: { backgroundColor: TENUPS_COLORS.orange },
  toggleText: { fontSize: 13, fontWeight: "800", color: "#64748B" },
  emptyTitle: { fontSize: 16, fontWeight: "800" },
});
