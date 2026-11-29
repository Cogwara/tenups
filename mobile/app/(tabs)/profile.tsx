import React, { useState } from "react";
import { Alert, Pressable, ScrollView, StyleSheet, Text, View, useColorScheme } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import { useAuthStore } from "@/lib/authStore";
import { registerForPushNotifications } from "@/lib/notifications";
import { apiFetch } from "@/lib/api";
import { GlassCard, LiquidBackground } from "@/components/GlassCard";
import { TENUPS_COLORS } from "@/theme/glass";
import type { UserSession } from "@/types/tenups";

const CURRENCIES = ["USD", "NGN", "GBP", "EUR"] as const;

export default function ProfileScreen() {
  const router = useRouter();
  const isDark = useColorScheme() === "dark";
  const { user, accessToken, updateUser, signOut } = useAuthStore();
  const [pushStatus, setPushStatus] = useState("");

  const enablePush = async () => {
    const token = await registerForPushNotifications(accessToken);
    if (token) {
      setPushStatus("Push notifications enabled!");
    } else {
      Alert.alert("Push Notifications", "Test push notifications on a physical Android or iOS device.");
    }
  };

  const setCurrency = async (curr: string) => {
    if (!accessToken) return;
    try {
      const updated = await apiFetch<UserSession>("/reader/profile/", {
        method: "PATCH",
        token: accessToken,
        body: JSON.stringify({ preferred_currency: curr }),
      });
      await updateUser(updated);
    } catch {
      // ignore
    }
  };

  return (
    <LiquidBackground>
      <SafeAreaView style={{ flex: 1 }} edges={["top"]}>
        <ScrollView contentContainerStyle={styles.container}>
          <Text style={[styles.heading, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
            Profile &amp; Settings
          </Text>

          {user ? (
            <>
              <GlassCard darkSurface radius={28} style={{ padding: 22, marginBottom: 16 }}>
                <View style={styles.avatar}>
                  <Ionicons name="person" size={28} color="#FFF" />
                </View>
                <Text style={styles.userName}>{user.full_name}</Text>
                <Text style={styles.userEmail}>{user.email}</Text>
                <View style={styles.rolePill}>
                  <Text style={styles.roleText}>{user.role?.name || user.role_slug}</Text>
                </View>
              </GlassCard>

              <GlassCard radius={24} style={{ padding: 18, marginBottom: 16 }}>
                <Text style={[styles.label, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
                  Preferred Currency
                </Text>
                <View style={styles.row}>
                  {CURRENCIES.map((c) => {
                    const active = (user.profile?.preferred_currency || "USD") === c;
                    return (
                      <Pressable
                        key={c}
                        onPress={() => setCurrency(c)}
                        style={[styles.pill, active && { backgroundColor: TENUPS_COLORS.orange }]}
                      >
                        <Text style={[styles.pillText, active && { color: "#FFF" }]}>{c}</Text>
                      </Pressable>
                    );
                  })}
                </View>
              </GlassCard>

              <GlassCard radius={24} style={{ padding: 18, marginBottom: 16 }}>
                <Text style={[styles.label, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
                  Push Notifications
                </Text>
                <Text style={{ color: "#64748B", fontSize: 12, marginBottom: 12 }}>
                  Get notified when new Top 10 rankings publish in your favorite categories.
                </Text>
                <Pressable onPress={enablePush} style={styles.primaryBtn}>
                  <Text style={styles.primaryBtnText}>Enable Push Alerts</Text>
                </Pressable>
                {pushStatus ? <Text style={{ color: TENUPS_COLORS.success, fontSize: 12, marginTop: 8 }}>{pushStatus}</Text> : null}
              </GlassCard>

              <Pressable
                onPress={signOut}
                style={[styles.primaryBtn, { backgroundColor: TENUPS_COLORS.error }]}
              >
                <Text style={styles.primaryBtnText}>Sign Out</Text>
              </Pressable>
            </>
          ) : (
            <GlassCard style={{ padding: 24 }}>
              <Text style={[styles.label, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
                Sign in to TENUPS
              </Text>
              <Text style={{ color: "#64748B", fontSize: 13, marginBottom: 18, lineHeight: 19 }}>
                Sync saved Top 10 rankings for offline reading, track history, vote in reader polls, and get breaking alerts.
              </Text>
              <Pressable onPress={() => router.push("/login")} style={styles.primaryBtn}>
                <Text style={styles.primaryBtnText}>Sign In</Text>
              </Pressable>
              <Pressable
                onPress={() => router.push("/register")}
                style={[styles.primaryBtn, { backgroundColor: TENUPS_COLORS.navy, marginTop: 10 }]}
              >
                <Text style={styles.primaryBtnText}>Create Free Account</Text>
              </Pressable>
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
  avatar: {
    width: 56,
    height: 56,
    borderRadius: 20,
    backgroundColor: TENUPS_COLORS.orange,
    alignItems: "center",
    justifyContent: "center",
    marginBottom: 12,
  },
  userName: { color: "#FFF", fontSize: 22, fontWeight: "900" },
  userEmail: { color: "#CBD5E1", fontSize: 13, marginTop: 2 },
  rolePill: {
    alignSelf: "flex-start",
    backgroundColor: "rgba(255,255,255,0.16)",
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 99,
    marginTop: 10,
  },
  roleText: { color: TENUPS_COLORS.orange, fontSize: 11, fontWeight: "800", textTransform: "uppercase" },
  label: { fontSize: 16, fontWeight: "800", marginBottom: 10 },
  row: { flexDirection: "row", gap: 8 },
  pill: {
    flex: 1,
    paddingVertical: 10,
    borderRadius: 14,
    alignItems: "center",
    backgroundColor: "rgba(148,163,184,0.16)",
  },
  pillText: { fontSize: 12, fontWeight: "800", color: "#64748B" },
  primaryBtn: {
    backgroundColor: TENUPS_COLORS.orange,
    paddingVertical: 14,
    borderRadius: 16,
    alignItems: "center",
  },
  primaryBtnText: { color: "#FFF", fontSize: 14, fontWeight: "800" },
});
