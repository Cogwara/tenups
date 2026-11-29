import React, { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  useColorScheme,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import { apiFetch } from "@/lib/api";
import { ArticleGlassCard } from "@/components/ArticleGlassCard";
import { GlassCard, LiquidBackground } from "@/components/GlassCard";
import { TENUPS_COLORS } from "@/theme/glass";
import type { ArticleSummary, Category } from "@/types/tenups";

export default function ExploreScreen() {
  const router = useRouter();
  const isDark = useColorScheme() === "dark";
  const [query, setQuery] = useState("");
  const [categories, setCategories] = useState<Category[]>([]);
  const [results, setResults] = useState<ArticleSummary[]>([]);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    apiFetch<Category[]>("/categories/").then(setCategories).catch(() => {});
  }, []);

  const runSearch = async (term: string) => {
    setQuery(term);
    if (!term.trim()) {
      setResults([]);
      return;
    }
    setSearching(true);
    try {
      const res = await apiFetch<{ articles: ArticleSummary[] }>(
        `/search/?q=${encodeURIComponent(term.trim())}`
      );
      setResults(res.articles || []);
    } catch {
      setResults([]);
    } finally {
      setSearching(false);
    }
  };

  return (
    <LiquidBackground>
      <SafeAreaView style={{ flex: 1 }} edges={["top"]}>
        <ScrollView contentContainerStyle={styles.container}>
          <Text style={[styles.heading, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
            Explore &amp; Search
          </Text>

          <GlassCard radius={99} style={{ marginBottom: 18 }}>
            <View style={styles.searchRow}>
              <Ionicons name="search" size={18} color="#94A3B8" />
              <TextInput
                value={query}
                onChangeText={runSearch}
                placeholder="Search Nigeria, Africa, AI, Top 10..."
                placeholderTextColor="#94A3B8"
                style={[styles.input, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}
                returnKeyType="search"
              />
              {query.length > 0 && (
                <Pressable onPress={() => runSearch("")}>
                  <Ionicons name="close-circle" size={18} color="#94A3B8" />
                </Pressable>
              )}
            </View>
          </GlassCard>

          {searching ? (
            <ActivityIndicator color={TENUPS_COLORS.orange} style={{ marginTop: 24 }} />
          ) : query.trim().length > 0 ? (
            results.length > 0 ? (
              results.map((art) => (
                <ArticleGlassCard
                  key={art.id}
                  article={art}
                  onPress={() => router.push(`/article/${art.slug}`)}
                />
              ))
            ) : (
              <Text style={styles.empty}>No matching rankings found for &quot;{query}&quot;.</Text>
            )
          ) : (
            <View style={styles.grid}>
              {categories.map((cat) => (
                <Pressable
                  key={cat.slug}
                  style={styles.gridCell}
                  onPress={() => router.push(`/category/${cat.slug}`)}
                >
                  <GlassCard darkSurface radius={22} style={{ padding: 16, minHeight: 118 }}>
                    <View style={[styles.bar, { backgroundColor: cat.color || TENUPS_COLORS.orange }]} />
                    <Text style={styles.catTitle}>{cat.name}</Text>
                    <Text style={styles.catDesc} numberOfLines={2}>
                      {cat.description}
                    </Text>
                    <Text style={styles.catCount}>{cat.articles_count} rankings →</Text>
                  </GlassCard>
                </Pressable>
              ))}
            </View>
          )}
        </ScrollView>
      </SafeAreaView>
    </LiquidBackground>
  );
}

const styles = StyleSheet.create({
  container: { paddingHorizontal: 16, paddingBottom: 110 },
  heading: { fontSize: 26, fontWeight: "900", marginVertical: 12 },
  searchRow: { flexDirection: "row", alignItems: "center", gap: 10, paddingHorizontal: 16, paddingVertical: 12 },
  input: { flex: 1, fontSize: 15, fontWeight: "500" },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: 12 },
  gridCell: { width: "48%" },
  bar: { width: 28, height: 4, borderRadius: 2, marginBottom: 10 },
  catTitle: { color: "#FFFFFF", fontSize: 16, fontWeight: "800" },
  catDesc: { color: "#CBD5E1", fontSize: 11, marginTop: 4, lineHeight: 15 },
  catCount: { color: TENUPS_COLORS.orange, fontSize: 11, fontWeight: "800", marginTop: 8 },
  empty: { textAlign: "center", color: "#64748B", marginTop: 32 },
});
