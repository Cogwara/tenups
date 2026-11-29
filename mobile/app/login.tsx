import React, { useState } from "react";
import { Alert, Pressable, StyleSheet, Text, TextInput, View, useColorScheme } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { apiFetch } from "@/lib/api";
import { useAuthStore } from "@/lib/authStore";
import { GlassCard, LiquidBackground } from "@/components/GlassCard";
import { TENUPS_COLORS } from "@/theme/glass";
import type { UserSession } from "@/types/tenups";

export default function MobileLoginScreen() {
  const router = useRouter();
  const isDark = useColorScheme() === "dark";
  const setSession = useAuthStore((s) => s.setSession);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const handleLogin = async () => {
    setLoading(true);
    try {
      const res = await apiFetch<{
        user: UserSession;
        tokens: { access: string; refresh: string };
      }>("/auth/login/", {
        method: "POST",
        body: JSON.stringify({ email: email.trim(), password }),
      });
      await setSession(res.user, res.tokens.access, res.tokens.refresh);
      router.replace("/(tabs)/profile");
    } catch (e) {
      Alert.alert("Sign In Failed", e instanceof Error ? e.message : "Invalid credentials.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <LiquidBackground>
      <SafeAreaView style={styles.wrap}>
        <GlassCard radius={30} style={{ padding: 24 }}>
          <Text style={[styles.brand, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
            TEN<Text style={{ color: TENUPS_COLORS.orange }}>UPS</Text>
          </Text>
          <Text style={[styles.sub, { color: isDark ? "#CBD5E1" : "#64748B" }]}>
            Sign in with your TENUPS account
          </Text>

          <View style={{ gap: 12, marginTop: 20 }}>
            <TextInput
              value={email}
              onChangeText={setEmail}
              placeholder="Email address"
              placeholderTextColor="#94A3B8"
              autoCapitalize="none"
              keyboardType="email-address"
              style={[styles.input, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}
            />
            <TextInput
              value={password}
              onChangeText={setPassword}
              placeholder="Password"
              placeholderTextColor="#94A3B8"
              secureTextEntry
              style={[styles.input, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}
            />
            <Pressable onPress={handleLogin} disabled={loading} style={styles.btn}>
              <Text style={styles.btnText}>{loading ? "Signing In..." : "Sign In"}</Text>
            </Pressable>
            <Pressable onPress={() => router.back()} style={{ alignItems: "center", paddingTop: 6 }}>
              <Text style={{ color: "#64748B", fontWeight: "700", fontSize: 13 }}>Cancel</Text>
            </Pressable>
          </View>
        </GlassCard>
      </SafeAreaView>
    </LiquidBackground>
  );
}

const styles = StyleSheet.create({
  wrap: { flex: 1, justifyContent: "center", padding: 20 },
  brand: { fontSize: 30, fontWeight: "900", textAlign: "center" },
  sub: { fontSize: 13, textAlign: "center", marginTop: 4 },
  input: {
    borderRadius: 16,
    paddingHorizontal: 16,
    paddingVertical: 14,
    backgroundColor: "rgba(148,163,184,0.16)",
    fontSize: 15,
  },
  btn: {
    backgroundColor: TENUPS_COLORS.orange,
    paddingVertical: 15,
    borderRadius: 16,
    alignItems: "center",
    marginTop: 6,
  },
  btnText: { color: "#FFF", fontSize: 15, fontWeight: "800" },
});
