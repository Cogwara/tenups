import { Platform } from "react-native";
import * as Device from "expo-device";
import * as Notifications from "expo-notifications";
import { apiFetch } from "@/lib/api";

Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowBanner: true,
    shouldShowList: true,
    shouldPlaySound: true,
    shouldSetBadge: false,
  }),
});

export async function registerForPushNotifications(accessToken: string | null): Promise<string | null> {
  if (!Device.isDevice) {
    return null;
  }

  const { status: existing } = await Notifications.getPermissionsAsync();
  let finalStatus = existing;
  if (existing !== "granted") {
    const { status } = await Notifications.requestPermissionsAsync();
    finalStatus = status;
  }
  if (finalStatus !== "granted") {
    return null;
  }

  if (Platform.OS === "android") {
    await Notifications.setNotificationChannelAsync("tenups-default", {
      name: "TENUPS Rankings",
      importance: Notifications.AndroidImportance.DEFAULT,
      lightColor: "#F97316",
    });
  }

  const tokenData = await Notifications.getExpoPushTokenAsync();
  const pushToken = tokenData.data;

  if (accessToken && pushToken) {
    await apiFetch("/reader/profile/", {
      method: "PATCH",
      token: accessToken,
      body: JSON.stringify({
        push_device_token: pushToken,
        push_notifications: true,
      }),
    }).catch(() => {});
  }

  return pushToken;
}
