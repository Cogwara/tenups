import React from "react";
import { Image, Pressable, StyleSheet, Text, View, useColorScheme } from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";
import { GlassCard } from "./GlassCard";
import { TENUPS_COLORS } from "@/theme/glass";
import { formatDate, formatNumber } from "@/lib/api";
import type { ArticleSummary } from "@/types/tenups";

interface Props {
  article: ArticleSummary;
  onPress: () => void;
  hero?: boolean;
}

export function ArticleGlassCard({ article, onPress, hero = false }: Props) {
  const isDark = useColorScheme() === "dark";

  if (hero) {
    return (
      <Pressable onPress={onPress} style={({ pressed }) => [styles.heroWrap, pressed && { transform: [{ scale: 0.985 }] }]}>
        {article.featured_image ? (
          <Image source={{ uri: article.featured_image }} style={StyleSheet.absoluteFill} resizeMode="cover" />
        ) : null}
        <LinearGradient
          colors={["rgba(15,23,42,0.12)", "rgba(15,23,42,0.88)"]}
          style={StyleSheet.absoluteFill}
        />
        <View style={styles.heroBadges}>
          <View style={styles.orangePill}>
            <Text style={styles.pillText}>FEATURED TOP 10</Text>
          </View>
          <View style={styles.catGlassPill}>
            <Text style={styles.pillText}>{article.category?.name?.toUpperCase()}</Text>
          </View>
        </View>
        <View style={styles.heroFooter}>
          <Text style={styles.heroTitle} numberOfLines={3}>
            {article.title}
          </Text>
          <Text style={styles.heroSub} numberOfLines={2}>
            {article.subtitle}
          </Text>
          <View style={styles.metaRow}>
            <Ionicons name="time-outline" size={13} color="#CBD5E1" />
            <Text style={styles.heroMeta}>{article.reading_time} min read</Text>
            <Text style={styles.heroMeta}>•</Text>
            <Ionicons name="eye-outline" size={13} color="#CBD5E1" />
            <Text style={styles.heroMeta}>{formatNumber(article.views)}</Text>
          </View>
        </View>
      </Pressable>
    );
  }

  return (
    <Pressable onPress={onPress} style={({ pressed }) => [pressed && { transform: [{ scale: 0.985 }] }]}>
      <GlassCard radius={24} style={{ marginBottom: 14 }}>
        {article.thumbnail ? (
          <Image source={{ uri: article.thumbnail }} style={styles.cardImg} resizeMode="cover" />
        ) : null}
        <View style={styles.cardBody}>
          <View style={styles.cardTopRow}>
            <View style={[styles.catBadge, { backgroundColor: `${article.category?.color || TENUPS_COLORS.orange}22` }]}>
              <Text style={[styles.catText, { color: article.category?.color || TENUPS_COLORS.orange }]}>
                {article.category?.name}
              </Text>
            </View>
            <Text style={[styles.dateText, { color: isDark ? TENUPS_COLORS.mutedDark : TENUPS_COLORS.mutedLight }]}>
              {formatDate(article.published_at)}
            </Text>
          </View>
          <Text
            style={[styles.cardTitle, { color: isDark ? TENUPS_COLORS.textDark : TENUPS_COLORS.textLight }]}
            numberOfLines={2}
          >
            {article.title}
          </Text>
          <Text
            style={[styles.cardSub, { color: isDark ? TENUPS_COLORS.mutedDark : TENUPS_COLORS.mutedLight }]}
            numberOfLines={2}
          >
            {article.subtitle || article.introduction}
          </Text>
          <View style={styles.metaRow}>
            <Ionicons name="time-outline" size={13} color={TENUPS_COLORS.orange} />
            <Text style={[styles.metaVal, { color: isDark ? "#CBD5E1" : "#475569" }]}>
              {article.reading_time} min
            </Text>
            <Ionicons name="eye-outline" size={13} color={TENUPS_COLORS.mutedLight} style={{ marginLeft: 10 }} />
            <Text style={[styles.metaVal, { color: isDark ? "#CBD5E1" : "#475569" }]}>
              {formatNumber(article.views)} views
            </Text>
          </View>
        </View>
      </GlassCard>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  heroWrap: {
    height: 310,
    borderRadius: 30,
    overflow: "hidden",
    backgroundColor: TENUPS_COLORS.navy,
    justifyContent: "space-between",
    padding: 18,
    marginBottom: 20,
    borderWidth: 1,
    borderColor: "rgba(255,255,255,0.22)",
  },
  heroBadges: { flexDirection: "row", gap: 8 },
  orangePill: {
    backgroundColor: TENUPS_COLORS.orange,
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 99,
  },
  catGlassPill: {
    backgroundColor: "rgba(255,255,255,0.22)",
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 99,
  },
  pillText: { color: "#FFFFFF", fontSize: 10, fontWeight: "800", letterSpacing: 0.6 },
  heroFooter: { gap: 6 },
  heroTitle: { color: "#FFFFFF", fontSize: 22, fontWeight: "900", lineHeight: 27 },
  heroSub: { color: "#E2E8F0", fontSize: 13, lineHeight: 18 },
  heroMeta: { color: "#CBD5E1", fontSize: 11, fontWeight: "600" },
  cardImg: { width: "100%", height: 175, backgroundColor: "#1E293B" },
  cardBody: { padding: 16, gap: 6 },
  cardTopRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  catBadge: { paddingHorizontal: 10, paddingVertical: 4, borderRadius: 99 },
  catText: { fontSize: 10, fontWeight: "800", textTransform: "uppercase", letterSpacing: 0.5 },
  dateText: { fontSize: 11, fontWeight: "600" },
  cardTitle: { fontSize: 17, fontWeight: "800", lineHeight: 22 },
  cardSub: { fontSize: 13, lineHeight: 18 },
  metaRow: { flexDirection: "row", alignItems: "center", gap: 4, marginTop: 4 },
  metaVal: { fontSize: 11, fontWeight: "600" },
});
