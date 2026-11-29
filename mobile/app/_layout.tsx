import React, { useEffect } from "react";
import { useColorScheme } from "react-native";
import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useAuthStore } from "@/lib/authStore";

export default function RootLayout() {
  const hydrate = useAuthStore((s) => s.hydrate);
  const scheme = useColorScheme();

  useEffect(() => {
    hydrate();
  }, [hydrate]);

  return (
    <>
      <StatusBar style={scheme === "dark" ? "light" : "dark"} />
      <Stack screenOptions={{ headerShown: false }}>
        <Stack.Screen name="(tabs)" />
        <Stack.Screen name="article/[slug]" options={{ animation: "slide_from_right" }} />
        <Stack.Screen name="item/[slug]/[number]" options={{ animation: "slide_from_right" }} />
        <Stack.Screen name="category/[slug]" options={{ animation: "slide_from_right" }} />
        <Stack.Screen name="login" options={{ presentation: "modal" }} />
        <Stack.Screen name="register" options={{ presentation: "modal" }} />
      </Stack>
    </>
  );
}
