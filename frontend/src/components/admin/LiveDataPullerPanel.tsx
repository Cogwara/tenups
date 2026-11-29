"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  CheckCircle2,
  CloudDownload,
  ExternalLink,
  Globe,
  Loader2,
  Rss,
  Search,
  Sparkles,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { ArticleSummary, Category } from "@/types/tenups";

interface LiveSource {
  key: string;
  name: string;
  provider: string;
  category_slug: string;
  description: string;
  source_url: string;
  default_featured: boolean;
}

interface Props {
  token: string;
  categories: Category[];
  onPulled: (articles: ArticleSummary[]) => void;
}

export function LiveDataPullerPanel({ token, categories, onPulled }: Props) {
  const [sources, setSources] = useState<LiveSource[]>([]);
  const [publishImmediately, setPublishImmediately] = useState(true);
  const [setFeatured, setSetFeatured] = useState(true);
  const [pullingKey, setPullingKey] = useState<string | null>(null);
  const [pulledArticles, setPulledArticles] = useState<ArticleSummary[]>([]);
  const [errors, setErrors] = useState<{ source: string; error: string }[]>([]);

  // Custom RSS / Wikipedia inputs
  const [customMode, setCustomMode] = useState<"rss" | "wikipedia">("rss");
  const [customRssUrl, setCustomRssUrl] = useState("");
  const [wikiQuery, setWikiQuery] = useState("");
  const [customTitle, setCustomTitle] = useState("");
  const [customCategory, setCustomCategory] = useState("nigeria");

  useEffect(() => {
    apiFetch<{ sources: LiveSource[] }>("/admin/ingest/sources/", { token })
      .then((res) => setSources(res.sources || []))
      .catch(() => {});
  }, [token]);

  const runPull = async (body: Record<string, unknown>, keyLabel: string) => {
    setPullingKey(keyLabel);
    setErrors([]);
    try {
      const res = await apiFetch<{
        pulled_count: number;
        published_to_front_page: boolean;
        articles: ArticleSummary[];
        errors: { source: string; error: string }[];
      }>("/admin/ingest/pull/", {
        method: "POST",
        token,
        body: JSON.stringify({
          ...body,
          publish_immediately: publishImmediately,
          set_featured: setFeatured,
        }),
      });
      setPulledArticles(res.articles || []);
      setErrors(res.errors || []);
      if (res.articles?.length) {
        onPulled(res.articles);
      }
    } catch (err) {
      setErrors([
        {
          source: keyLabel,
          error: err instanceof Error ? err.message : "Live data pull failed.",
        },
      ]);
    } finally {
      setPullingKey(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* One-Click Front Page Hero Pull Card */}
      <div className="rounded-3xl bg-gradient-to-br from-[#0F172A] via-slate-900 to-[#0F172A] p-6 text-white shadow-lg sm:p-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#F97316]/20 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-[#F97316]">
              <CloudDownload className="h-3.5 w-3.5" /> Live Internet Data Engine
            </span>
            <h2 className="mt-3 font-display text-2xl font-black sm:text-3xl">
              Pull Real Data &amp; Create Front-Page Top 10 Lists
            </h2>
            <p className="mt-2 text-xs leading-relaxed text-slate-300 sm:text-sm">
              Fetch live verifiable data from the World Bank Open Data API, GitHub
              API, Spaceflight News API, Premium Times Nigeria, TechCabal, BBC
              News/Sport, Wikipedia, or any RSS feed — automatically structured
              into 10-to-1 ranked articles with citations.
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-5 text-xs">
              <label className="inline-flex cursor-pointer items-center gap-2 font-semibold">
                <input
                  type="checkbox"
                  checked={publishImmediately}
                  onChange={(e) => setPublishImmediately(e.target.checked)}
                  className="h-4 w-4 rounded accent-[#F97316]"
                />
                Publish directly to Front Page
              </label>
              <label className="inline-flex cursor-pointer items-center gap-2 font-semibold">
                <input
                  type="checkbox"
                  checked={setFeatured}
                  onChange={(e) => setSetFeatured(e.target.checked)}
                  className="h-4 w-4 rounded accent-[#F97316]"
                />
                Set top result as Homepage Hero
              </label>
            </div>
          </div>

          <div className="flex shrink-0 flex-col gap-2.5 sm:flex-row lg:flex-col">
            <button
              type="button"
              disabled={Boolean(pullingKey)}
              onClick={() =>
                runPull({ source_keys: ["front_page_pack"] }, "front_page_pack")
              }
              className="inline-flex items-center justify-center gap-2 rounded-2xl bg-[#F97316] px-6 py-3.5 text-sm font-black text-white shadow-lg transition hover:bg-[#EA580C] disabled:opacity-60"
            >
              {pullingKey === "front_page_pack" ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" /> Pulling 6 Live Top 10s...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" /> Pull Front-Page Pack (6 Live Top 10s)
                </>
              )}
            </button>
            <button
              type="button"
              disabled={Boolean(pullingKey)}
              onClick={() => runPull({ source_keys: ["all"] }, "all")}
              className="inline-flex items-center justify-center gap-2 rounded-2xl bg-white/10 px-5 py-2.5 text-xs font-bold text-white transition hover:bg-white/20 disabled:opacity-60"
            >
              {pullingKey === "all" ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" /> Pulling All Sources...
                </>
              ) : (
                <>Pull All {sources.length || 10} Live Sources</>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Pull Result Banner */}
      {pulledArticles.length > 0 && (
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5 dark:border-emerald-900 dark:bg-emerald-950/30">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="inline-flex items-center gap-2 text-sm font-bold text-emerald-900 dark:text-emerald-200">
              <CheckCircle2 className="h-5 w-5 text-[#16A34A]" />
              Successfully pulled {pulledArticles.length} live Top 10{" "}
              {pulledArticles.length === 1 ? "article" : "articles"}!
            </p>
            <Link
              href="/"
              className="inline-flex items-center gap-1 rounded-xl bg-[#16A34A] px-4 py-2 text-xs font-bold text-white hover:bg-emerald-700"
            >
              View Live Front Page <ExternalLink className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="mt-3 grid gap-2 sm:grid-cols-2">
            {pulledArticles.map((art) => (
              <Link
                key={art.id}
                href={`/article/${art.slug}`}
                className="flex items-center justify-between rounded-xl bg-white px-3.5 py-2.5 text-xs font-semibold text-slate-800 shadow-sm hover:text-[#F97316] dark:bg-slate-900 dark:text-slate-100"
              >
                <span className="truncate pr-2">{art.title}</span>
                <span className="shrink-0 rounded bg-orange-100 px-2 py-0.5 text-[10px] font-bold uppercase text-[#F97316]">
                  {art.category?.name}
                </span>
              </Link>
            ))}
          </div>
        </div>
      )}

      {errors.length > 0 && (
        <div className="rounded-2xl border border-red-200 bg-red-50 p-4 text-xs text-red-800 dark:border-red-900 dark:bg-red-950/40 dark:text-red-200">
          {errors.map((e, i) => (
            <p key={i}>
              <strong>{e.source}:</strong> {e.error}
            </p>
          ))}
        </div>
      )}

      {/* Individual Reliable Sources Grid */}
      <div>
        <h3 className="mb-3 font-display text-sm font-black uppercase tracking-wider text-slate-600 dark:text-slate-400">
          Reliable Verified Data Sources ({sources.length})
        </h3>
        <div className="grid gap-4 md:grid-cols-2">
          {sources.map((src) => {
            const isBusy = pullingKey === src.key;
            return (
              <div
                key={src.key}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded-md bg-orange-50 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#F97316] dark:bg-orange-950/40">
                      {src.category_slug}
                    </span>
                    <span className="text-[11px] font-semibold text-slate-500">
                      {src.provider}
                    </span>
                  </div>
                  <h4 className="mt-2 font-display text-base font-bold text-[#0F172A] dark:text-white">
                    {src.name}
                  </h4>
                  <p className="mt-1 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
                    {src.description}
                  </p>
                </div>
                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 dark:border-slate-800">
                  <a
                    href={src.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500 hover:text-[#F97316]"
                  >
                    Source <ExternalLink className="h-3 w-3" />
                  </a>
                  <button
                    type="button"
                    disabled={Boolean(pullingKey)}
                    onClick={() => runPull({ source_keys: [src.key] }, src.key)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-[#0F172A] px-4 py-2 text-xs font-bold text-white transition hover:bg-[#F97316] disabled:opacity-60"
                  >
                    {isBusy ? (
                      <>
                        <Loader2 className="h-3.5 w-3.5 animate-spin" /> Pulling...
                      </>
                    ) : (
                      <>
                        <CloudDownload className="h-3.5 w-3.5" /> Pull &amp; Create Top 10
                      </>
                    )}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Custom RSS Feed / Live Wikipedia Puller */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-display text-base font-black text-[#0F172A] dark:text-white">
              Custom Live Source Puller
            </h3>
            <p className="text-xs text-slate-500">
              Scrape any reliable RSS/Atom news feed URL or query Wikipedia live to build a custom Top 10.
            </p>
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setCustomMode("rss")}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold ${
                customMode === "rss"
                  ? "bg-[#0F172A] text-white dark:bg-[#F97316]"
                  : "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300"
              }`}
            >
              <Rss className="h-3.5 w-3.5" /> RSS / Feed URL
            </button>
            <button
              type="button"
              onClick={() => setCustomMode("wikipedia")}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold ${
                customMode === "wikipedia"
                  ? "bg-[#0F172A] text-white dark:bg-[#F97316]"
                  : "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300"
              }`}
            >
              <Globe className="h-3.5 w-3.5" /> Wikipedia Live Topic
            </button>
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-3">
          <div className="sm:col-span-2">
            {customMode === "rss" ? (
              <input
                type="url"
                value={customRssUrl}
                onChange={(e) => setCustomRssUrl(e.target.value)}
                placeholder="https://feeds.bbci.co.uk/news/world/africa/rss.xml"
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            ) : (
              <input
                type="text"
                value={wikiQuery}
                onChange={(e) => setWikiQuery(e.target.value)}
                placeholder="e.g., Largest cities in Nigeria, African national parks, Afrobeats artists"
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            )}
          </div>
          <select
            value={customCategory}
            onChange={(e) => setCustomCategory(e.target.value)}
            className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
          >
            {categories.map((c) => (
              <option key={c.slug} value={c.slug}>
                {c.name}
              </option>
            ))}
          </select>
          <div className="sm:col-span-2">
            <input
              type="text"
              value={customTitle}
              onChange={(e) => setCustomTitle(e.target.value)}
              placeholder="Optional custom Top 10 headline..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
          </div>
          <button
            type="button"
            disabled={
              Boolean(pullingKey) ||
              (customMode === "rss" ? !customRssUrl.trim() : !wikiQuery.trim())
            }
            onClick={() =>
              customMode === "rss"
                ? runPull(
                    {
                      custom_rss_url: customRssUrl.trim(),
                      custom_title: customTitle.trim(),
                      category_slug: customCategory,
                    },
                    "custom_rss"
                  )
                : runPull(
                    {
                      wikipedia_query: wikiQuery.trim(),
                      custom_title: customTitle.trim(),
                      category_slug: customCategory,
                    },
                    "custom_wiki"
                  )
            }
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#F97316] px-5 py-2.5 text-xs font-bold text-white hover:bg-[#EA580C] disabled:opacity-50"
          >
            {pullingKey === "custom_rss" || pullingKey === "custom_wiki" ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" /> Pulling...
              </>
            ) : (
              <>
                <Search className="h-3.5 w-3.5" /> Pull &amp; Build Top 10
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
