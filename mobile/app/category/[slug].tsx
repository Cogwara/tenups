import React, { useEffect, useState } from "react";
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View, useColorScheme } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import { apiFetch } from "@/lib/api";
import { ArticleGlassCard } from "@/components/ArticleGlassCard";
import { LiquidBackground } from "@/components/GlassCard";
import { TENUPS_COLORS } from "@/theme/glass";
import type { ArticleSummary, Category, PaginatedResponse } from "@/types/tenups";

export default function CategoryScreen() {
  const { slug } = useLocalSearchParams<{ slug: string }>();
  const router = useRouter();
  const isDark = useColorScheme() === "dark";
  const [category, setCategory] = useState<Category | null>(null);
  const [articles, setArticles] = useState<ArticleSummary[]>([]);
  const [sort, setSort] = useState<"latest" | "trending" | "popular">("latest");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!slug) return;
    setLoading(true);
    Promise.all([
      apiFetch<Category>(`/categories/${slug}/`),
      apiFetch<PaginatedResponse<ArticleSummary>>(`/categories/${slug}/articles/?sort=${sort}`),
    ])
      .then(([cat, res]) => {
        setCategory(cat);
        setArticles(res.results || []);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [slug, sort]);

  return (
    <LiquidBackground>
      <SafeAreaView style={{ flex: 1 }} edges={["top"]}>
        <View style={styles.header}>
          <Pressable onPress={() => router.back()} style={styles.backIcon}>
            <Ionicons name="chevron-back" size={22} color={isDark ? "#FFF" : TENUPS_COLORS.navy} />
          </Pressable>
          <Text style={[styles.title, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
            {category?.name || String(slug).toUpperCase()}
          </Text>
        </View>

        <View style={styles.sortRow}>
          {(["latest", "trending", "popular"] as const).map((s) => (
            <Pressable
              key={s}
              onPress={() => setSort(s)}
              style={[styles.sortPill, sort === s && { backgroundColor: TENUPS_COLORS.orange }]}
            >
              <Text style={[styles.sortText, sort === s && { color: "#FFF" }]}>
                {s.toUpperCase()}
              </Text>
            </Pressable>
          ))}
        </View>

        <ScrollView contentContainerStyle={{ padding: 16, paddingBottom: 40 }}>
          {loading ? (
            <ActivityIndicator color={TENUPS_COLORS.orange} style={{ marginTop: 40 }} />
          ) : articles.length > 0 ? (
            articles.map((art) => (
              <ArticleGlassCard
                key={art.id}
                article={art}
                onPress={() => router.push(`/article/${art.slug}`)}
              />
            ))
          ) : (
            <Text style={{ textAlign: "center", color: "#64748B", marginTop: 40 }}>
              No published rankings in this category yet.
            </Text>
          )}
        </ScrollView>
      </SafeAreaView>
    </LiquidBackground>
  );
}

const styles = StyleSheet.create({
  header: { flexDirection: "row", alignItems: "center", gap: 12, paddingHorizontal: 16, paddingVertical: 10 },
  backIcon: {
    width: 38,
    height: 38,
    borderRadius: 19,
    backgroundColor: "rgba(148,163,184,0.22)",
    alignItems: "center",
    justifyContent: "center",
  },
  title: { fontSize: 22, fontWeight: "900" },
  sortRow: { flexDirection: "row", gap: 8, paddingHorizontal: 16, paddingBottom: 8 },
  sortPill: {
    paddingHorizontal: 14,
    paddingVertical: 7,
    borderRadius: 99,
    backgroundColor: "rgba(148,163,184,0.2)",
  },
  sortText: { fontSize: 11, fontWeight: "800", color: "#64748B" },
});
