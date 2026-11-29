import AsyncStorage from "@react-native-async-storage/async-storage";
import type { ArticleDetail } from "@/types/tenups";

const OFFLINE_INDEX_KEY = "tenups_offline_articles_v1";

/**
 * Persists full Top 10 articles locally so readers can open saved
 * articles with 100% offline reading support on Android & iOS.
 */
export async function cacheArticleOffline(article: ArticleDetail): Promise<void> {
  const map = await getOfflineArticlesMap();
  map[article.slug] = article;
  await AsyncStorage.setItem(OFFLINE_INDEX_KEY, JSON.stringify(map));
}

export async function removeOfflineArticle(slug: string): Promise<void> {
  const map = await getOfflineArticlesMap();
  delete map[slug];
  await AsyncStorage.setItem(OFFLINE_INDEX_KEY, JSON.stringify(map));
}

export async function getOfflineArticle(slug: string): Promise<ArticleDetail | null> {
  const map = await getOfflineArticlesMap();
  return map[slug] || null;
}

export async function listOfflineArticles(): Promise<ArticleDetail[]> {
  const map = await getOfflineArticlesMap();
  return Object.values(map);
}

async function getOfflineArticlesMap(): Promise<Record<string, ArticleDetail>> {
  try {
    const raw = await AsyncStorage.getItem(OFFLINE_INDEX_KEY);
    return raw ? (JSON.parse(raw) as Record<string, ArticleDetail>) : {};
  } catch {
    return {};
  }
}
