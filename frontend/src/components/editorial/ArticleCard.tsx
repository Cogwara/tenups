import React from "react";
import Link from "next/link";
import { Clock, Eye, Flame } from "lucide-react";
import type { ArticleSummary } from "@/types/tenups";
import { formatDate, formatNumber } from "@/lib/api";

interface ArticleCardProps {
  article: ArticleSummary;
  variant?: "default" | "compact" | "horizontal";
  rankBadge?: number;
}

export function ArticleCard({
  article,
  variant = "default",
  rankBadge,
}: ArticleCardProps) {
  if (variant === "compact") {
    return (
      <Link
        href={`/article/${article.slug}`}
        className="group flex items-start gap-3 rounded-2xl p-2 transition hover:bg-white/60 dark:hover:bg-white/5"
      >
        {rankBadge !== undefined && (
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#0F172A]/90 font-display text-sm font-black text-[#F97316] shadow-sm backdrop-blur dark:bg-white/10">
            {rankBadge}
          </span>
        )}
        <div className="min-w-0 flex-1">
          <span className="text-[11px] font-bold uppercase tracking-wider text-[#F97316]">
            {article.category?.name}
          </span>
          <h4 className="mt-0.5 line-clamp-2 font-display text-sm font-bold leading-snug text-slate-900 group-hover:text-[#F97316] dark:text-slate-100">
            {article.title}
          </h4>
          <div className="mt-1 flex items-center gap-3 text-[11px] text-slate-500 dark:text-slate-400">
            <span>{article.reading_time} min read</span>
            <span className="inline-flex items-center gap-1">
              <Eye className="h-3 w-3" /> {formatNumber(article.views)}
            </span>
          </div>
        </div>
      </Link>
    );
  }

  if (variant === "horizontal") {
    return (
      <Link
        href={`/article/${article.slug}`}
        className="glass-card group grid grid-cols-12 gap-3.5 overflow-hidden rounded-[26px] p-3 transition duration-300 hover:-translate-y-0.5 hover:border-[#F97316]/50 active:scale-[0.99]"
      >
        <div className="relative col-span-4 aspect-[4/3] overflow-hidden rounded-2xl bg-slate-200/70 dark:bg-slate-800">
          {article.thumbnail && (
            <img
              src={article.thumbnail}
              alt={article.featured_image_alt || article.title}
              loading="lazy"
              className="h-full w-full object-cover transition duration-500 group-hover:scale-105"
            />
          )}
        </div>
        <div className="col-span-8 flex flex-col justify-between py-0.5">
          <div>
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="rounded-full bg-[#F97316]/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#F97316]">
                {article.category?.name}
              </span>
              {article.is_trending && (
                <span className="inline-flex items-center gap-0.5 text-[10px] font-bold uppercase text-red-500">
                  <Flame className="h-3 w-3" /> Trending
                </span>
              )}
            </div>
            <h3 className="mt-1.5 line-clamp-2 font-display text-sm font-extrabold leading-snug text-slate-900 group-hover:text-[#F97316] dark:text-white sm:text-base">
              {article.title}
            </h3>
            <p className="mt-1 line-clamp-2 text-xs text-slate-600 dark:text-slate-400">
              {article.subtitle}
            </p>
          </div>
          <div className="mt-2 flex items-center gap-3 text-[11px] text-slate-500 dark:text-slate-400">
            <span>{formatDate(article.published_at)}</span>
            <span className="inline-flex items-center gap-1">
              <Clock className="h-3 w-3" /> {article.reading_time} min
            </span>
          </div>
        </div>
      </Link>
    );
  }

  return (
    <Link
      href={`/article/${article.slug}`}
      className="glass-card group flex flex-col overflow-hidden rounded-[28px] transition duration-300 hover:-translate-y-1 hover:border-[#F97316]/50 active:scale-[0.99]"
    >
      <div className="relative aspect-[16/10] w-full overflow-hidden bg-slate-200/70 dark:bg-slate-800">
        {article.thumbnail ? (
          <img
            src={article.thumbnail}
            alt={article.featured_image_alt || article.title}
            loading="lazy"
            className="h-full w-full object-cover transition duration-500 group-hover:scale-105"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#0F172A] to-slate-800 text-2xl font-black text-white">
            TENUPS
          </div>
        )}
        <div className="absolute inset-x-0 bottom-0 h-16 bg-gradient-to-t from-black/45 to-transparent" />
        <div className="absolute left-3 top-3 flex items-center gap-1.5">
          <span
            className="rounded-full px-3 py-1 text-[10px] font-bold uppercase tracking-wider text-white shadow-md backdrop-blur-md"
            style={{ backgroundColor: `${article.category?.color || "#F97316"}E6` }}
          >
            {article.category?.name}
          </span>
          {article.is_trending && (
            <span className="inline-flex items-center gap-1 rounded-full bg-[#0F172A]/75 px-2.5 py-1 text-[10px] font-bold uppercase text-[#F97316] backdrop-blur-md">
              <Flame className="h-3 w-3" /> Hot
            </span>
          )}
        </div>
        {article.is_demo_content && (
          <span className="absolute bottom-2.5 right-2.5 rounded-full bg-black/55 px-2.5 py-0.5 text-[10px] font-medium text-slate-200 backdrop-blur-md">
            Demo Edition
          </span>
        )}
      </div>

      <div className="flex flex-1 flex-col justify-between p-5">
        <div>
          <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <span>{article.article_type_display || "Top 10"}</span>
            <span>•</span>
            <span>{formatDate(article.published_at)}</span>
          </div>
          <h3 className="mt-2 line-clamp-2 font-display text-lg font-extrabold leading-snug text-slate-900 transition group-hover:text-[#F97316] dark:text-white">
            {article.title}
          </h3>
          <p className="mt-2 line-clamp-2 text-sm text-slate-600 dark:text-slate-400">
            {article.subtitle || article.introduction}
          </p>
        </div>

        <div className="mt-4 flex items-center justify-between border-t border-slate-200/60 pt-3 text-xs text-slate-500 dark:border-white/10 dark:text-slate-400">
          <span className="font-semibold text-slate-700 dark:text-slate-300">
            {article.author?.full_name || "TENUPS Editorial"}
          </span>
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1">
              <Clock className="h-3.5 w-3.5" /> {article.reading_time} min
            </span>
            <span className="inline-flex items-center gap-1">
              <Eye className="h-3.5 w-3.5" /> {formatNumber(article.views)}
            </span>
          </div>
        </div>
      </div>
    </Link>
  );
}
