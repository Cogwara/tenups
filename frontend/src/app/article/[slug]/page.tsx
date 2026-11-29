import React, { cache } from "react";
import Link from "next/link";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import {
  BookOpen,
  Calendar,
  CheckCircle2,
  Clock,
  ExternalLink,
  Eye,
  Info,
  ListOrdered,
} from "lucide-react";
import { apiFetch, formatDate, formatNumber } from "@/lib/api";
import type {
  ArticleDetail,
  ArticleSummary,
  CommentItem,
  PaginatedResponse,
} from "@/types/tenups";
import { ArticleCard } from "@/components/editorial/ArticleCard";
import { ArticleInteractiveClient } from "@/components/editorial/ArticleInteractiveClient";
import { NewsletterBox } from "@/components/editorial/NewsletterBox";
import { AdSlot } from "@/components/editorial/AdSlot";
import { YouTubeEmbedPlayer } from "@/components/editorial/YouTubeEmbedPlayer";
import { extractYouTubeVideoId } from "@/lib/youtube";

export const dynamic = "force-dynamic";

const getArticle = cache(async (slug: string): Promise<ArticleDetail | null> => {
  try {
    return await apiFetch<ArticleDetail>(`/articles/${slug}/`);
  } catch {
    return null;
  }
});

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const article = await getArticle(slug);
  if (!article) return { title: "Article Not Found" };

  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3010";
  return {
    title: article.seo_title || article.title,
    description: article.meta_description || article.subtitle,
    keywords: article.keywords,
    alternates: {
      canonical: article.canonical_url || `${siteUrl}/article/${article.slug}`,
    },
    openGraph: {
      type: "article",
      title: article.seo_title || article.title,
      description: article.meta_description || article.subtitle,
      publishedTime: article.published_at || undefined,
      modifiedTime: article.updated_at,
      images: article.featured_image ? [article.featured_image] : undefined,
    },
    twitter: {
      card: "summary_large_image",
      title: article.seo_title || article.title,
      description: article.meta_description || article.subtitle,
      images: article.featured_image ? [article.featured_image] : undefined,
    },
  };
}

export default async function ArticlePage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const article = await getArticle(slug);
  if (!article) notFound();

  const [related, popularRes, comments] = await Promise.all([
    apiFetch<ArticleSummary[]>(`/articles/related/${slug}/`).catch(() => []),
    apiFetch<PaginatedResponse<ArticleSummary>>("/articles/popular/").catch(
      () => ({ results: [] })
    ),
    apiFetch<CommentItem[]>(`/articles/${article.id}/comments/`).catch(() => []),
  ]);

  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3010";

  // Structured Data: Article + BreadcrumbList JSON-LD
  const articleJsonLd = {
    "@context": "https://schema.org",
    "@type": "Article",
    headline: article.title,
    description: article.meta_description || article.subtitle,
    image: article.featured_image,
    datePublished: article.published_at,
    dateModified: article.updated_at,
    author: {
      "@type": "Person",
      name: article.author?.full_name || "TENUPS Editorial",
    },
    publisher: {
      "@type": "Organization",
      name: "TENUPS",
    },
    mainEntityOfPage: `${siteUrl}/article/${article.slug}`,
  };

  const breadcrumbJsonLd = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: "Home", item: siteUrl },
      {
        "@type": "ListItem",
        position: 2,
        name: article.category.name,
        item: `${siteUrl}/category/${article.category.slug}`,
      },
      {
        "@type": "ListItem",
        position: 3,
        name: article.title,
        item: `${siteUrl}/article/${article.slug}`,
      },
    ],
  };

  return (
    <article className="mx-auto max-w-7xl px-4 py-8">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(articleJsonLd) }}
      />
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbJsonLd) }}
      />

      {/* Breadcrumbs */}
      <nav aria-label="Breadcrumb" className="mb-6 flex flex-wrap items-center gap-2 text-xs text-slate-500">
        <Link href="/" className="hover:text-[#F97316]">Home</Link>
        <span>/</span>
        <Link href={`/category/${article.category.slug}`} className="font-semibold text-[#F97316] hover:underline">
          {article.category.name}
        </Link>
        <span>/</span>
        <span className="truncate text-slate-700 dark:text-slate-300">{article.title}</span>
      </nav>

      {/* Editorial Header */}
      <header className="max-w-4xl">
        <div className="flex flex-wrap items-center gap-2">
          <Link
            href={`/category/${article.category.slug}`}
            className="rounded-md px-3 py-1 text-xs font-extrabold uppercase tracking-wider text-white"
            style={{ backgroundColor: article.category.color || "#F97316" }}
          >
            {article.category.name}
          </Link>
          <span className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-bold uppercase text-slate-700 dark:bg-slate-800 dark:text-slate-200">
            {article.article_type_display}
          </span>
          {article.is_sponsored && (
            <span className="rounded-md bg-amber-100 px-2.5 py-1 text-xs font-bold uppercase text-amber-800">
              Sponsored by {article.sponsor_name}
            </span>
          )}
          {article.is_demo_content && (
            <span className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-600 dark:border-slate-700 dark:text-slate-400">
              Demonstration Editorial Content
            </span>
          )}
        </div>

        <h1 className="mt-4 font-display text-3xl font-black leading-tight tracking-tight text-[#0F172A] dark:text-white sm:text-5xl">
          {article.title}
        </h1>
        {article.subtitle && (
          <p className="mt-4 text-lg leading-relaxed text-slate-600 dark:text-slate-300">
            {article.subtitle}
          </p>
        )}

        {/* Author & Meta */}
        <div className="mt-6 flex flex-wrap items-center gap-4 border-y border-slate-200 py-4 text-xs text-slate-600 dark:border-slate-800 dark:text-slate-400">
          {article.author && (
            <div className="flex items-center gap-2.5">
              {article.author.avatar_url && (
                <img
                  src={article.author.avatar_url}
                  alt={article.author.full_name}
                  className="h-9 w-9 rounded-full object-cover"
                />
              )}
              <div>
                <p className="font-bold text-slate-900 dark:text-white">
                  {article.author.full_name}
                </p>
                <p className="text-[11px] text-slate-500">
                  {article.author.job_title || "TENUPS Contributor"}
                </p>
              </div>
            </div>
          )}
          <span className="inline-flex items-center gap-1">
            <Calendar className="h-3.5 w-3.5" /> Published {formatDate(article.published_at)}
          </span>
          <span>Updated {formatDate(article.updated_at)}</span>
          <span className="inline-flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" /> {article.reading_time} min read
          </span>
          <span className="inline-flex items-center gap-1">
            <Eye className="h-3.5 w-3.5" /> {formatNumber(article.views)} views
          </span>
        </div>
      </header>

      {/* Main Content Grid + Sidebar */}
      <div className="mt-8 grid gap-10 lg:grid-cols-12">
        <div className="space-y-10 lg:col-span-8">
          {/* Featured Image */}
          {article.featured_image && (
            <figure className="overflow-hidden rounded-3xl bg-slate-100 shadow-md dark:bg-slate-800">
              <img
                src={article.featured_image}
                alt={article.featured_image_alt || article.title}
                className="aspect-[16/9] w-full object-cover"
              />
              {article.featured_image_credit && (
                <figcaption className="px-4 py-2 text-right text-[11px] text-slate-500 dark:text-slate-400">
                  {article.featured_image_credit}
                </figcaption>
              )}
            </figure>
          )}

          {/* Introduction */}
          <div className="editorial-prose text-base leading-8 text-slate-700 dark:text-slate-200">
            <p className="text-lg font-medium leading-relaxed">{article.introduction}</p>
          </div>

          {/* Methodology Box */}
          {article.ranking_criteria && (
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5 dark:border-slate-800 dark:bg-slate-900/70">
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#0F172A] dark:text-white">
                <Info className="h-4 w-4 text-[#F97316]" /> Editorial Ranking Methodology
              </div>
              <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                {article.ranking_criteria}
              </p>
            </div>
          )}

          {/* Countdown 10 -> 1 Ranking Items */}
          <div className="space-y-10">
            {article.ranking_items.map((item, idx) => {
              const ytVideoId = extractYouTubeVideoId(item.source, item.supporting_stats);
              const visibleStats = Object.entries(item.supporting_stats || {}).filter(
                ([k]) => k !== "youtube_video_id"
              );
              return (
              <React.Fragment key={item.id}>
                <section
                  id={`rank-${item.number}`}
                  className="glass-card scroll-mt-28 overflow-hidden rounded-[30px]"
                >
                  <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/50 bg-white/40 px-5 py-4 backdrop-blur-md dark:border-white/10 dark:bg-white/5 sm:px-6">
                    <Link
                      href={`/article/${article.slug}/rank/${item.number}`}
                      className="group flex min-w-0 flex-1 items-center gap-4"
                    >
                      <span className="ranking-badge-shadow flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#F97316] font-display text-xl font-black text-white transition group-hover:scale-105">
                        #{item.number}
                      </span>
                      <div className="min-w-0">
                        <h2 className="font-display text-xl font-black text-[#0F172A] transition group-hover:text-[#F97316] dark:text-white sm:text-2xl">
                          {item.title}
                        </h2>
                        {item.subtitle && (
                          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                            {item.subtitle}
                          </p>
                        )}
                      </div>
                    </Link>
                    <Link
                      href={`/article/${article.slug}/rank/${item.number}`}
                      className="glass-pill shrink-0 rounded-full px-3.5 py-1.5 text-xs font-bold text-[#F97316] transition hover:bg-[#F97316] hover:text-white"
                    >
                      Full Details →
                    </Link>
                  </div>

                  {ytVideoId ? (
                    <YouTubeEmbedPlayer
                      videoId={ytVideoId}
                      title={item.title}
                      thumbnail={item.image}
                    />
                  ) : item.image ? (
                    <div
                      className={`relative aspect-[16/9] w-full overflow-hidden ${
                        item.image.includes("avatars.githubusercontent.com") ||
                        item.image.includes("flagcdn.com")
                          ? "flex items-center justify-center bg-slate-100 p-8 dark:bg-slate-950"
                          : "bg-slate-100 dark:bg-slate-800"
                      }`}
                    >
                      <img
                        src={item.image}
                        alt={item.image_alt || item.title}
                        loading="lazy"
                        className={
                          item.image.includes("avatars.githubusercontent.com") ||
                          item.image.includes("flagcdn.com")
                            ? "max-h-full max-w-full rounded-xl object-contain shadow-md"
                            : "h-full w-full object-cover"
                        }
                      />
                    </div>
                  ) : null}

                  <div className="space-y-5 p-6">
                    <p className="text-base leading-7 text-slate-700 dark:text-slate-300">
                      {item.description}
                    </p>

                    {/* Supporting Stats */}
                    {visibleStats.length > 0 && (
                        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                          {visibleStats.map(([k, v]) => (
                            <div
                              key={k}
                              className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800/70"
                            >
                              <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">
                                {k}
                              </p>
                              <p className="mt-0.5 text-sm font-bold text-[#0F172A] dark:text-white">
                                {String(v)}
                              </p>
                            </div>
                          ))}
                        </div>
                      )}

                    {/* Key Facts */}
                    {item.key_facts && item.key_facts.length > 0 && (
                      <div className="rounded-2xl bg-orange-50/60 p-4 dark:bg-orange-950/20">
                        <p className="mb-2 text-xs font-bold uppercase tracking-wider text-[#F97316]">
                          Key Facts
                        </p>
                        <ul className="space-y-1.5">
                          {item.key_facts.map((fact, fi) => (
                            <li
                              key={fi}
                              className="flex items-start gap-2 text-sm text-slate-700 dark:text-slate-300"
                            >
                              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#16A34A]" />
                              <span>{fact}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* Source Citation */}
                    {(item.source_name || item.source) && (
                      <div className="flex items-center justify-between border-t border-slate-100 pt-3 text-xs text-slate-500 dark:border-slate-800">
                        <span>
                          Source:{" "}
                          <strong className="text-slate-700 dark:text-slate-300">
                            {item.source_name || "Reference"}
                          </strong>
                        </span>
                        {item.source && (
                          <a
                            href={item.source}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 font-semibold text-[#F97316] hover:underline"
                          >
                            Verify Source <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                      </div>
                    )}
                  </div>
                </section>
                {idx === 4 && <AdSlot placement="in_article_mid" />}
              </React.Fragment>
              );
            })}
          </div>

          {/* Conclusion */}
          {article.conclusion && (
            <section className="rounded-3xl bg-[#0F172A] p-7 text-white">
              <h2 className="font-display text-xl font-black text-[#F97316]">
                Editorial Conclusion
              </h2>
              <p className="mt-3 text-base leading-relaxed text-slate-200">
                {article.conclusion}
              </p>
            </section>
          )}

          {/* Sources & References */}
          {article.sources.length > 0 && (
            <section className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="flex items-center gap-2 font-display text-lg font-black text-[#0F172A] dark:text-white">
                <BookOpen className="h-5 w-5 text-[#F97316]" /> Sources &amp; References
              </h3>
              <ul className="mt-4 space-y-2.5 text-sm">
                {article.sources.map((src) => (
                  <li key={src.id} className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-slate-700 dark:text-slate-300">
                      {src.title} {src.publisher && `(${src.publisher})`}
                    </span>
                    <a
                      href={src.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-xs font-bold text-[#F97316] hover:underline"
                    >
                      Source Link <ExternalLink className="h-3 w-3" />
                    </a>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {/* Tags */}
          {article.tags.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {article.tags.map((t) => (
                <Link
                  key={t.slug}
                  href={`/search?q=${encodeURIComponent(t.name)}`}
                  className="rounded-full border border-slate-200 bg-white px-3.5 py-1 text-xs font-semibold text-slate-700 hover:border-[#F97316] hover:text-[#F97316] dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
                >
                  #{t.name}
                </Link>
              ))}
            </div>
          )}

          {/* Interactive Client: Like/Save/Share, Reader Poll, Affiliates, Comments & Corrections */}
          <ArticleInteractiveClient article={article} initialComments={comments} />
        </div>

        {/* Sticky Editorial Sidebar */}
        <aside className="space-y-8 lg:col-span-4">
          {/* Table of Contents */}
          {article.ranking_items.length > 0 && (
            <div className="sticky top-28 space-y-6">
              <div className="glass-card rounded-[28px] p-5">
                <h3 className="mb-3 flex items-center gap-2 font-display text-sm font-black uppercase tracking-wider text-[#0F172A] dark:text-white">
                  <ListOrdered className="h-4 w-4 text-[#F97316]" /> Ranking Countdown
                </h3>
                <ol className="space-y-1.5 text-sm">
                  {article.ranking_items.map((item) => (
                    <li key={item.id}>
                      <a
                        href={`#rank-${item.number}`}
                        className="flex items-center gap-2 rounded-lg px-2 py-1 text-slate-600 transition hover:bg-orange-50 hover:text-[#F97316] dark:text-slate-300 dark:hover:bg-slate-800"
                      >
                        <span className="w-6 shrink-0 font-display text-xs font-black text-[#F97316]">
                          #{item.number}
                        </span>
                        <span className="truncate text-xs font-medium">{item.title}</span>
                      </a>
                    </li>
                  ))}
                </ol>
              </div>

              {/* Popular Articles */}
              <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
                <h3 className="mb-3 font-display text-sm font-black uppercase tracking-wider text-[#0F172A] dark:text-white">
                  Popular Rankings
                </h3>
                <div className="divide-y divide-slate-100 dark:divide-slate-800">
                  {(popularRes.results || []).slice(0, 4).map((p, idx) => (
                    <div key={p.id} className="py-1.5 first:pt-0 last:pb-0">
                      <ArticleCard article={p} variant="compact" rankBadge={idx + 1} />
                    </div>
                  ))}
                </div>
              </div>

              <AdSlot placement="sidebar" />
            </div>
          )}
        </aside>
      </div>

      {/* Related Articles */}
      {related.length > 0 && (
        <section className="mt-16">
          <h2 className="mb-6 font-display text-2xl font-black text-[#0F172A] dark:text-white">
            Related Rankings You May Like
          </h2>
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {related.slice(0, 3).map((rel) => (
              <ArticleCard key={rel.id} article={rel} />
            ))}
          </div>
        </section>
      )}

      <div className="mt-16">
        <NewsletterBox source="article_page" />
      </div>
    </article>
  );
}
