import React from "react";
import { Flame } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { ArticleSummary, PaginatedResponse } from "@/types/tenups";
import { ArticleCard } from "@/components/editorial/ArticleCard";

export const dynamic = "force-dynamic";

export default async function TrendingPage() {
  const res = await apiFetch<PaginatedResponse<ArticleSummary>>("/articles/trending/").catch(() => ({
    results: [],
  }));
  const articles = res.results || [];

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-10">
      <div className="flex items-center gap-3">
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#F97316] text-white">
          <Flame className="h-6 w-6" />
        </div>
        <div>
          <h1 className="font-display text-3xl font-black text-[#0F172A] dark:text-white">
            Trending Top 10 Stories
          </h1>
          <p className="text-sm text-slate-500">
            The most talked-about rankings across the world, Africa, and Nigeria right now.
          </p>
        </div>
      </div>

      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {articles.map((art) => (
          <ArticleCard key={art.id} article={art} />
        ))}
      </div>
    </div>
  );
}
