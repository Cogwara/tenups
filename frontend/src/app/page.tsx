import React from "react";
import Link from "next/link";
import {
  ArrowRight,
  Award,
  Clock,
  Eye,
  Flame,
  Globe,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { apiFetch, formatDate, formatNumber } from "@/lib/api";
import type { ArticleSummary, Category, PaginatedResponse } from "@/types/tenups";
import { ArticleCard } from "@/components/editorial/ArticleCard";
import { NewsletterBox } from "@/components/editorial/NewsletterBox";
import { AdSlot } from "@/components/editorial/AdSlot";

export const dynamic = "force-dynamic";

async function loadHomeData() {
  try {
    const [featuredRes, trendingRes, latestRes, popularRes, categoriesRes] =
      await Promise.all([
        apiFetch<PaginatedResponse<ArticleSummary>>("/articles/featured/"),
        apiFetch<PaginatedResponse<ArticleSummary>>("/articles/trending/"),
        apiFetch<PaginatedResponse<ArticleSummary>>("/articles/latest/"),
        apiFetch<PaginatedResponse<ArticleSummary>>("/articles/popular/"),
        apiFetch<Category[]>("/categories/"),
      ]);
    return {
      featured: featuredRes.results || [],
      trending: trendingRes.results || [],
      latest: latestRes.results || [],
      popular: popularRes.results || [],
      categories: categoriesRes || [],
    };
  } catch {
    return {
      featured: [],
      trending: [],
      latest: [],
      popular: [],
      categories: [],
    };
  }
}

function SectionHeading({
  eyebrow,
  title,
  href,
}: {
  eyebrow?: string;
  title: string;
  href?: string;
}) {
  return (
    <div className="mb-6 flex items-end justify-between gap-4 border-b border-slate-200 pb-3 dark:border-slate-800">
      <div>
        {eyebrow && (
          <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#F97316]">
            {eyebrow}
          </p>
        )}
        <h2 className="mt-0.5 font-display text-2xl font-black tracking-tight text-[#0F172A] dark:text-white">
          {title}
        </h2>
      </div>
      {href && (
        <Link
          href={href}
          className="inline-flex shrink-0 items-center gap-1 text-xs font-bold uppercase tracking-wider text-[#F97316] hover:underline"
        >
          View All <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      )}
    </div>
  );
}

export default async function HomePage() {
  const { featured, trending, latest, popular, categories } = await loadHomeData();
  const hero = featured[0] || latest[0];
  const allPool = [...latest, ...popular, ...trending];
  const uniqueBySlug = Array.from(
    new Map(allPool.map((a) => [a.slug, a])).values()
  );

  const byCategory = (slug: string) =>
    uniqueBySlug.filter((a) => a.category?.slug === slug);

  const editorsPicks = uniqueBySlug.filter((a) => a.is_editors_pick).slice(0, 4);
  const techArticles = byCategory("technology");
  const businessArticles = byCategory("business");
  const africaArticles = byCategory("africa");
  const nigeriaArticles = byCategory("nigeria");
  const entertainmentArticles = byCategory("entertainment");
  const sportsArticles = byCategory("sports");
  const youtubeArticles = byCategory("youtube");
  const forbesArticles = byCategory("forbes");

  return (
    <div className="mx-auto max-w-7xl space-y-16 px-4 py-8">
      {/* 1. HERO FEATURED ARTICLE + TRENDING TOP 10 SIDEBAR */}
      <section className="grid gap-8 lg:grid-cols-12">
        {hero ? (
          <Link
            href={`/article/${hero.slug}`}
            className="group relative col-span-12 overflow-hidden rounded-3xl bg-[#0F172A] shadow-xl lg:col-span-8"
          >
            <div className="relative aspect-[16/10] w-full overflow-hidden sm:aspect-[16/9]">
              {hero.featured_image && (
                <img
                  src={hero.featured_image}
                  alt={hero.featured_image_alt || hero.title}
                  className="h-full w-full object-cover opacity-80 transition duration-700 group-hover:scale-105"
                />
              )}
              <div className="absolute inset-0 bg-gradient-to-t from-[#0F172A] via-[#0F172A]/60 to-transparent" />
            </div>
            <div className="absolute inset-x-0 bottom-0 p-6 sm:p-10">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-md bg-[#F97316] px-2.5 py-1 text-xs font-extrabold uppercase tracking-wider text-white">
                  Featured {hero.article_type_display || "Top 10"}
                </span>
                <span className="rounded-md bg-white/15 px-2.5 py-1 text-xs font-bold uppercase text-white backdrop-blur">
                  {hero.category?.name}
                </span>
                {hero.is_demo_content && (
                  <span className="rounded-md bg-black/50 px-2 py-1 text-[10px] font-semibold uppercase text-slate-200">
                    Demonstration Content
                  </span>
                )}
              </div>
              <h1 className="mt-3 font-display text-2xl font-black leading-tight text-white transition group-hover:text-orange-200 sm:text-4xl">
                {hero.title}
              </h1>
              <p className="mt-3 line-clamp-2 max-w-2xl text-sm text-slate-200 sm:text-base">
                {hero.subtitle}
              </p>
              <div className="mt-5 flex flex-wrap items-center gap-4 text-xs text-slate-300">
                <span className="font-semibold text-white">
                  By {hero.author?.full_name || "TENUPS Editorial"}
                </span>
                <span>•</span>
                <span>{formatDate(hero.published_at)}</span>
                <span>•</span>
                <span className="inline-flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5" /> {hero.reading_time} min read
                </span>
                <span className="inline-flex items-center gap-1">
                  <Eye className="h-3.5 w-3.5" /> {formatNumber(hero.views)} views
                </span>
              </div>
            </div>
          </Link>
        ) : (
          <div className="col-span-12 flex flex-col justify-between rounded-3xl bg-gradient-to-br from-[#0F172A] via-slate-900 to-[#0F172A] p-8 text-white shadow-xl sm:p-12 lg:col-span-8">
            <div>
              <span className="inline-block rounded-full bg-[#F97316]/20 px-3 py-1 text-xs font-bold uppercase tracking-widest text-[#F97316]">
                The World, Ranked.
              </span>
              <h1 className="mt-4 font-display text-3xl font-black leading-tight sm:text-5xl">
                Ready for Your First Published Top 10 Ranking
              </h1>
              <p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-300 sm:text-base">
                TENUPS is live with a clean slate. Sign in to the Editorial Admin
                Dashboard to write, research, or draft your first Top 10 story
                across World, Africa, Nigeria, Technology, Business, and more.
              </p>
            </div>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                href="/admin"
                className="rounded-xl bg-[#F97316] px-5 py-3 text-xs font-bold text-white shadow hover:bg-[#EA580C]"
              >
                Open Editorial Admin Studio →
              </Link>
              <Link
                href="/suggest-a-topic"
                className="rounded-xl bg-white/10 px-5 py-3 text-xs font-bold text-white hover:bg-white/20"
              >
                Suggest a Topic
              </Link>
            </div>
          </div>
        )}

        {/* Trending Top 10 Column */}
        <div className="glass-card col-span-12 flex flex-col rounded-[30px] p-6 lg:col-span-4">
          <div className="mb-4 flex items-center justify-between border-b border-slate-100 pb-3 dark:border-slate-800">
            <div className="flex items-center gap-2">
              <Flame className="h-5 w-5 text-[#F97316]" />
              <h2 className="font-display text-lg font-black text-[#0F172A] dark:text-white">
                Trending Top 10
              </h2>
            </div>
            <Link
              href="/trending"
              className="text-xs font-bold text-[#F97316] hover:underline"
            >
              All →
            </Link>
          </div>
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {trending.length > 0 ? (
              trending.slice(0, 5).map((art, i) => (
                <div key={art.id} className="py-1.5 first:pt-0 last:pb-0">
                  <ArticleCard article={art} variant="compact" rankBadge={i + 1} />
                </div>
              ))
            ) : (
              <p className="py-6 text-center text-xs text-slate-500">
                No trending stories published yet.
              </p>
            )}
          </div>
        </div>
      </section>

      {/* 2. LATEST STORIES */}
      {latest.length > 0 && (
        <section>
          <SectionHeading
            eyebrow="Fresh Editions"
            title="Latest Stories"
            href="/search"
          />
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {latest.slice(0, 6).map((article) => (
              <ArticleCard key={article.id} article={article} />
            ))}
          </div>
        </section>
      )}

      {/* 2B. YOUTUBE TOP 10 SPOTLIGHT */}
      {youtubeArticles.length > 0 && (
        <section>
          <SectionHeading
            eyebrow="Watch Inline"
            title="YouTube Top 10s"
            href="/category/youtube"
          />
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {youtubeArticles.slice(0, 6).map((article) => (
              <ArticleCard key={article.id} article={article} />
            ))}
          </div>
        </section>
      )}

      {/* 2C. FORBES WEALTH & BUSINESS RANKINGS */}
      {forbesArticles.length > 0 && (
        <section>
          <SectionHeading
            eyebrow="Live Wealth & Business"
            title="Forbes Top 10 Rankings"
            href="/category/forbes"
          />
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {forbesArticles.slice(0, 6).map((article) => (
              <ArticleCard key={article.id} article={article} />
            ))}
          </div>
        </section>
      )}

      {/* 3. EXPLORE CATEGORIES */}
      <section>
        <SectionHeading
          eyebrow="12 Core Verticals"
          title="Explore Categories"
        />
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
          {categories.map((cat) => (
            <Link
              key={cat.slug}
              href={`/category/${cat.slug}`}
              className="glass-dark group relative overflow-hidden rounded-[26px] p-5 text-white transition duration-300 hover:-translate-y-1 active:scale-[0.98]"
            >
              {cat.cover_image_url && (
                <img
                  src={cat.cover_image_url}
                  alt={cat.name}
                  loading="lazy"
                  className="absolute inset-0 h-full w-full object-cover opacity-30 transition duration-500 group-hover:scale-110 group-hover:opacity-40"
                />
              )}
              <div className="relative">
                <span
                  className="inline-block h-2 w-8 rounded-full"
                  style={{ backgroundColor: cat.color || "#F97316" }}
                />
                <h3 className="mt-3 font-display text-lg font-extrabold">
                  {cat.name}
                </h3>
                <p className="mt-1 line-clamp-2 text-xs text-slate-300">
                  {cat.description}
                </p>
                <span className="mt-3 inline-block text-[11px] font-bold text-[#F97316]">
                  {cat.articles_count} {cat.articles_count === 1 ? "ranking" : "rankings"} →
                </span>
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* 4. AFRICA SPOTLIGHT & NIGERIA SPOTLIGHT */}
      {(africaArticles.length > 0 || nigeriaArticles.length > 0) && (
      <section className="rounded-3xl bg-gradient-to-br from-[#0F172A] via-slate-900 to-[#0F172A] p-6 text-white sm:p-10">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#F97316]/20 px-3 py-1 text-xs font-bold uppercase tracking-wider text-[#F97316]">
              <Globe className="h-3.5 w-3.5" /> Regional Focus
            </span>
            <h2 className="mt-2 font-display text-3xl font-black">
              Africa &amp; Nigeria Spotlights
            </h2>
            <p className="mt-1 text-sm text-slate-300">
              In-depth Top 10 coverage of African economies, Nigerian innovators,
              culture, and continental breakthroughs.
            </p>
          </div>
          <div className="flex gap-3">
            <Link
              href="/category/africa"
              className="rounded-xl bg-white/10 px-4 py-2 text-xs font-bold hover:bg-white/20"
            >
              Africa Desk →
            </Link>
            <Link
              href="/category/nigeria"
              className="rounded-xl bg-[#F97316] px-4 py-2 text-xs font-bold hover:bg-[#EA580C]"
            >
              Nigeria Desk →
            </Link>
          </div>
        </div>
        <div className="grid gap-6 md:grid-cols-2">
          <div>
            <h3 className="mb-3 text-xs font-bold uppercase tracking-widest text-orange-400">
              Africa Spotlight
            </h3>
            <div className="space-y-4">
              {africaArticles.map((art) => (
                <ArticleCard key={art.id} article={art} variant="horizontal" />
              ))}
            </div>
          </div>
          <div>
            <h3 className="mb-3 text-xs font-bold uppercase tracking-widest text-emerald-400">
              Nigeria Spotlight
            </h3>
            <div className="space-y-4">
              {nigeriaArticles.map((art) => (
                <ArticleCard key={art.id} article={art} variant="horizontal" />
              ))}
            </div>
          </div>
        </div>
      </section>
      )}

      <AdSlot placement="homepage_feed" />

      {/* 5. TECHNOLOGY HIGHLIGHTS & BUSINESS AND MONEY */}
      {(techArticles.length > 0 || businessArticles.length > 0) && (
      <section className="grid gap-10 lg:grid-cols-2">
        <div>
          <SectionHeading
            eyebrow="Future & Innovation"
            title="Technology Highlights"
            href="/category/technology"
          />
          <div className="space-y-4">
            {techArticles.map((art) => (
              <ArticleCard key={art.id} article={art} variant="horizontal" />
            ))}
          </div>
        </div>
        <div>
          <SectionHeading
            eyebrow="Markets & Wealth"
            title="Business and Money"
            href="/category/business"
          />
          <div className="space-y-4">
            {businessArticles.map((art) => (
              <ArticleCard key={art.id} article={art} variant="horizontal" />
            ))}
          </div>
        </div>
      </section>
      )}

      {/* 6. ENTERTAINMENT & SPORTS */}
      {(entertainmentArticles.length > 0 || sportsArticles.length > 0) && (
      <section className="grid gap-10 lg:grid-cols-2">
        <div>
          <SectionHeading
            eyebrow="Culture & Pop"
            title="Entertainment"
            href="/category/entertainment"
          />
          <div className="space-y-4">
            {entertainmentArticles.map((art) => (
              <ArticleCard key={art.id} article={art} variant="horizontal" />
            ))}
          </div>
        </div>
        <div>
          <SectionHeading
            eyebrow="Records & Rivalries"
            title="Sports"
            href="/category/sports"
          />
          <div className="space-y-4">
            {sportsArticles.map((art) => (
              <ArticleCard key={art.id} article={art} variant="horizontal" />
            ))}
          </div>
        </div>
      </section>
      )}

      {/* 7. EDITOR'S PICKS & MOST READ THIS WEEK */}
      {latest.length > 0 && (
      <section className="grid gap-10 lg:grid-cols-12">
        <div className="lg:col-span-8">
          <SectionHeading
            eyebrow="Curated by TENUPS"
            title="Editor's Picks"
          />
          <div className="grid gap-6 sm:grid-cols-2">
            {(editorsPicks.length ? editorsPicks : latest.slice(0, 4)).map((art) => (
              <ArticleCard key={art.id} article={art} />
            ))}
          </div>
        </div>
        <div className="lg:col-span-4">
          <div className="glass-card rounded-[30px] p-6">
            <div className="mb-4 flex items-center gap-2 border-b border-slate-100 pb-3 dark:border-slate-800">
              <TrendingUp className="h-5 w-5 text-[#F97316]" />
              <h2 className="font-display text-lg font-black text-[#0F172A] dark:text-white">
                Most Read This Week
              </h2>
            </div>
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {popular.slice(0, 6).map((art, i) => (
                <div key={art.id} className="py-2 first:pt-0 last:pb-0">
                  <ArticleCard article={art} variant="compact" rankBadge={i + 1} />
                </div>
              ))}
            </div>
            <div className="mt-6 rounded-2xl bg-slate-50 p-4 dark:bg-slate-800/70">
              <div className="flex items-center gap-2 text-xs font-bold text-[#0F172A] dark:text-white">
                <Sparkles className="h-4 w-4 text-[#F97316]" /> Have a Top 10 Idea?
              </div>
              <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
                Pitch a global, African, or Nigerian ranking for our research desk.
              </p>
              <Link
                href="/suggest-a-topic"
                className="mt-3 inline-flex items-center gap-1 text-xs font-bold text-[#F97316] hover:underline"
              >
                Suggest a Topic <Award className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        </div>
      </section>
      )}

      {/* 8. NEWSLETTER SUBSCRIPTION */}
      <NewsletterBox source="homepage" />
    </div>
  );
}
