"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Flame, Search } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { ArticleSummary, AuthorPublic, Category, Tag } from "@/types/tenups";
import { ArticleCard } from "@/components/editorial/ArticleCard";

interface SearchResponse {
  query: string;
  total_articles: number;
  articles: ArticleSummary[];
  categories: Category[];
  tags: Tag[];
  authors: AuthorPublic[];
  autocomplete: string[];
  trending_searches: string[];
}

function SearchContent() {
  const sp = useSearchParams();
  const router = useRouter();
  const [q, setQ] = useState(sp.get("q") || "");
  const [category, setCategory] = useState(sp.get("category") || "");
  const [articleType, setArticleType] = useState(sp.get("article_type") || "");
  const [dateFrom, setDateFrom] = useState(sp.get("date_from") || "");
  const [data, setData] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const runSearch = async (paramsObj: {
    q: string;
    category: string;
    articleType: string;
    dateFrom: string;
  }) => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (paramsObj.q) params.set("q", paramsObj.q);
      if (paramsObj.category) params.set("category", paramsObj.category);
      if (paramsObj.articleType) params.set("article_type", paramsObj.articleType);
      if (paramsObj.dateFrom) params.set("date_from", paramsObj.dateFrom);
      const res = await apiFetch<SearchResponse>(`/search/?${params.toString()}`);
      setData(res);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runSearch({
      q: sp.get("q") || "",
      category: sp.get("category") || "",
      articleType: sp.get("article_type") || "",
      dateFrom: sp.get("date_from") || "",
    });
  }, [sp]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (category) params.set("category", category);
    if (articleType) params.set("article_type", articleType);
    if (dateFrom) params.set("date_from", dateFrom);
    router.push(`/search?${params.toString()}`);
  };

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-8">
      <div className="rounded-3xl bg-[#0F172A] p-6 text-white sm:p-10">
        <h1 className="font-display text-3xl font-black sm:text-4xl">
          Search TENUPS
        </h1>
        <p className="mt-1 text-sm text-slate-300">
          Search Top 10 rankings, categories, tags, and editorial authors.
        </p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div className="flex flex-col gap-3 sm:flex-row">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Try 'Nigeria fintech', 'Africa', 'AI', 'football'..."
                className="w-full rounded-xl border border-slate-700 bg-slate-900 py-3 pl-11 pr-4 text-sm text-white placeholder:text-slate-400 focus:border-[#F97316] focus:outline-none"
              />
            </div>
            <button
              type="submit"
              className="rounded-xl bg-[#F97316] px-6 py-3 text-sm font-bold text-white hover:bg-[#EA580C]"
            >
              Search
            </button>
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-200"
            >
              <option value="">All Categories</option>
              {["world", "africa", "nigeria", "youtube", "forbes", "technology", "business", "entertainment", "sports", "science", "history", "lifestyle"].map((c) => (
                <option key={c} value={c}>{c.toUpperCase()}</option>
              ))}
            </select>

            <select
              value={articleType}
              onChange={(e) => setArticleType(e.target.value)}
              className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-200"
            >
              <option value="">All Formats</option>
              <option value="top_10">Top 10</option>
              <option value="top_20">Top 20</option>
              <option value="ranked_list">Ranked List</option>
              <option value="comparison">Comparison</option>
              <option value="explainer">Explainer</option>
            </select>

            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-200"
              aria-label="Published after date"
            />
          </div>
        </form>

        {/* Trending Searches */}
        {data?.trending_searches && data.trending_searches.length > 0 && (
          <div className="mt-5 flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 text-xs font-bold text-[#F97316]">
              <Flame className="h-3.5 w-3.5" /> Trending:
            </span>
            {data.trending_searches.map((term) => (
              <button
                key={term}
                type="button"
                onClick={() => {
                  setQ(term);
                  router.push(`/search?q=${encodeURIComponent(term)}`);
                }}
                className="rounded-full bg-white/10 px-3 py-1 text-xs font-medium hover:bg-[#F97316]"
              >
                {term}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Matching Categories / Tags / Authors */}
      {data && (data.categories.length > 0 || data.tags.length > 0 || data.authors.length > 0) && (
        <div className="flex flex-wrap gap-3">
          {data.categories.map((c) => (
            <Link
              key={c.slug}
              href={`/category/${c.slug}`}
              className="rounded-xl bg-orange-50 px-3 py-1.5 text-xs font-bold text-[#F97316] dark:bg-orange-950/30"
            >
              Category: {c.name}
            </Link>
          ))}
          {data.tags.map((t) => (
            <button
              key={t.slug}
              type="button"
              onClick={() => router.push(`/search?q=${encodeURIComponent(t.name)}`)}
              className="rounded-xl bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 dark:bg-slate-800 dark:text-slate-300"
            >
              #{t.name}
            </button>
          ))}
          {data.authors.map((a) => (
            <Link
              key={a.id}
              href="/authors"
              className="rounded-xl bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 dark:bg-slate-800 dark:text-slate-300"
            >
              Author: {a.full_name}
            </Link>
          ))}
        </div>
      )}

      {/* Results */}
      {loading ? (
        <p className="py-12 text-center text-sm text-slate-500">Searching TENUPS...</p>
      ) : data ? (
        <div className="space-y-4">
          <p className="text-sm font-semibold text-slate-600 dark:text-slate-400">
            Found {data.total_articles} matching{" "}
            {data.total_articles === 1 ? "article" : "articles"}
            {data.query ? ` for "${data.query}"` : ""}
          </p>
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {data.articles.map((art) => (
              <ArticleCard key={art.id} article={art} />
            ))}
          </div>
        </div>
      ) : null}
    </div>
  );
}

export default function SearchPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-7xl px-4 py-12">Loading search...</div>}>
      <SearchContent />
    </Suspense>
  );
}
