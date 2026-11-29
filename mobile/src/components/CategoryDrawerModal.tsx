import React, { useEffect, useRef } from "react";
import {
  Animated,
  Dimensions,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
  useColorScheme,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { BlurView } from "expo-blur";
import { Ionicons } from "@expo/vector-icons";
import * as Haptics from "expo-haptics";
import { useRouter } from "expo-router";
import { TENUPS_COLORS } from "@/theme/glass";
import type { Category } from "@/types/tenups";

const DRAWER_WIDTH = Math.min(Dimensions.get("window").width * 0.84, 340);

type IoniconName = React.ComponentProps<typeof Ionicons>["name"];

const CATEGORY_META: Record<
  string,
  { icon: IoniconName; group: "regional" | "wealth" | "culture"; color: string }
> = {
  world: { icon: "globe-outline", group: "regional", color: "#0EA5E9" },
  africa: { icon: "compass-outline", group: "regional", color: "#F97316" },
  nigeria: { icon: "location-outline", group: "regional", color: "#16A34A" },
  forbes: { icon: "ribbon-outline", group: "wealth", color: "#D97706" },
  youtube: { icon: "logo-youtube", group: "wealth", color: "#EF4444" },
  technology: { icon: "hardware-chip-outline", group: "wealth", color: "#6366F1" },
  business: { icon: "briefcase-outline", group: "wealth", color: "#475569" },
  entertainment: { icon: "film-outline", group: "culture", color: "#EC4899" },
  sports: { icon: "trophy-outline", group: "culture", color: "#EF4444" },
  science: { icon: "planet-outline", group: "culture", color: "#14B8A6" },
  history: { icon: "library-outline", group: "culture", color: "#B45309" },
  lifestyle: { icon: "sparkles-outline", group: "culture", color: "#8B5CF6" },
};

const GROUP_ORDER: { key: "regional" | "wealth" | "culture"; title: string }[] = [
  { key: "regional", title: "GLOBAL & REGIONAL" },
  { key: "wealth", title: "WEALTH, TECH & MEDIA" },
  { key: "culture", title: "CULTURE & DISCOVERY" },
];

interface Props {
  visible: boolean;
  categories: Category[];
  onClose: () => void;
}

export function CategoryDrawerModal({ visible, categories, onClose }: Props) {
  const router = useRouter();
  const isDark = useColorScheme() === "dark";
  const slideX = useRef(new Animated.Value(-DRAWER_WIDTH)).current;
  const backdropOpacity = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    if (visible) {
      slideX.setValue(-DRAWER_WIDTH);
      backdropOpacity.setValue(0);
      Animated.parallel([
        Animated.spring(slideX, {
          toValue: 0,
          damping: 24,
          stiffness: 240,
          mass: 0.9,
          useNativeDriver: true,
        }),
        Animated.timing(backdropOpacity, {
          toValue: 1,
          duration: 180,
          useNativeDriver: true,
        }),
      ]).start();
    }
  }, [visible, slideX, backdropOpacity]);

  const handleClose = () => {
    Animated.parallel([
      Animated.timing(slideX, {
        toValue: -DRAWER_WIDTH,
        duration: 160,
        useNativeDriver: true,
      }),
      Animated.timing(backdropOpacity, {
        toValue: 0,
        duration: 150,
        useNativeDriver: true,
      }),
    ]).start(() => onClose());
  };

  const navigateTo = (path: string) => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    onClose();
    router.push(path as never);
  };

  // Group categories cleanly while preserving any new dynamic categories from the API
  const grouped = GROUP_ORDER.map((grp) => ({
    ...grp,
    items: categories.filter(
      (c) => (CATEGORY_META[c.slug]?.group || "culture") === grp.key
    ),
  })).filter((g) => g.items.length > 0);

  return (
    <Modal
      visible={visible}
      transparent
      animationType="none"
      statusBarTranslucent
      onRequestClose={handleClose}
    >
      <View style={styles.root}>
        {/* Animated Scrim Backdrop */}
        <Animated.View style={[styles.backdrop, { opacity: backdropOpacity }]}>
          <Pressable style={StyleSheet.absoluteFill} onPress={handleClose} />
        </Animated.View>

        {/* Liquid Glass Left Drawer */}
        <Animated.View
          style={[
            styles.drawer,
            {
              width: DRAWER_WIDTH,
              transform: [{ translateX: slideX }],
              borderRightColor: isDark
                ? "rgba(255,255,255,0.14)"
                : "rgba(255,255,255,0.85)",
              backgroundColor: isDark
                ? "rgba(11, 18, 33, 0.92)"
                : "rgba(248, 250, 252, 0.94)",
            },
          ]}
        >
          <BlurView
            intensity={80}
            tint={isDark ? "dark" : "light"}
            style={StyleSheet.absoluteFill}
          />
          <SafeAreaView style={{ flex: 1 }} edges={["top", "bottom"]}>
            {/* Drawer Header */}
            <View
              style={[
                styles.drawerHeader,
                {
                  borderBottomColor: isDark
                    ? "rgba(255,255,255,0.1)"
                    : "rgba(15,23,42,0.08)",
                },
              ]}
            >
              <View>
                <Text
                  style={[
                    styles.brand,
                    { color: isDark ? "#FFFFFF" : TENUPS_COLORS.navy },
                  ]}
                >
                  TEN<Text style={{ color: TENUPS_COLORS.orange }}>UPS</Text>
                </Text>
                <Text style={styles.brandSub}>CATEGORIES &amp; RANKINGS</Text>
              </View>
              <Pressable
                onPress={handleClose}
                style={[
                  styles.closeBtn,
                  {
                    backgroundColor: isDark
                      ? "rgba(255,255,255,0.12)"
                      : "rgba(15,23,42,0.08)",
                  },
                ]}
              >
                <Ionicons
                  name="close"
                  size={20}
                  color={isDark ? "#FFF" : TENUPS_COLORS.navy}
                />
              </Pressable>
            </View>

            {/* Drawer Scroll Body */}
            <ScrollView
              contentContainerStyle={styles.scrollBody}
              showsVerticalScrollIndicator={false}
            >
              {/* Quick Shortcuts */}
              <View style={styles.quickRow}>
                <Pressable
                  onPress={() => navigateTo("/(tabs)/explore")}
                  style={[
                    styles.quickTile,
                    {
                      backgroundColor: isDark
                        ? "rgba(255,255,255,0.08)"
                        : "rgba(255,255,255,0.85)",
                    },
                  ]}
                >
                  <Ionicons name="search" size={16} color={TENUPS_COLORS.orange} />
                  <Text
                    style={[
                      styles.quickText,
                      { color: isDark ? "#F8FAFC" : TENUPS_COLORS.navy },
                    ]}
                  >
                    Search
                  </Text>
                </Pressable>
                <Pressable
                  onPress={() => navigateTo("/(tabs)/saved")}
                  style={[
                    styles.quickTile,
                    {
                      backgroundColor: isDark
                        ? "rgba(255,255,255,0.08)"
                        : "rgba(255,255,255,0.85)",
                    },
                  ]}
                >
                  <Ionicons name="bookmark" size={16} color={TENUPS_COLORS.orange} />
                  <Text
                    style={[
                      styles.quickText,
                      { color: isDark ? "#F8FAFC" : TENUPS_COLORS.navy },
                    ]}
                  >
                    Saved
                  </Text>
                </Pressable>
              </View>

              {/* Grouped Categories */}
              {grouped.map((group) => (
                <View key={group.key} style={styles.groupBlock}>
                  <Text style={styles.groupLabel}>{group.title}</Text>
                  <View
                    style={[
                      styles.groupCard,
                      {
                        backgroundColor: isDark
                          ? "rgba(30, 41, 59, 0.55)"
                          : "rgba(255, 255, 255, 0.8)",
                        borderColor: isDark
                          ? "rgba(255,255,255,0.08)"
                          : "rgba(15,23,42,0.06)",
                      },
                    ]}
                  >
                    {group.items.map((cat, idx) => {
                      const meta = CATEGORY_META[cat.slug];
                      const accent = cat.color || meta?.color || TENUPS_COLORS.orange;
                      const iconName: IoniconName = meta?.icon || "list-outline";
                      return (
                        <Pressable
                          key={cat.slug}
                          onPress={() => navigateTo(`/category/${cat.slug}`)}
                          style={({ pressed }) => [
                            styles.catRow,
                            idx > 0 && {
                              borderTopWidth: 1,
                              borderTopColor: isDark
                                ? "rgba(255,255,255,0.07)"
                                : "rgba(15,23,42,0.06)",
                            },
                            pressed && {
                              backgroundColor: isDark
                                ? "rgba(255,255,255,0.08)"
                                : "rgba(249,115,22,0.08)",
                            },
                          ]}
                        >
                          <View
                            style={[
                              styles.iconBadge,
                              { backgroundColor: `${accent}22` },
                            ]}
                          >
                            <Ionicons name={iconName} size={18} color={accent} />
                          </View>
                          <View style={{ flex: 1 }}>
                            <Text
                              style={[
                                styles.catName,
                                { color: isDark ? "#F8FAFC" : TENUPS_COLORS.navy },
                              ]}
                            >
                              {cat.name}
                            </Text>
                            {cat.articles_count > 0 && (
                              <Text style={styles.catMeta}>
                                {cat.articles_count} Top 10{" "}
                                {cat.articles_count === 1 ? "ranking" : "rankings"}
                              </Text>
                            )}
                          </View>
                          <Ionicons
                            name="chevron-forward"
                            size={16}
                            color={isDark ? "#64748B" : "#94A3B8"}
                          />
                        </Pressable>
                      );
                    })}
                  </View>
                </View>
              ))}
            </ScrollView>
          </SafeAreaView>
        </Animated.View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    flexDirection: "row",
  },
  backdrop: {
    ...StyleSheet.absoluteFill,
    backgroundColor: "rgba(2, 6, 23, 0.56)",
  },
  drawer: {
    height: "100%",
    borderRightWidth: 1,
    overflow: "hidden",
    shadowColor: "#000",
    shadowOffset: { width: 8, height: 0 },
    shadowOpacity: 0.3,
    shadowRadius: 24,
    elevation: 20,
  },
  drawerHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 18,
    paddingVertical: 14,
    borderBottomWidth: 1,
  },
  brand: {
    fontSize: 22,
    fontWeight: "900",
    letterSpacing: -0.6,
  },
  brandSub: {
    fontSize: 9,
    fontWeight: "800",
    letterSpacing: 1.6,
    color: "#94A3B8",
    marginTop: 1,
  },
  closeBtn: {
    width: 34,
    height: 34,
    borderRadius: 17,
    alignItems: "center",
    justifyContent: "center",
  },
  scrollBody: {
    padding: 16,
    paddingBottom: 32,
  },
  quickRow: {
    flexDirection: "row",
    gap: 10,
    marginBottom: 18,
  },
  quickTile: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 7,
    paddingVertical: 11,
    borderRadius: 16,
  },
  quickText: {
    fontSize: 13,
    fontWeight: "800",
  },
  groupBlock: {
    marginBottom: 18,
  },
  groupLabel: {
    fontSize: 10,
    fontWeight: "900",
    letterSpacing: 1.4,
    color: "#94A3B8",
    marginBottom: 8,
    paddingHorizontal: 4,
  },
  groupCard: {
    borderRadius: 20,
    borderWidth: 1,
    overflow: "hidden",
  },
  catRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 13,
    paddingVertical: 11,
  },
  iconBadge: {
    width: 34,
    height: 34,
    borderRadius: 11,
    alignItems: "center",
    justifyContent: "center",
  },
  catName: {
    fontSize: 15,
    fontWeight: "700",
  },
  catMeta: {
    fontSize: 11,
    color: "#94A3B8",
    fontWeight: "600",
    marginTop: 1,
  },
});
