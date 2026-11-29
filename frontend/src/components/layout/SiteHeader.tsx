"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Atom,
  Award,
  Briefcase,
  ChevronDown,
  ChevronRight,
  Compass,
  Cpu,
  Film,
  Flame,
  Globe,
  Grid2x2,
  Landmark,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Moon,
  Play,
  Search,
  Sparkles,
  Sun,
  Trophy,
  User,
  X,
} from "lucide-react";
import { TenupsLogo } from "@/components/brand/TenupsLogo";
import { useAuthStore } from "@/store/useAuthStore";

interface NavCategoryItem {
  name: string;
  slug: string;
  tagline: string;
  color: string;
  icon: React.ComponentType<{ className?: string }>;
  featured?: boolean;
}

interface NavCategoryGroup {
  label: string;
  items: NavCategoryItem[];
}

const CATEGORY_GROUPS: NavCategoryGroup[] = [
  {
    label: "Global & Regional",
    items: [
      { name: "World", slug: "world", tagline: "Global rankings & nations", color: "#0EA5E9", icon: Globe, featured: true },
      { name: "Africa", slug: "africa", tagline: "African leaders & economies", color: "#F97316", icon: Compass, featured: true },
      { name: "Nigeria", slug: "nigeria", tagline: "Nigerian hubs & achievers", color: "#16A34A", icon: MapPin, featured: true },
    ],
  },
  {
    label: "Wealth, Tech & Media",
    items: [
      { name: "Forbes", slug: "forbes", tagline: "Billionaires & wealth lists", color: "#D97706", icon: Award, featured: true },
      { name: "YouTube", slug: "youtube", tagline: "Playable video Top 10s", color: "#EF4444", icon: Play, featured: true },
      { name: "Technology", slug: "technology", tagline: "AI, software & innovation", color: "#6366F1", icon: Cpu, featured: true },
      { name: "Business", slug: "business", tagline: "Markets, startups & firms", color: "#334155", icon: Briefcase, featured: true },
    ],
  },
  {
    label: "Culture & Discovery",
    items: [
      { name: "Entertainment", slug: "entertainment", tagline: "Movies, music & culture", color: "#EC4899", icon: Film },
      { name: "Sports", slug: "sports", tagline: "Football, athletes & records", color: "#EF4444", icon: Trophy },
      { name: "Science", slug: "science", tagline: "Space & research breakthroughs", color: "#14B8A6", icon: Atom },
      { name: "History", slug: "history", tagline: "Civilizations & milestones", color: "#B45309", icon: Landmark },
      { name: "Lifestyle", slug: "lifestyle", tagline: "Travel, food & wellness", color: "#8B5CF6", icon: Sparkles },
    ],
  },
];

const FEATURED_BAR_ITEMS = CATEGORY_GROUPS.flatMap((g) =>
  g.items.filter((i) => i.featured)
);

export function SiteHeader() {
  const router = useRouter();
  const pathname = usePathname();
  const { user, clearSession, isEditorial } = useAuthStore();
  const [query, setQuery] = useState("");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [megaOpen, setMegaOpen] = useState(false);
  const [dark, setDark] = useState(false);
  const [mounted, setMounted] = useState(false);
  const megaRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setMounted(true);
    setDark(document.documentElement.classList.contains("dark"));
  }, []);

  // Close menus on route change
  useEffect(() => {
    setMegaOpen(false);
    setMobileOpen(false);
  }, [pathname]);

  // Close desktop mega-menu on outside click or Escape
  useEffect(() => {
    if (!megaOpen && !mobileOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setMegaOpen(false);
        setMobileOpen(false);
      }
    };
    const onMouseDown = (e: MouseEvent) => {
      if (megaRef.current && !megaRef.current.contains(e.target as Node)) {
        setMegaOpen(false);
      }
    };
    document.addEventListener("keydown", onKeyDown);
    document.addEventListener("mousedown", onMouseDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.removeEventListener("mousedown", onMouseDown);
    };
  }, [megaOpen, mobileOpen]);

  const toggleTheme = () => {
    const next = !dark;
    setDark(next);
    document.documentElement.classList.toggle("dark", next);
    localStorage.setItem("tenups-theme", next ? "dark" : "light");
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    router.push(`/search?q=${encodeURIComponent(query.trim())}`);
    setMobileOpen(false);
    setMegaOpen(false);
  };

  const activeInMore = CATEGORY_GROUPS[2].items.some(
    (item) => pathname === `/category/${item.slug}`
  );

  return (
    <>
      <header className="glass-bar sticky top-0 z-50">
        {/* Subtle Top Announcement Pill Bar (Desktop) */}
        <div className="hidden bg-[#0F172A]/95 text-white backdrop-blur-md dark:bg-slate-950/95 sm:block">
          <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-1.5 text-xs">
            <div className="flex items-center gap-2 overflow-hidden">
              <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-[#F97316] px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white">
                <Flame className="h-3 w-3" /> Live
              </span>
              <Link
                href="/trending"
                className="truncate text-slate-200 transition hover:text-[#F97316]"
              >
                The World, Ranked — Live Top 10 discoveries across Africa, Nigeria, Forbes &amp; YouTube →
              </Link>
            </div>
            <div className="hidden items-center gap-4 text-slate-300 md:flex">
              <Link href="/suggest-a-topic" className="hover:text-white">
                Suggest a Topic
              </Link>
              <Link href="/newsletter" className="hover:text-[#F97316]">
                Newsletter
              </Link>
            </div>
          </div>
        </div>

        {/* Main Frosted Glass Row */}
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-2.5 sm:py-3">
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="glass-pill inline-flex items-center gap-1.5 rounded-full px-3 py-2 text-xs font-bold text-slate-800 transition active:scale-95 dark:text-slate-100 lg:hidden"
              aria-label="Open category menu"
              aria-expanded={mobileOpen}
            >
              <Menu className="h-4 w-4" />
              <span className="hidden xs:inline sm:inline">Menu</span>
            </button>
            <Link href="/" aria-label="TENUPS Home">
              <TenupsLogo size="sm" showTagline />
            </Link>
          </div>

          {/* Frosted Search Capsule */}
          <form onSubmit={handleSearch} className="hidden max-w-md flex-1 md:flex">
            <div className="relative w-full">
              <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search Top 10 lists, Forbes, YouTube, Nigeria..."
                className="glass-pill w-full rounded-full py-2 pl-10 pr-4 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#F97316] focus:outline-none dark:text-slate-100"
              />
            </div>
          </form>

          {/* Actions */}
          <div className="flex items-center gap-1.5 sm:gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle color theme"
              className="glass-pill rounded-full p-2 text-slate-700 transition hover:scale-105 active:scale-95 dark:text-slate-200"
            >
              {mounted && dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            {mounted && user ? (
              <div className="flex items-center gap-1.5">
                {isEditorial() && (
                  <Link
                    href="/admin"
                    className="inline-flex items-center gap-1.5 rounded-full bg-[#0F172A] px-3.5 py-1.5 text-xs font-bold text-white shadow-md transition hover:bg-[#F97316] dark:bg-[#F97316]"
                  >
                    <LayoutDashboard className="h-3.5 w-3.5" />
                    <span className="hidden sm:inline">Admin</span>
                  </Link>
                )}
                <Link
                  href="/profile"
                  className="glass-pill inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-bold text-slate-800 dark:text-slate-100"
                >
                  <User className="h-3.5 w-3.5" />
                  <span className="hidden sm:inline">{user.first_name || user.username}</span>
                </Link>
                <button
                  type="button"
                  onClick={() => {
                    clearSession();
                    router.refresh();
                  }}
                  aria-label="Sign out"
                  className="glass-pill rounded-full p-2 text-slate-500 hover:text-red-600"
                >
                  <LogOut className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-1.5">
                <Link
                  href="/login"
                  className="glass-pill rounded-full px-3.5 py-1.5 text-xs font-bold text-slate-800 transition hover:border-[#F97316] dark:text-slate-100"
                >
                  Sign In
                </Link>
                <Link
                  href="/register"
                  className="hidden rounded-full bg-[#F97316] px-4 py-1.5 text-xs font-bold text-white shadow-[0_8px_20px_-6px_rgba(249,115,22,0.7)] transition hover:bg-[#EA580C] sm:inline-block"
                >
                  Join Free
                </Link>
              </div>
            )}
          </div>
        </div>

        {/* Desktop Curated Category Navigation + Liquid Glass Mega-Menu */}
        <nav
          ref={megaRef}
          aria-label="Primary categories"
          className="relative hidden border-t border-white/40 dark:border-white/5 lg:block"
        >
          <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-2">
            {/* Curated Primary Verticals */}
            <div className="flex items-center gap-1">
              <Link
                href="/trending"
                className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-bold transition ${
                  pathname === "/trending"
                    ? "bg-[#F97316] text-white shadow-sm"
                    : "text-[#F97316] hover:bg-orange-500/10"
                }`}
              >
                <Flame className="h-3.5 w-3.5" /> Trending
              </Link>

              <span className="mx-1 h-4 w-px bg-slate-300/60 dark:bg-white/10" />

              {FEATURED_BAR_ITEMS.map((cat) => {
                const Icon = cat.icon;
                const active = pathname === `/category/${cat.slug}`;
                return (
                  <Link
                    key={cat.slug}
                    href={`/category/${cat.slug}`}
                    className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                      active
                        ? "bg-[#0F172A] text-white shadow-sm dark:bg-[#F97316]"
                        : "text-slate-700 hover:bg-white/75 hover:text-[#0F172A] dark:text-slate-200 dark:hover:bg-white/10 dark:hover:text-white"
                    }`}
                  >
                    <span
                      className="flex h-4 w-4 items-center justify-center rounded-full"
                      style={{
                        backgroundColor: active ? "rgba(255,255,255,0.18)" : `${cat.color}1C`,
                        color: active ? "#FFFFFF" : cat.color,
                      }}
                    >
                      <Icon className="h-2.5 w-2.5" />
                    </span>
                    {cat.name}
                  </Link>
                );
              })}
            </div>

            {/* Right: All Categories Mega-Menu Trigger + Authors */}
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setMegaOpen((o) => !o)}
                aria-expanded={megaOpen}
                className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-bold transition ${
                  megaOpen || activeInMore
                    ? "bg-[#0F172A] text-white shadow-sm dark:bg-[#F97316]"
                    : "glass-pill text-slate-700 hover:border-[#F97316]/60 dark:text-slate-200"
                }`}
              >
                <Grid2x2 className="h-3.5 w-3.5" />
                All Categories
                <ChevronDown
                  className={`h-3.5 w-3.5 transition-transform duration-200 ${
                    megaOpen ? "rotate-180" : ""
                  }`}
                />
              </button>
              <Link
                href="/authors"
                className="rounded-full px-3 py-1.5 text-xs font-semibold text-slate-500 transition hover:text-[#F97316] dark:text-slate-400"
              >
                Authors
              </Link>
            </div>
          </div>

          {/* 3-Column Elevated Mega-Menu Dropdown */}
          {megaOpen && (
            <>
              <div
                className="fixed inset-0 top-[116px] z-40 bg-slate-950/25 backdrop-blur-[2px]"
                onClick={() => setMegaOpen(false)}
              />
              <div className="absolute inset-x-0 top-full z-50 px-4 pt-2">
                <div className="mx-auto max-w-6xl overflow-hidden rounded-[28px] border border-slate-200/90 bg-white p-6 shadow-[0_32px_80px_-12px_rgba(15,23,42,0.35)] dark:border-slate-800 dark:bg-[#0B1221]">
                  <div className="grid gap-6 md:grid-cols-3">
                    {CATEGORY_GROUPS.map((group) => (
                      <div key={group.label}>
                        <p className="mb-3 px-2 text-[11px] font-black uppercase tracking-[0.16em] text-slate-400">
                          {group.label}
                        </p>
                        <div className="space-y-1">
                          {group.items.map((cat) => {
                            const Icon = cat.icon;
                            const active = pathname === `/category/${cat.slug}`;
                            return (
                              <Link
                                key={cat.slug}
                                href={`/category/${cat.slug}`}
                                onClick={() => setMegaOpen(false)}
                                className={`group flex items-center gap-3 rounded-2xl p-2.5 transition ${
                                  active
                                    ? "bg-orange-50 ring-1 ring-[#F97316]/40 dark:bg-orange-950/30"
                                    : "hover:bg-slate-100 dark:hover:bg-slate-800/80"
                                }`}
                              >
                                <span
                                  className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl transition group-hover:scale-105"
                                  style={{
                                    backgroundColor: `${cat.color}1A`,
                                    color: cat.color,
                                  }}
                                >
                                  <Icon className="h-4 w-4" />
                                </span>
                                <div className="min-w-0 flex-1">
                                  <p className="text-sm font-bold text-[#0F172A] group-hover:text-[#F97316] dark:text-white">
                                    {cat.name}
                                  </p>
                                  <p className="truncate text-[11px] text-slate-500 dark:text-slate-400">
                                    {cat.tagline}
                                  </p>
                                </div>
                                <ChevronRight className="h-4 w-4 text-slate-300 transition group-hover:translate-x-0.5 group-hover:text-[#F97316] dark:text-slate-600" />
                              </Link>
                            );
                          })}
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Mega-Menu Footer Bar */}
                  <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4 text-xs dark:border-slate-800">
                    <div className="flex items-center gap-4 font-semibold text-slate-600 dark:text-slate-300">
                      <Link
                        href="/trending"
                        onClick={() => setMegaOpen(false)}
                        className="inline-flex items-center gap-1 text-[#F97316] hover:underline"
                      >
                        <Flame className="h-3.5 w-3.5" /> Trending Top 10
                      </Link>
                      <Link
                        href="/authors"
                        onClick={() => setMegaOpen(false)}
                        className="hover:text-[#F97316]"
                      >
                        Editorial Team
                      </Link>
                      <Link
                        href="/suggest-a-topic"
                        onClick={() => setMegaOpen(false)}
                        className="hover:text-[#F97316]"
                      >
                        Suggest a Topic
                      </Link>
                    </div>
                    <span className="text-[11px] font-medium text-slate-400">
                      12 Live Top 10 Verticals • Updated Every 30 Minutes
                    </span>
                  </div>
                </div>
              </div>
            </>
          )}
        </nav>
      </header>

      {/* Mobile Web Slide-Over Liquid Glass Hamburger Drawer */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-[70] flex lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Categories Navigation Drawer"
        >
          {/* Blurred Dark Scrim */}
          <div
            className="fixed inset-0 bg-slate-950/55 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />

          {/* Slide-Over Glass Sheet */}
          <div className="relative z-10 flex h-full w-[86%] max-w-sm flex-col overflow-hidden border-r border-slate-200 bg-white shadow-2xl dark:border-slate-800 dark:bg-[#0B1221]">
            {/* Drawer Header */}
            <div className="flex items-center justify-between border-b border-slate-200/70 px-5 py-4 dark:border-white/10">
              <Link href="/" onClick={() => setMobileOpen(false)}>
                <TenupsLogo size="sm" showTagline />
              </Link>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close navigation menu"
                className="glass-pill rounded-full p-2 text-slate-700 dark:text-slate-200"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {/* Scrollable Body */}
            <div className="flex-1 overflow-y-auto px-4 py-4">
              {/* Search */}
              <form onSubmit={handleSearch} className="mb-4">
                <div className="relative">
                  <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                  <input
                    type="search"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Search Top 10 lists..."
                    className="glass-pill w-full rounded-full py-2.5 pl-10 pr-4 text-sm text-slate-900 dark:text-slate-100"
                  />
                </div>
              </form>

              {/* Trending Highlight */}
              <Link
                href="/trending"
                onClick={() => setMobileOpen(false)}
                className="mb-5 flex items-center justify-between rounded-2xl bg-gradient-to-r from-[#F97316] to-[#EA580C] px-4 py-3 text-white shadow-md"
              >
                <div className="flex items-center gap-2.5">
                  <Flame className="h-4 w-4" />
                  <span className="text-sm font-black">Trending Top 10</span>
                </div>
                <ChevronRight className="h-4 w-4" />
              </Link>

              {/* Grouped Categories */}
              <div className="space-y-5">
                {CATEGORY_GROUPS.map((group) => (
                  <div key={group.label}>
                    <p className="mb-2 px-2 text-[10px] font-black uppercase tracking-[0.16em] text-slate-400">
                      {group.label}
                    </p>
                    <div className="space-y-1">
                      {group.items.map((cat) => {
                        const Icon = cat.icon;
                        const active = pathname === `/category/${cat.slug}`;
                        return (
                          <Link
                            key={cat.slug}
                            href={`/category/${cat.slug}`}
                            onClick={() => setMobileOpen(false)}
                            className={`flex items-center gap-3 rounded-2xl px-3 py-2.5 transition ${
                              active
                                ? "bg-[#F97316]/15 text-[#F97316]"
                                : "text-slate-800 hover:bg-slate-100/80 dark:text-slate-100 dark:hover:bg-white/5"
                            }`}
                          >
                            <span
                              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl"
                              style={{
                                backgroundColor: `${cat.color}1E`,
                                color: cat.color,
                              }}
                            >
                              <Icon className="h-4 w-4" />
                            </span>
                            <div className="min-w-0 flex-1">
                              <p className="text-sm font-bold leading-tight">{cat.name}</p>
                              <p className="truncate text-[11px] text-slate-500 dark:text-slate-400">
                                {cat.tagline}
                              </p>
                            </div>
                            <ChevronRight className="h-4 w-4 text-slate-400" />
                          </Link>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Drawer Footer */}
            <div className="border-t border-slate-200/70 px-5 py-3.5 dark:border-white/10">
              <div className="flex flex-wrap gap-x-4 gap-y-2 text-xs font-semibold text-slate-600 dark:text-slate-300">
                <Link href="/authors" onClick={() => setMobileOpen(false)}>Authors</Link>
                <Link href="/suggest-a-topic" onClick={() => setMobileOpen(false)}>Suggest Topic</Link>
                <Link href="/newsletter" onClick={() => setMobileOpen(false)}>Newsletter</Link>
                <Link href="/about" onClick={() => setMobileOpen(false)}>About</Link>
                <Link href="/admin" onClick={() => setMobileOpen(false)} className="font-bold text-[#F97316]">
                  Admin Studio
                </Link>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
