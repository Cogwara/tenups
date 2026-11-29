import React, { cache } from "react";
import Link from "next/link";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import {
  ArrowLeft,
  ArrowRight,
  Award,
  BookOpen,
  CheckCircle2,
  ChevronLeft,
  ExternalLink,
  Info,
  ListOrdered,
  Sparkles,
  Trophy,
} from "lucide-react";
import { apiFetch, formatDate } from "@/lib/api";
import type { RankingItemDetailResponse } from "@/types/tenups";
import { YouTubeEmbedPlayer } from "@/components/editorial/YouTubeEmbedPlayer";
import { RankItemActionsClient } from "@/components/editorial/RankItemActionsClient";
import { extractYouTubeVideoId } from "@/lib/youtube";

export const dynamic = "force-dynamic";

const getItemDetail = cache(
  async (slug: string, number: string): Promise<RankingItemDetailResponse | null> => {
    const parsed = Number(number);
    if (!Number.isInteger(parsed) || parsed < 1) return null;
    try {
      return await apiFetch<RankingItemDetailResponse>(
        `/articles/${slug}/items/${parsed}/`
      );
    } catch {
      return null;
    }
  }
);

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string; number: string }>;
}): Promise<Metadata> {
  const { slug, number } = await params;
  const data = await getItemDetail(slug, number);
  if (!data) return { title: "Ranking Entry Not Found | TENUPS" };

  return {
    title: `#${data.item.number} ${data.item.title} — ${data.article.title} | TENUPS`,
    description:
      data.extended_info.extended_summary?.slice(0, 160) ||
      data.item.description?.slice(0, 160) ||
      data.item.subtitle,
    openGraph: {
      title: `#${data.item.number} ${data.item.title} | TENUPS`,
      description: data.item.description?.slice(0, 160),
      images: data.item.image ? [data.item.image] : undefined,
    },
  };
}

export default async function RankingItemDetailPage({
  params,
}: {
  params: Promise<{ slug: string; number: string }>;
}) {
  const { slug, number } = await params;
  const data = await getItemDetail(slug, number);
  if (!data) notFound();

  const { item, extended_info, article, comparison, navigation, sources } = data;
  const ytVideoId = extractYouTubeVideoId(item.source, item.supporting_stats);
  const heroImage = item.image || extended_info.fallback_image || "";
  const isLogoOrFlag =
    heroImage.includes("avatars.githubusercontent.com") ||
    heroImage.includes("flagcdn.com");

  const visibleStats = Object.entries(item.supporting_stats || {}).filter(
    ([k]) => k !== "youtube_video_id"
  );
  const combinedFacts = [
    ...(item.key_facts || []),
    ...(extended_info.extra_facts || []),
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 py-8">
      {/* Breadcrumb + Back to Full Top 10 */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <nav
          aria-label="Breadcrumb"
          className="flex flex-wrap items-center gap-2 text-xs font-semibold text-slate-500"
        >
          <Link href="/" className="hover:text-[#F97316]">
            Home
          </Link>
          <span>/</span>
          {article.category && (
            <>
              <Link
                href={`/category/${article.category.slug}`}
                className="hover:text-[#F97316]"
              >
                {article.category.name}
              </Link>
              <span>/</span>
            </>
          )}
          <Link
            href={`/article/${article.slug}`}
            className="max-w-xs truncate hover:text-[#F97316]"
          >
            {article.title}
          </Link>
          <span>/</span>
          <span className="font-bold text-[#F97316]">Rank #{item.number}</span>
        </nav>

        <Link
          href={`/article/${article.slug}#rank-${item.number}`}
          className="glass-pill inline-flex items-center gap-1.5 rounded-full px-4 py-2 text-xs font-bold text-slate-800 transition hover:border-[#F97316] dark:text-slate-100"
        >
          <ChevronLeft className="h-3.5 w-3.5" /> Back to Full Top {article.total_items}
        </Link>
      </div>

      <div className="grid gap-8 lg:grid-cols-12">
        {/* MAIN DEEP-DIVE COLUMN */}
        <article className="space-y-8 lg:col-span-8">
          {/* Hero Liquid Glass Card */}
          <div className="glass-card overflow-hidden rounded-[32px]">
            <div className="border-b border-white/50 bg-white/40 p-6 backdrop-blur-md dark:border-white/10 dark:bg-white/5 sm:p-8">
              <div className="flex flex-wrap items-center gap-2">
                <span className="ranking-badge-shadow inline-flex items-center gap-1.5 rounded-full bg-[#F97316] px-3.5 py-1 text-xs font-black uppercase tracking-wider text-white">
                  Rank #{item.number} of {comparison.total_items}
                </span>
                {comparison.is_top_pick ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-3 py-1 text-xs font-bold text-amber-600 dark:text-amber-300">
                    <Trophy className="h-3.5 w-3.5" /> #1 Top Ranked
                  </span>
                ) : comparison.is_podium ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-3 py-1 text-xs font-bold text-emerald-700 dark:text-emerald-300">
                    <Award className="h-3.5 w-3.5" /> Top 3 Podium
                  </span>
                ) : null}
                {article.category && (
                  <Link
                    href={`/category/${article.category.slug}`}
                    className="rounded-full bg-slate-900/10 px-3 py-1 text-xs font-bold text-slate-700 hover:text-[#F97316] dark:bg-white/10 dark:text-slate-200"
                  >
                    {article.category.name}
                  </Link>
                )}
              </div>

              <h1 className="mt-4 font-display text-3xl font-black leading-tight text-[#0F172A] dark:text-white sm:text-4xl">
                {item.title}
              </h1>

              {(item.subtitle || extended_info.headline) && (
                <p className="mt-2 text-base font-medium text-slate-600 dark:text-slate-300">
                  {item.subtitle || extended_info.headline}
                </p>
              )}

              <div className="mt-5">
                <RankItemActionsClient
                  articleId={article.id}
                  itemId={item.id}
                  itemTitle={item.title}
                  rankNumber={item.number}
                  allowVoting={article.allow_reader_voting}
                  initialVotes={comparison.reader_votes_count}
                  initialVotedItemId={comparison.user_voted_item_id}
                />
              </div>
            </div>

            {/* Playable YouTube Video OR Crisp Visual */}
            {ytVideoId ? (
              <YouTubeEmbedPlayer
                videoId={ytVideoId}
                title={item.title}
                thumbnail={heroImage}
              />
            ) : heroImage ? (
              <div
                className={`relative aspect-[16/9] w-full overflow-hidden ${
                  isLogoOrFlag
                    ? "flex items-center justify-center bg-slate-100 p-10 dark:bg-slate-950"
                    : "bg-slate-100 dark:bg-slate-900"
                }`}
              >
                <img
                  src={heroImage}
                  alt={item.image_alt || item.title}
                  className={
                    isLogoOrFlag
                      ? "max-h-full max-w-full rounded-2xl object-contain shadow-lg"
                      : "h-full w-full object-cover"
                  }
                />
              </div>
            ) : null}

            {/* Core Overview & Supporting Metrics */}
            <div className="space-y-6 p-6 sm:p-8">
              <div>
                <h2 className="font-display text-lg font-black text-[#0F172A] dark:text-white">
                  Why {item.title} Ranks #{item.number}
                </h2>
                <p className="mt-2 text-base leading-8 text-slate-700 dark:text-slate-300">
                  {item.description}
                </p>
              </div>

              {visibleStats.length > 0 && (
                <div>
                  <h3 className="mb-3 text-xs font-black uppercase tracking-wider text-slate-400">
                    Key Metrics &amp; Snapshot
                  </h3>
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                    {visibleStats.map(([k, v]) => (
                      <div
                        key={k}
                        className="rounded-2xl border border-slate-200/70 bg-slate-50/90 p-4 dark:border-slate-800 dark:bg-slate-900/70"
                      >
                        <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">
                          {k}
                        </p>
                        <p className="mt-1 text-sm font-black text-[#0F172A] dark:text-white">
                          {String(v)}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Extended Live Background / Profile Information */}
          {extended_info.extended_summary && (
            <section className="glass-card rounded-[28px] p-6 sm:p-8">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Sparkles className="h-5 w-5 text-[#F97316]" />
                  <h2 className="font-display text-xl font-black text-[#0F172A] dark:text-white">
                    In-Depth Background &amp; Profile
                  </h2>
                </div>
                {extended_info.provider && (
                  <span className="rounded-full bg-[#F97316]/12 px-3 py-1 text-[11px] font-bold text-[#F97316]">
                    {extended_info.provider}
                  </span>
                )}
              </div>

              {extended_info.headline && (
                <p className="mt-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                  {extended_info.headline}
                </p>
              )}

              <p className="mt-4 text-base leading-8 text-slate-700 dark:text-slate-300">
                {extended_info.extended_summary}
              </p>

              {extended_info.topics && extended_info.topics.length > 0 && (
                <div className="mt-5 flex flex-wrap gap-2">
                  {extended_info.topics.map((topic) => (
                    <span
                      key={topic}
                      className="glass-pill rounded-full px-3 py-1 text-xs font-semibold text-slate-700 dark:text-slate-200"
                    >
                      #{topic}
                    </span>
                  ))}
                </div>
              )}

              {(extended_info.reference_url || extended_info.secondary_url) && (
                <div className="mt-5 flex flex-wrap gap-3 border-t border-slate-200/70 pt-4 dark:border-white/10">
                  {extended_info.reference_url && (
                    <a
                      href={extended_info.reference_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-full bg-[#0F172A] px-4 py-2 text-xs font-bold text-white transition hover:bg-[#F97316]"
                    >
                      {extended_info.reference_label || "Read Full Reference"}{" "}
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  )}
                  {extended_info.secondary_url &&
                    extended_info.secondary_url !== extended_info.reference_url && (
                      <a
                        href={extended_info.secondary_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="glass-pill inline-flex items-center gap-1.5 rounded-full px-4 py-2 text-xs font-bold text-slate-800 hover:border-[#F97316] dark:text-slate-100"
                      >
                        {extended_info.secondary_label || "Secondary Source"}{" "}
                        <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    )}
                </div>
              )}
            </section>
          )}

          {/* Key Facts & Verified Highlights */}
          {combinedFacts.length > 0 && (
            <section className="glass-card rounded-[28px] p-6 sm:p-8">
              <h2 className="font-display text-lg font-black text-[#0F172A] dark:text-white">
                Verified Facts &amp; Highlights
              </h2>
              <ul className="mt-4 space-y-3">
                {combinedFacts.map((fact, idx) => (
                  <li
                    key={idx}
                    className="flex items-start gap-3 rounded-2xl bg-orange-50/60 p-3.5 text-sm text-slate-800 dark:bg-orange-950/20 dark:text-slate-200"
                  >
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#16A34A]" />
                    <span>{fact}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {/* Comparison & Ranking Methodology */}
          <section className="glass-dark rounded-[28px] p-6 text-white sm:p-8">
            <div className="flex items-center gap-2 text-xs font-black uppercase tracking-wider text-[#F97316]">
              <Info className="h-4 w-4" /> Ranking Context &amp; Methodology
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-200">
              {article.ranking_criteria ||
                `Featured at #${item.number} out of ${comparison.total_items} in "${article.title}".`}
            </p>

            <div className="mt-5 grid gap-3 sm:grid-cols-3">
              <div className="rounded-2xl bg-white/10 p-4">
                <p className="text-[10px] font-bold uppercase tracking-wider text-slate-300">
                  Editorial Rank
                </p>
                <p className="mt-1 font-display text-2xl font-black text-[#F97316]">
                  #{comparison.rank}
                  <span className="text-sm font-semibold text-slate-300">
                    {" "}
                    / {comparison.total_items}
                  </span>
                </p>
              </div>
              <div className="rounded-2xl bg-white/10 p-4">
                <p className="text-[10px] font-bold uppercase tracking-wider text-slate-300">
                  Reader Poll Share
                </p>
                <p className="mt-1 font-display text-2xl font-black text-white">
                  {comparison.vote_share_percent}%
                </p>
                <p className="text-[11px] text-slate-400">
                  {comparison.reader_votes_count} of {comparison.total_article_votes} votes
                </p>
              </div>
              {comparison.leader && (
                <Link
                  href={`/article/${article.slug}/rank/${comparison.leader.number}`}
                  className="rounded-2xl bg-white/10 p-4 transition hover:bg-white/15"
                >
                  <p className="text-[10px] font-bold uppercase tracking-wider text-slate-300">
                    List Leader (#1)
                  </p>
                  <p className="mt-1 line-clamp-2 text-sm font-bold text-white">
                    {comparison.leader.title}
                  </p>
                </Link>
              )}
            </div>
          </section>

          {/* Primary & Related Sources */}
          {(item.source || sources.length > 0) && (
            <section className="glass-card rounded-[28px] p-6">
              <div className="flex items-center gap-2 text-xs font-black uppercase tracking-wider text-slate-500">
                <BookOpen className="h-4 w-4 text-[#F97316]" /> Sources &amp; Citations
              </div>
              <ul className="mt-3 divide-y divide-slate-200/70 dark:divide-slate-800">
                {item.source && (
                  <li className="flex items-center justify-between gap-3 py-3 text-sm">
                    <span className="font-bold text-[#0F172A] dark:text-white">
                      {item.source_name || "Primary Entry Source"}
                    </span>
                    <a
                      href={item.source}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex shrink-0 items-center gap-1 text-xs font-bold text-[#F97316] hover:underline"
                    >
                      Verify Source <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  </li>
                )}
                {sources.map((src) => (
                  <li
                    key={src.id}
                    className="flex items-center justify-between gap-3 py-3 text-xs"
                  >
                    <span className="text-slate-600 dark:text-slate-300">
                      <strong className="text-slate-800 dark:text-slate-100">
                        {src.publisher}:
                      </strong>{" "}
                      {src.title}
                    </span>
                    {src.url && (
                      <a
                        href={src.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex shrink-0 items-center gap-1 font-bold text-[#F97316] hover:underline"
                      >
                        Open <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}

          {/* Previous / Next Rank Stepper */}
          <div className="grid gap-4 sm:grid-cols-2">
            {navigation.lower_rank ? (
              <Link
                href={`/article/${article.slug}/rank/${navigation.lower_rank.number}`}
                className="glass-card group flex items-center gap-3 rounded-[24px] p-5 transition hover:border-[#F97316]"
              >
                <ArrowLeft className="h-5 w-5 shrink-0 text-slate-400 transition group-hover:-translate-x-1 group-hover:text-[#F97316]" />
                <div className="min-w-0">
                  <p className="text-[10px] font-black uppercase tracking-wider text-slate-400">
                    Previous in Countdown (#{navigation.lower_rank.number})
                  </p>
                  <p className="truncate text-sm font-bold text-[#0F172A] dark:text-white">
                    {navigation.lower_rank.title}
                  </p>
                </div>
              </Link>
            ) : (
              <Link
                href={`/article/${article.slug}`}
                className="glass-card group flex items-center gap-3 rounded-[24px] p-5 transition hover:border-[#F97316]"
              >
                <ArrowLeft className="h-5 w-5 shrink-0 text-slate-400 group-hover:text-[#F97316]" />
                <div>
                  <p className="text-[10px] font-black uppercase tracking-wider text-slate-400">
                    Overview
                  </p>
                  <p className="text-sm font-bold text-[#0F172A] dark:text-white">
                    View Full Top {article.total_items} List
                  </p>
                </div>
              </Link>
            )}

            {navigation.higher_rank ? (
              <Link
                href={`/article/${article.slug}/rank/${navigation.higher_rank.number}`}
                className="glass-card group flex items-center justify-between gap-3 rounded-[24px] p-5 text-right transition hover:border-[#F97316]"
              >
                <div className="min-w-0 flex-1">
                  <p className="text-[10px] font-black uppercase tracking-wider text-[#F97316]">
                    Next Up in Countdown (#{navigation.higher_rank.number})
                  </p>
                  <p className="truncate text-sm font-bold text-[#0F172A] dark:text-white">
                    {navigation.higher_rank.title}
                  </p>
                </div>
                <ArrowRight className="h-5 w-5 shrink-0 text-[#F97316] transition group-hover:translate-x-1" />
              </Link>
            ) : (
              <Link
                href={`/article/${article.slug}`}
                className="glass-card group flex items-center justify-between gap-3 rounded-[24px] p-5 text-right transition hover:border-[#F97316]"
              >
                <div className="flex-1">
                  <p className="text-[10px] font-black uppercase tracking-wider text-[#F97316]">
                    You Reached #1!
                  </p>
                  <p className="text-sm font-bold text-[#0F172A] dark:text-white">
                    Back to Full Top {article.total_items}
                  </p>
                </div>
                <Trophy className="h-5 w-5 shrink-0 text-[#F97316]" />
              </Link>
            )}
          </div>
        </article>

        {/* STICKY RIGHT SIDEBAR — FULL TOP 10 JUMP NAVIGATOR */}
        <aside className="space-y-6 lg:col-span-4">
          <div className="glass-card sticky top-28 rounded-[28px] p-6">
            <div className="mb-4 flex items-center justify-between border-b border-slate-200/70 pb-3 dark:border-slate-800">
              <div className="flex items-center gap-2">
                <ListOrdered className="h-4 w-4 text-[#F97316]" />
                <h2 className="font-display text-sm font-black uppercase tracking-wider text-[#0F172A] dark:text-white">
                  All {navigation.all_ranks.length} Entries
                </h2>
              </div>
              <Link
                href={`/article/${article.slug}`}
                className="text-xs font-bold text-[#F97316] hover:underline"
              >
                Full List
              </Link>
            </div>

            <div className="space-y-1.5">
              {navigation.all_ranks.map((entry) => {
                const isCurrent = entry.number === item.number;
                return (
                  <Link
                    key={entry.id}
                    href={`/article/${article.slug}/rank/${entry.number}`}
                    className={`flex items-center gap-3 rounded-2xl p-2.5 transition ${
                      isCurrent
                        ? "bg-[#F97316] text-white shadow-md"
                        : "hover:bg-slate-100/80 dark:hover:bg-white/5"
                    }`}
                  >
                    <span
                      className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-xl text-xs font-black ${
                        isCurrent
                          ? "bg-white/20 text-white"
                          : "bg-slate-900/10 text-[#0F172A] dark:bg-white/10 dark:text-white"
                      }`}
                    >
                      #{entry.number}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p
                        className={`truncate text-xs font-bold ${
                          isCurrent
                            ? "text-white"
                            : "text-[#0F172A] dark:text-slate-100"
                        }`}
                      >
                        {entry.title}
                      </p>
                      {entry.subtitle && (
                        <p
                          className={`truncate text-[10px] ${
                            isCurrent
                              ? "text-orange-100"
                              : "text-slate-500 dark:text-slate-400"
                          }`}
                        >
                          {entry.subtitle}
                        </p>
                      )}
                    </div>
                  </Link>
                );
              })}
            </div>

            {article.published_at && (
              <p className="mt-4 border-t border-slate-200/70 pt-3 text-[11px] text-slate-400 dark:border-slate-800">
                Published {formatDate(article.published_at)} •{" "}
                {article.author?.full_name || "TENUPS Editorial"}
              </p>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}
