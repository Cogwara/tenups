import React, { useState } from "react";
import { Alert, Pressable, StyleSheet, Text, TextInput, View, useColorScheme } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { apiFetch } from "@/lib/api";
import { useAuthStore } from "@/lib/authStore";
import { GlassCard, LiquidBackground } from "@/components/GlassCard";
import { TENUPS_COLORS } from "@/theme/glass";
import type { UserSession } from "@/types/tenups";

export default function MobileRegisterScreen() {
  const router = useRouter();
  const isDark = useColorScheme() === "dark";
  const setSession = useAuthStore((s) => s.setSession);
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const handleRegister = async () => {
    setLoading(true);
    try {
      const res = await apiFetch<{
        user: UserSession;
        tokens: { access: string; refresh: string };
      }>("/auth/register/", {
        method: "POST",
        body: JSON.stringify({
          first_name: firstName.trim(),
          last_name: lastName.trim(),
          email: email.trim(),
          password,
        }),
      });
      await setSession(res.user, res.tokens.access, res.tokens.refresh);
      router.replace("/(tabs)/profile");
    } catch (e) {
      Alert.alert("Registration Failed", e instanceof Error ? e.message : "Could not create account.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <LiquidBackground>
      <SafeAreaView style={styles.wrap}>
        <GlassCard radius={30} style={{ padding: 24 }}>
          <Text style={[styles.brand, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}>
            Join TEN<Text style={{ color: TENUPS_COLORS.orange }}>UPS</Text>
          </Text>
          <Text style={[styles.sub, { color: isDark ? "#CBD5E1" : "#64748B" }]}>
            Save rankings offline &amp; vote in reader polls
          </Text>

          <View style={{ gap: 12, marginTop: 18 }}>
            <TextInput
              value={firstName}
              onChangeText={setFirstName}
              placeholder="First name"
              placeholderTextColor="#94A3B8"
              style={[styles.input, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}
            />
            <TextInput
              value={lastName}
              onChangeText={setLastName}
              placeholder="Last name"
              placeholderTextColor="#94A3B8"
              style={[styles.input, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}
            />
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
              placeholder="Password (min. 8 characters)"
              placeholderTextColor="#94A3B8"
              secureTextEntry
              style={[styles.input, { color: isDark ? "#FFF" : TENUPS_COLORS.navy }]}
            />
            <Pressable onPress={handleRegister} disabled={loading} style={styles.btn}>
              <Text style={styles.btnText}>{loading ? "Creating Account..." : "Create Account"}</Text>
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
  brand: { fontSize: 28, fontWeight: "900", textAlign: "center" },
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
