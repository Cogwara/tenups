import type { MetadataRoute } from "next";
import { apiFetch } from "@/lib/api";
import type { ArticleSummary, Category, PaginatedResponse } from "@/types/tenups";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3010";
  const staticRoutes = [
    "",
    "/trending",
    "/search",
    "/authors",
    "/newsletter",
    "/suggest-a-topic",
    "/about",
    "/contact",
    "/advertise",
    "/editorial-policy",
    "/corrections-policy",
    "/privacy-policy",
    "/terms",
  ].map((path) => ({
    url: `${siteUrl}${path}`,
    lastModified: new Date(),
  }));

  try {
    const [categories, articles] = await Promise.all([
      apiFetch<Category[]>("/categories/"),
      apiFetch<PaginatedResponse<ArticleSummary>>("/articles/?page_size=100"),
    ]);

    const catEntries = categories.map((c) => ({
      url: `${siteUrl}/category/${c.slug}`,
      lastModified: new Date(),
    }));
    const artEntries = (articles.results || []).map((a) => ({
      url: `${siteUrl}/article/${a.slug}`,
      lastModified: a.updated_at ? new Date(a.updated_at) : new Date(),
    }));
    return [...staticRoutes, ...catEntries, ...artEntries];
  } catch {
    return staticRoutes;
  }
}
