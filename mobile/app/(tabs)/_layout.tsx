import React from "react";
import { Platform, StyleSheet, useColorScheme } from "react-native";
import { Tabs } from "expo-router";
import { BlurView } from "expo-blur";
import { Ionicons } from "@expo/vector-icons";
import { TENUPS_COLORS } from "@/theme/glass";

export default function TabsLayout() {
  const isDark = useColorScheme() === "dark";

  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: TENUPS_COLORS.orange,
        tabBarInactiveTintColor: isDark ? "#94A3B8" : "#64748B",
        tabBarLabelStyle: { fontSize: 10, fontWeight: "700", marginBottom: 2 },
        tabBarStyle: {
          position: "absolute",
          left: 16,
          right: 16,
          bottom: Platform.OS === "ios" ? 22 : 14,
          height: 64,
          borderRadius: 32,
          borderTopWidth: 0,
          backgroundColor: "transparent",
          overflow: "hidden",
          borderWidth: 1,
          borderColor: isDark ? "rgba(255,255,255,0.16)" : "rgba(255,255,255,0.85)",
          shadowColor: "#0F172A",
          shadowOffset: { width: 0, height: 14 },
          shadowOpacity: 0.25,
          shadowRadius: 24,
          elevation: 10,
        },
        tabBarBackground: () => (
          <BlurView
            intensity={85}
            tint={isDark ? "dark" : "light"}
            style={StyleSheet.absoluteFill}
          />
        ),
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: "Discover",
          tabBarIcon: ({ color, focused }) => (
            <Ionicons name={focused ? "flame" : "flame-outline"} size={22} color={typeof color === "string" ? color : TENUPS_COLORS.orange} />
          ),
        }}
      />
      <Tabs.Screen
        name="explore"
        options={{
          title: "Explore",
          tabBarIcon: ({ color, focused }) => (
            <Ionicons name={focused ? "compass" : "compass-outline"} size={22} color={typeof color === "string" ? color : TENUPS_COLORS.orange} />
          ),
        }}
      />
      <Tabs.Screen
        name="saved"
        options={{
          title: "Saved",
          tabBarIcon: ({ color, focused }) => (
            <Ionicons name={focused ? "bookmark" : "bookmark-outline"} size={22} color={typeof color === "string" ? color : TENUPS_COLORS.orange} />
          ),
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: "Profile",
          tabBarIcon: ({ color, focused }) => (
            <Ionicons name={focused ? "person" : "person-outline"} size={22} color={typeof color === "string" ? color : TENUPS_COLORS.orange} />
          ),
        }}
      />
    </Tabs>
  );
}
