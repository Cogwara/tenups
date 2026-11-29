import React from "react";
import { StyleSheet, View, ViewStyle, useColorScheme } from "react-native";
import { BlurView } from "expo-blur";
import { LinearGradient } from "expo-linear-gradient";

interface GlassCardProps {
  children: React.ReactNode;
  style?: ViewStyle;
  intensity?: number;
  radius?: number;
  darkSurface?: boolean;
}

/**
 * Apple iPhone Liquid Glass container using native BlurView + subtle specular top edge highlight.
 */
export function GlassCard({
  children,
  style,
  intensity = 42,
  radius = 26,
  darkSurface = false,
}: GlassCardProps) {
  const scheme = useColorScheme();
  const isDark = darkSurface || scheme === "dark";

  return (
    <View
      style={[
        styles.wrapper,
        {
          borderRadius: radius,
          borderColor: isDark
            ? "rgba(255, 255, 255, 0.14)"
            : "rgba(255, 255, 255, 0.78)",
        },
        style,
      ]}
    >
      <BlurView
        intensity={intensity}
        tint={isDark ? "dark" : "light"}
        style={StyleSheet.absoluteFill}
      />
      <LinearGradient
        colors={
          isDark
            ? ["rgba(30, 41, 59, 0.65)", "rgba(15, 23, 42, 0.50)"]
            : ["rgba(255, 255, 255, 0.78)", "rgba(255, 255, 255, 0.52)"]
        }
        start={{ x: 0, y: 0 }}
        end={{ x: 1, y: 1 }}
        style={StyleSheet.absoluteFill}
      />
      <View style={styles.content}>{children}</View>
    </View>
  );
}

export function LiquidBackground({ children }: { children: React.ReactNode }) {
  const isDark = useColorScheme() === "dark";
  return (
    <LinearGradient
      colors={
        isDark
          ? ["#060B16", "#0F172A", "#0B1325"]
          : ["#EEF2F7", "#F8FAFC", "#FFF7ED"]
      }
      start={{ x: 0, y: 0 }}
      end={{ x: 1, y: 1 }}
      style={{ flex: 1 }}
    >
      {children}
    </LinearGradient>
  );
}

const styles = StyleSheet.create({
  wrapper: {
    overflow: "hidden",
    borderWidth: 1,
    shadowColor: "#0F172A",
    shadowOffset: { width: 0, height: 12 },
    shadowOpacity: 0.14,
    shadowRadius: 24,
    elevation: 6,
  },
  content: {
    position: "relative",
  },
});
