"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  CheckCircle2,
  Clock,
  CloudDownload,
  ExternalLink,
  Globe,
  Loader2,
  Play,
  RefreshCw,
  Rss,
  Search,
  Sparkles,
  Square,
} from "lucide-react";
import { apiFetch, formatDate } from "@/lib/api";
import type { ArticleSummary, Category } from "@/types/tenups";

interface LiveSource {
  key: string;
  name: string;
  provider: string;
  category_slug: string;
  description: string;
  source_url: string;
  kind: string;
  already_pulled: boolean;
  rolling_live: boolean;
}

interface IngestionStatus {
  total_catalog_sources: number;
  unseen_fresh_sources: number;
  total_published_articles: number;
  auto_pull_interval_minutes: number;
  last_pull_at: string | null;
  last_pull_summary: string | null;
  last_pull_type: string | null;
}

interface Props {
  token: string;
  categories: Category[];
  onPulled: (articles: ArticleSummary[]) => void;
}

export function LiveDataPullerPanel({ token, categories, onPulled }: Props) {
  const [sources, setSources] = useState<LiveSource[]>([]);
  const [statusInfo, setStatusInfo] = useState<IngestionStatus | null>(null);
  const [publishImmediately, setPublishImmediately] = useState(true);
  const [setFeatured, setSetFeatured] = useState(true);
  const [batchCount, setBatchCount] = useState(3);
  const [filterCategory, setFilterCategory] = useState("");
  const [catalogFilter, setCatalogFilter] = useState("");
  const [pullingKey, setPullingKey] = useState<string | null>(null);
  const [pulledArticles, setPulledArticles] = useState<ArticleSummary[]>([]);
  const [errors, setErrors] = useState<{ source: string; error: string }[]>([]);
  const [bulkProgress, setBulkProgress] = useState<{
    processed: number;
    total: number;
    created: number;
    updated: number;
    failed: number;
    currentLabel: string;
  } | null>(null);
  const cancelBulkRef = useRef(false);

  // Custom RSS / Wikipedia / YouTube inputs
  const [customMode, setCustomMode] = useState<"rss" | "wikipedia" | "youtube">("rss");
  const [customRssUrl, setCustomRssUrl] = useState("");
  const [wikiQuery, setWikiQuery] = useState("");
  const [youtubeChannelInput, setYoutubeChannelInput] = useState("");
  const [customTitle, setCustomTitle] = useState("");
  const [customCategory, setCustomCategory] = useState("nigeria");

  const loadSources = useCallback(async () => {
    try {
      const res = await apiFetch<{
        status: IngestionStatus;
        sources: LiveSource[];
      }>("/admin/ingest/sources/", { token });
      setSources(res.sources || []);
      setStatusInfo(res.status || null);
    } catch {
      // ignore
    }
  }, [token]);

  useEffect(() => {
    loadSources();
  }, [loadSources]);

  const runPull = async (body: Record<string, unknown>, keyLabel: string) => {
    setPullingKey(keyLabel);
    setErrors([]);
    try {
      const res = await apiFetch<{
        pulled_count: number;
        published_to_front_page: boolean;
        status?: IngestionStatus;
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
      if (res.status) setStatusInfo(res.status);
      loadSources();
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

  const targetBulkSources = sources.filter(
    (s) => !filterCategory || s.category_slug === filterCategory
  );

  const runPullAllAndUpdate = async () => {
    const queue = targetBulkSources;
    if (!queue.length || pullingKey) return;

    cancelBulkRef.current = false;
    setPullingKey("pull_all_update");
    setPulledArticles([]);
    setErrors([]);

    const CHUNK_SIZE = 3;
    const accumulatedArticles: ArticleSummary[] = [];
    const accumulatedErrors: { source: string; error: string }[] = [];
    let processed = 0;
    let created = 0;
    let updated = 0;

    setBulkProgress({
      processed: 0,
      total: queue.length,
      created: 0,
      updated: 0,
      failed: 0,
      currentLabel: queue
        .slice(0, CHUNK_SIZE)
        .map((s) => s.provider)
        .join(", "),
    });

    try {
      for (let i = 0; i < queue.length; i += CHUNK_SIZE) {
        if (cancelBulkRef.current) break;
        const chunk = queue.slice(i, i + CHUNK_SIZE);
        setBulkProgress({
          processed,
          total: queue.length,
          created,
          updated,
          failed: accumulatedErrors.length,
          currentLabel: chunk.map((s) => s.name).join(" • "),
        });

        try {
          const res = await apiFetch<{
            pulled_count: number;
            created_count?: number;
            updated_count?: number;
            status?: IngestionStatus;
            articles: ArticleSummary[];
            errors: { source: string; error: string }[];
          }>("/admin/ingest/pull/", {
            method: "POST",
            token,
            body: JSON.stringify({
              source_keys: chunk.map((s) => s.key),
              publish_immediately: publishImmediately,
              set_featured: i === 0 && setFeatured,
              update_existing: true,
            }),
          });

          if (res.articles?.length) {
            accumulatedArticles.push(...res.articles);
            setPulledArticles([...accumulatedArticles]);
          }
          created += res.created_count ?? 0;
          updated += res.updated_count ?? 0;
          if (res.errors?.length) {
            accumulatedErrors.push(...res.errors);
            setErrors([...accumulatedErrors]);
          }
          if (res.status) setStatusInfo(res.status);
        } catch (err) {
          accumulatedErrors.push({
            source: chunk.map((s) => s.key).join(", "),
            error: err instanceof Error ? err.message : "Batch failed",
          });
          setErrors([...accumulatedErrors]);
        }

        processed = Math.min(queue.length, i + chunk.length);
        setBulkProgress({
          processed,
          total: queue.length,
          created,
          updated,
          failed: accumulatedErrors.length,
          currentLabel:
            processed >= queue.length ? "Sync complete!" : "Preparing next batch...",
        });
      }

      loadSources();
      if (accumulatedArticles.length) {
        onPulled(accumulatedArticles);
      }
    } finally {
      setPullingKey(null);
    }
  };

  const visibleSources = sources.filter(
    (s) => !catalogFilter || s.category_slug === catalogFilter
  );

  return (
    <div className="space-y-6">
      {/* Fresh-Every-Click & 30-Minute Auto-Pull Control Hero */}
      <div className="glass-dark rounded-[30px] p-6 text-white sm:p-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
          <div className="max-w-2xl">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#F97316]/25 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-[#F97316]">
                <RefreshCw className="h-3.5 w-3.5" /> Fresh Every Pull
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/20 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-emerald-300">
                <Clock className="h-3.5 w-3.5" /> Auto-Pull: Every{" "}
                {statusInfo?.auto_pull_interval_minutes || 30} Mins
              </span>
            </div>

            <h2 className="mt-3 font-display text-2xl font-black sm:text-3xl">
              Pull Brand-New Top 10 Articles Every Time
            </h2>
            <p className="mt-2 text-xs leading-relaxed text-slate-300 sm:text-sm">
              Every click automatically skips previously published lists and pulls
              brand-new Top 10 rankings across{" "}
              <strong>{statusInfo?.total_catalog_sources || 77} live sources</strong>{" "}
              (Forbes Real-Time Billionaires, YouTube Top 10 Channels, World Bank API, GitHub API, Wikipedia Trending &amp; Discovery,
              Spaceflight News, Hacker News, Premium Times Nigeria, TechCabal, and
              BBC Feeds).
            </p>

            {/* Quick Controls */}
            <div className="mt-4 flex flex-wrap items-center gap-3 text-xs">
              <select
                value={batchCount}
                onChange={(e) => setBatchCount(Number(e.target.value))}
                className="rounded-xl border border-white/15 bg-white/10 px-3 py-2 text-xs font-bold text-white"
              >
                <option value={1} className="text-slate-900">Pull 1 New Article</option>
                <option value={3} className="text-slate-900">Pull 3 New Articles</option>
                <option value={5} className="text-slate-900">Pull 5 New Articles</option>
              </select>

              <select
                value={filterCategory}
                onChange={(e) => setFilterCategory(e.target.value)}
                className="rounded-xl border border-white/15 bg-white/10 px-3 py-2 text-xs font-bold text-white"
              >
                <option value="" className="text-slate-900">All Categories (Mixed)</option>
                {categories.map((c) => (
                  <option key={c.slug} value={c.slug} className="text-slate-900">
                    Only {c.name}
                  </option>
                ))}
              </select>

              <label className="inline-flex cursor-pointer items-center gap-1.5 font-semibold">
                <input
                  type="checkbox"
                  checked={publishImmediately}
                  onChange={(e) => setPublishImmediately(e.target.checked)}
                  className="h-4 w-4 rounded accent-[#F97316]"
                />
                Publish to Front Page
              </label>
              <label className="inline-flex cursor-pointer items-center gap-1.5 font-semibold">
                <input
                  type="checkbox"
                  checked={setFeatured}
                  onChange={(e) => setSetFeatured(e.target.checked)}
                  className="h-4 w-4 rounded accent-[#F97316]"
                />
                Feature #1 in Hero
              </label>
            </div>
          </div>

          <div className="flex shrink-0 flex-col gap-2.5">
            <button
              type="button"
              disabled={Boolean(pullingKey)}
              onClick={() =>
                runPull(
                  {
                    source_keys: ["fresh"],
                    count: batchCount,
                    filter_category: filterCategory,
                  },
                  "fresh"
                )
              }
              className="inline-flex items-center justify-center gap-2 rounded-2xl bg-[#F97316] px-6 py-3.5 text-sm font-black text-white shadow-[0_12px_30px_-6px_rgba(249,115,22,0.65)] transition hover:bg-[#EA580C] disabled:opacity-60"
            >
              {pullingKey === "fresh" ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" /> Pulling {batchCount} New Top 10s...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" /> Pull {batchCount} Brand-New Top 10s
                </>
              )}
            </button>

            <div className="flex gap-2">
              <button
                type="button"
                disabled={Boolean(pullingKey) || targetBulkSources.length === 0}
                onClick={runPullAllAndUpdate}
                className="inline-flex flex-1 items-center justify-center gap-2 rounded-2xl border border-emerald-400/40 bg-emerald-500/20 px-5 py-3 text-xs font-black text-emerald-200 transition hover:bg-emerald-500 hover:text-white disabled:opacity-60"
              >
                {pullingKey === "pull_all_update" ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" /> Syncing{" "}
                    {bulkProgress?.processed || 0}/{bulkProgress?.total || targetBulkSources.length}...
                  </>
                ) : (
                  <>
                    <RefreshCw className="h-4 w-4" /> Pull All &amp; Update (
                    {targetBulkSources.length || statusInfo?.total_catalog_sources || 77}
                    {filterCategory ? ` ${filterCategory.toUpperCase()}` : ""})
                  </>
                )}
              </button>

              {pullingKey === "pull_all_update" && (
                <button
                  type="button"
                  onClick={() => {
                    cancelBulkRef.current = true;
                  }}
                  className="inline-flex items-center gap-1 rounded-2xl bg-red-500/25 px-4 py-3 text-xs font-bold text-red-200 hover:bg-red-600 hover:text-white"
                >
                  <Square className="h-3.5 w-3.5 fill-current" /> Stop
                </button>
              )}
            </div>

            {statusInfo && (
              <p className="text-center text-[11px] text-slate-300">
                <strong className="text-[#F97316]">{statusInfo.unseen_fresh_sources}</strong>{" "}
                unseen topics + live rolling feeds ready
                {statusInfo.last_pull_at ? ` • Last pull: ${formatDate(statusInfo.last_pull_at)}` : ""}
              </p>
            )}
          </div>
        </div>

        {/* Live Bulk Pull All & Update Progress Bar */}
        {bulkProgress && (
          <div className="mt-5 rounded-2xl border border-white/15 bg-white/10 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-bold">
              <span className="text-white">
                {pullingKey === "pull_all_update"
                  ? "Pulling & Updating All Sources Live..."
                  : "Pull All & Update Finished"}
              </span>
              <span className="text-emerald-300">
                {bulkProgress.processed} / {bulkProgress.total} ({Math.round((bulkProgress.processed / Math.max(1, bulkProgress.total)) * 100)}%) •{" "}
                {bulkProgress.created} new, {bulkProgress.updated} updated
                {bulkProgress.failed > 0 ? `, ${bulkProgress.failed} skipped` : ""}
              </span>
            </div>
            <div className="mt-2.5 h-2.5 w-full overflow-hidden rounded-full bg-white/15">
              <div
                className="h-full rounded-full bg-gradient-to-r from-[#F97316] to-emerald-400 transition-all duration-300"
                style={{
                  width: `${Math.min(
                    100,
                    Math.round(
                      (bulkProgress.processed / Math.max(1, bulkProgress.total)) * 100
                    )
                  )}%`,
                }}
              />
            </div>
            <p className="mt-2 truncate text-[11px] text-slate-300">
              {bulkProgress.currentLabel}
            </p>
          </div>
        )}
      </div>

      {/* Pull Result Banner */}
      {pulledArticles.length > 0 && (
        <div className="glass-card rounded-2xl border-emerald-400/50 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="inline-flex items-center gap-2 text-sm font-bold text-emerald-700 dark:text-emerald-300">
              <CheckCircle2 className="h-5 w-5 text-[#16A34A]" />
              Pulled {pulledArticles.length} brand-new Top 10{" "}
              {pulledArticles.length === 1 ? "article" : "articles"}!
            </p>
            <Link
              href="/"
              className="inline-flex items-center gap-1 rounded-full bg-[#16A34A] px-4 py-2 text-xs font-bold text-white hover:bg-emerald-700"
            >
              View Live Front Page <ExternalLink className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="mt-3 grid gap-2 sm:grid-cols-2">
            {pulledArticles.map((art) => (
              <Link
                key={art.id}
                href={`/article/${art.slug}`}
                className="flex items-center justify-between rounded-xl bg-white/80 px-3.5 py-2.5 text-xs font-semibold text-slate-900 shadow-sm hover:text-[#F97316] dark:bg-slate-900/80 dark:text-slate-100"
              >
                <span className="truncate pr-2">{art.title}</span>
                <span className="shrink-0 rounded-full bg-orange-100 px-2.5 py-0.5 text-[10px] font-bold uppercase text-[#F97316]">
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

      {/* Custom RSS Feed / Live Wikipedia / YouTube Channel Puller */}
      <div className="glass-card rounded-[26px] p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-display text-base font-black text-[#0F172A] dark:text-white">
              Custom Live Source Puller
            </h3>
            <p className="text-xs text-slate-500">
              Scrape any reliable RSS/Atom news feed URL, query Wikipedia live, or pull a playable Top 10 from any YouTube Channel ID.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setCustomMode("rss")}
              className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-2 text-xs font-bold ${
                customMode === "rss"
                  ? "bg-[#0F172A] text-white dark:bg-[#F97316]"
                  : "glass-pill text-slate-700 dark:text-slate-200"
              }`}
            >
              <Rss className="h-3.5 w-3.5" /> RSS / Feed URL
            </button>
            <button
              type="button"
              onClick={() => setCustomMode("wikipedia")}
              className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-2 text-xs font-bold ${
                customMode === "wikipedia"
                  ? "bg-[#0F172A] text-white dark:bg-[#F97316]"
                  : "glass-pill text-slate-700 dark:text-slate-200"
              }`}
            >
              <Globe className="h-3.5 w-3.5" /> Wikipedia Live Topic
            </button>
            <button
              type="button"
              onClick={() => {
                setCustomMode("youtube");
                setCustomCategory("youtube");
              }}
              className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-2 text-xs font-bold ${
                customMode === "youtube"
                  ? "bg-red-600 text-white"
                  : "glass-pill text-slate-700 dark:text-slate-200"
              }`}
            >
              <Play className="h-3.5 w-3.5 fill-current" /> YouTube Channel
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
                className="w-full rounded-xl border border-slate-200 bg-white/80 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800/80"
              />
            ) : customMode === "wikipedia" ? (
              <input
                type="text"
                value={wikiQuery}
                onChange={(e) => setWikiQuery(e.target.value)}
                placeholder="e.g., Richest entrepreneurs in Africa, Tallest buildings in the world"
                className="w-full rounded-xl border border-slate-200 bg-white/80 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800/80"
              />
            ) : (
              <input
                type="text"
                value={youtubeChannelInput}
                onChange={(e) => setYoutubeChannelInput(e.target.value)}
                placeholder="Channel ID or URL (e.g., UCaWd5_7JhbQBe4dknZhsHJg or youtube.com/channel/UC...)"
                className="w-full rounded-xl border border-slate-200 bg-white/80 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800/80"
              />
            )}
          </div>
          <select
            value={customCategory}
            onChange={(e) => setCustomCategory(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white/80 px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800/80"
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
              className="w-full rounded-xl border border-slate-200 bg-white/80 px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800/80"
            />
          </div>
          <button
            type="button"
            disabled={
              Boolean(pullingKey) ||
              (customMode === "rss"
                ? !customRssUrl.trim()
                : customMode === "wikipedia"
                  ? !wikiQuery.trim()
                  : !youtubeChannelInput.trim())
            }
            onClick={() => {
              if (customMode === "rss") {
                runPull(
                  {
                    custom_rss_url: customRssUrl.trim(),
                    custom_title: customTitle.trim(),
                    category_slug: customCategory,
                  },
                  "custom_rss"
                );
              } else if (customMode === "wikipedia") {
                runPull(
                  {
                    wikipedia_query: wikiQuery.trim(),
                    custom_title: customTitle.trim(),
                    category_slug: customCategory,
                  },
                  "custom_wiki"
                );
              } else {
                const raw = youtubeChannelInput.trim();
                const match = raw.match(/\/channel\/(UC[\w-]{20,})/);
                const channelId = match ? match[1] : raw;
                runPull(
                  {
                    youtube_channel_id: channelId,
                    custom_title: customTitle.trim(),
                    category_slug: customCategory || "youtube",
                  },
                  "custom_youtube"
                );
              }
            }}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#F97316] px-5 py-2.5 text-xs font-bold text-white hover:bg-[#EA580C] disabled:opacity-50"
          >
            {pullingKey === "custom_rss" ||
            pullingKey === "custom_wiki" ||
            pullingKey === "custom_youtube" ? (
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

      {/* Browseable Catalog of All Live Sources */}
      <div>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-display text-sm font-black uppercase tracking-wider text-slate-600 dark:text-slate-400">
            Live Source Catalog ({visibleSources.length} of {sources.length})
          </h3>
          <div className="no-scrollbar flex gap-1.5 overflow-x-auto">
            <button
              type="button"
              onClick={() => setCatalogFilter("")}
              className={`rounded-full px-3 py-1 text-[11px] font-bold ${
                !catalogFilter ? "bg-[#F97316] text-white" : "glass-pill text-slate-600 dark:text-slate-300"
              }`}
            >
              All
            </button>
            {categories.map((c) => (
              <button
                key={c.slug}
                type="button"
                onClick={() => setCatalogFilter(c.slug)}
                className={`rounded-full px-3 py-1 text-[11px] font-bold ${
                  catalogFilter === c.slug
                    ? "bg-[#F97316] text-white"
                    : "glass-pill text-slate-600 dark:text-slate-300"
                }`}
              >
                {c.name}
              </button>
            ))}
          </div>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          {visibleSources.map((src) => {
            const isBusy = pullingKey === src.key;
            return (
              <div
                key={src.key}
                className="glass-card flex flex-col justify-between rounded-[24px] p-5"
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5">
                      <span className="rounded-full bg-[#F97316]/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#F97316]">
                        {src.category_slug}
                      </span>
                      {src.rolling_live ? (
                        <span className="rounded-full bg-sky-500/15 px-2 py-0.5 text-[10px] font-bold text-sky-600 dark:text-sky-300">
                          Live Rolling
                        </span>
                      ) : !src.already_pulled ? (
                        <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-bold text-emerald-700 dark:text-emerald-300">
                          Fresh
                        </span>
                      ) : (
                        <span className="rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-bold text-slate-500 dark:bg-slate-800">
                          Pulled
                        </span>
                      )}
                    </div>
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
                <div className="mt-4 flex items-center justify-between border-t border-slate-200/60 pt-3 dark:border-white/10">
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
                    className="inline-flex items-center gap-1.5 rounded-full bg-[#0F172A] px-4 py-2 text-xs font-bold text-white transition hover:bg-[#F97316] disabled:opacity-60"
                  >
                    {isBusy ? (
                      <>
                        <Loader2 className="h-3.5 w-3.5 animate-spin" /> Pulling...
                      </>
                    ) : (
                      <>
                        <CloudDownload className="h-3.5 w-3.5" />{" "}
                        {src.rolling_live ? "Pull New Edition" : "Pull Top 10"}
                      </>
                    )}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
