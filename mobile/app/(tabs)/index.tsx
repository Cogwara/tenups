import React, { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
  useColorScheme,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import * as Haptics from "expo-haptics";
import { apiFetch } from "@/lib/api";
import { ArticleGlassCard } from "@/components/ArticleGlassCard";
import { CategoryDrawerModal } from "@/components/CategoryDrawerModal";
import { GlassCard, LiquidBackground } from "@/components/GlassCard";
import { TENUPS_COLORS } from "@/theme/glass";
import type { ArticleSummary, Category, PaginatedResponse } from "@/types/tenups";

const FEATURED_SLUGS = ["forbes", "youtube", "nigeria", "africa", "world"];

export default function DiscoverScreen() {
  const router = useRouter();
  const isDark = useColorScheme() === "dark";
  const [featured, setFeatured] = useState<ArticleSummary[]>([]);
  const [latest, setLatest] = useState<ArticleSummary[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadFeed = useCallback(async () => {
    try {
      const [featRes, latestRes, catsRes] = await Promise.all([
        apiFetch<PaginatedResponse<ArticleSummary>>("/articles/featured/"),
        apiFetch<PaginatedResponse<ArticleSummary>>("/articles/latest/"),
        apiFetch<Category[]>("/categories/"),
      ]);
      setFeatured(featRes.results || []);
      setLatest(latestRes.results || []);
      setCategories(catsRes || []);
    } catch {
      // Handled gracefully in UI
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadFeed();
  }, [loadFeed]);

  const hero = featured[0] || latest[0];
  const rest = latest.filter((a) => !hero || a.id !== hero.id);

  // Clean curated quick pills (the full 12-category organized menu lives in the Hamburger Drawer!)
  const quickCategories = FEATURED_SLUGS.map((slug) =>
    categories.find((c) => c.slug === slug)
  ).filter((c): c is Category => Boolean(c));

  const openMenu = () => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    setDrawerOpen(true);
  };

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
                loadFeed();
              }}
            />
          }
        >
          {/* Liquid Glass Top Bar with Hamburger Menu Button */}
          <View style={styles.header}>
            <View style={styles.headerLeft}>
              <Pressable
                onPress={openMenu}
                accessibilityLabel="Open categories menu"
                style={({ pressed }) => [
                  styles.iconCircle,
                  {
                    backgroundColor: isDark
                      ? "rgba(30,41,59,0.75)"
                      : "rgba(255,255,255,0.85)",
                    borderColor: isDark
                      ? "rgba(255,255,255,0.16)"
                      : "rgba(255,255,255,0.95)",
                  },
                  pressed && { transform: [{ scale: 0.94 }] },
                ]}
              >
                <Ionicons
                  name="menu"
                  size={22}
                  color={isDark ? "#FFFFFF" : TENUPS_COLORS.navy}
                />
              </Pressable>
              <View>
                <Text style={[styles.wordmark, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
                  TEN<Text style={{ color: TENUPS_COLORS.orange }}>UPS</Text>
                </Text>
                <Text style={[styles.tagline, { color: isDark ? "#94A3B8" : "#64748B" }]}>
                  THE WORLD, RANKED.
                </Text>
              </View>
            </View>

            <Pressable
              onPress={() => router.push("/(tabs)/explore")}
              accessibilityLabel="Search rankings"
              style={({ pressed }) => [
                styles.iconCircle,
                {
                  backgroundColor: isDark
                    ? "rgba(30,41,59,0.75)"
                    : "rgba(255,255,255,0.85)",
                  borderColor: isDark
                    ? "rgba(255,255,255,0.16)"
                    : "rgba(255,255,255,0.95)",
                },
                pressed && { transform: [{ scale: 0.94 }] },
              ]}
            >
              <Ionicons
                name="search"
                size={19}
                color={isDark ? "#FFFFFF" : TENUPS_COLORS.navy}
              />
            </Pressable>
          </View>

          {/* Compact Curated Shortcuts + All Categories Trigger */}
          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.catScroll}
          >
            <Pressable
              onPress={openMenu}
              style={[
                styles.catChip,
                {
                  backgroundColor: TENUPS_COLORS.orange,
                  borderColor: TENUPS_COLORS.orange,
                },
              ]}
            >
              <Ionicons name="grid-outline" size={13} color="#FFFFFF" />
              <Text style={[styles.catChipText, { color: "#FFFFFF" }]}>
                All ({categories.length || 12})
              </Text>
            </Pressable>

            {quickCategories.map((cat) => (
              <Pressable
                key={cat.slug}
                onPress={() => router.push(`/category/${cat.slug}`)}
                style={[
                  styles.catChip,
                  {
                    backgroundColor: isDark
                      ? "rgba(30,41,59,0.65)"
                      : "rgba(255,255,255,0.78)",
                    borderColor: isDark
                      ? "rgba(255,255,255,0.14)"
                      : "rgba(255,255,255,0.9)",
                  },
                ]}
              >
                <View style={[styles.dot, { backgroundColor: cat.color || TENUPS_COLORS.orange }]} />
                <Text style={[styles.catChipText, { color: isDark ? "#F8FAFC" : "#0F172A" }]}>
                  {cat.name}
                </Text>
              </Pressable>
            ))}
          </ScrollView>

          {loading ? (
            <ActivityIndicator color={TENUPS_COLORS.orange} size="large" style={{ marginTop: 48 }} />
          ) : hero ? (
            <>
              <ArticleGlassCard
                article={hero}
                hero
                onPress={() => router.push(`/article/${hero.slug}`)}
              />

              <Text style={[styles.sectionTitle, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
                Latest Top 10 Stories
              </Text>
              {rest.map((art) => (
                <ArticleGlassCard
                  key={art.id}
                  article={art}
                  onPress={() => router.push(`/article/${art.slug}`)}
                />
              ))}
            </>
          ) : (
            <GlassCard style={{ padding: 24, marginTop: 12 }}>
              <Text style={[styles.emptyTitle, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
                No Published Rankings Yet
              </Text>
              <Text style={[styles.emptyBody, { color: isDark ? "#CBD5E1" : "#475569" }]}>
                Pull live data or publish your first Top 10 from the TENUPS Admin Dashboard — pull down to refresh!
              </Text>
            </GlassCard>
          )}
        </ScrollView>
      </SafeAreaView>

      {/* Slide-In Liquid Glass Hamburger Category Drawer */}
      <CategoryDrawerModal
        visible={drawerOpen}
        categories={categories}
        onClose={() => setDrawerOpen(false)}
      />
    </LiquidBackground>
  );
}

const styles = StyleSheet.create({
  container: { paddingHorizontal: 16, paddingBottom: 110 },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingVertical: 12,
  },
  headerLeft: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  iconCircle: {
    width: 42,
    height: 42,
    borderRadius: 21,
    borderWidth: 1,
    alignItems: "center",
    justifyContent: "center",
  },
  wordmark: { fontSize: 26, fontWeight: "900", letterSpacing: -0.8 },
  tagline: { fontSize: 9, fontWeight: "800", letterSpacing: 2.1, marginTop: -2 },
  catScroll: { gap: 8, paddingBottom: 16 },
  catChip: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 99,
    borderWidth: 1,
  },
  dot: { width: 7, height: 7, borderRadius: 4 },
  catChipText: { fontSize: 12, fontWeight: "700" },
  sectionTitle: { fontSize: 20, fontWeight: "900", marginBottom: 12, marginTop: 4 },
  emptyTitle: { fontSize: 18, fontWeight: "800", marginBottom: 6 },
  emptyBody: { fontSize: 13, lineHeight: 19 },
});
