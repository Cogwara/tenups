"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Flame,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Search,
  Sun,
  User,
  X,
} from "lucide-react";
import { TenupsLogo } from "@/components/brand/TenupsLogo";
import { useAuthStore } from "@/store/useAuthStore";

const NAV_CATEGORIES = [
  { name: "World", slug: "world" },
  { name: "Africa", slug: "africa" },
  { name: "Nigeria", slug: "nigeria" },
  { name: "Technology", slug: "technology" },
  { name: "Business", slug: "business" },
  { name: "Entertainment", slug: "entertainment" },
  { name: "Sports", slug: "sports" },
  { name: "Science", slug: "science" },
  { name: "History", slug: "history" },
  { name: "Lifestyle", slug: "lifestyle" },
];

export function SiteHeader() {
  const router = useRouter();
  const { user, clearSession, isEditorial } = useAuthStore();
  const [query, setQuery] = useState("");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [dark, setDark] = useState(false);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    setDark(document.documentElement.classList.contains("dark"));
  }, []);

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
  };

  return (
    <header className="sticky top-0 z-50 border-b border-slate-200/80 bg-white/95 backdrop-blur dark:border-slate-800 dark:bg-[#0F172A]/95">
      {/* Announcement Bar */}
      <div className="bg-[#0F172A] text-white dark:bg-slate-950">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-1.5 text-xs">
          <div className="flex items-center gap-2 overflow-hidden">
            <span className="inline-flex shrink-0 items-center gap-1 rounded bg-[#F97316] px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white">
              <Flame className="h-3 w-3" /> Trending
            </span>
            <Link
              href="/trending"
              className="truncate text-slate-200 transition hover:text-[#F97316]"
            >
              The World, Ranked — Explore Top 10 discoveries across Africa, Nigeria & global innovation →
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

      {/* Main Navigation Row */}
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setMobileOpen(!mobileOpen)}
            className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
          <Link href="/" aria-label="TENUPS Home">
            <TenupsLogo size="md" showTagline />
          </Link>
        </div>

        {/* Search Bar */}
        <form onSubmit={handleSearch} className="hidden flex-1 max-w-md md:flex">
          <div className="relative w-full">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search Top 10 lists, Nigeria, Africa, AI..."
              className="w-full rounded-full border border-slate-200 bg-slate-50 py-2 pl-9 pr-4 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#F97316] focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800/80 dark:text-slate-100"
            />
          </div>
        </form>

        {/* Actions */}
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle color theme"
            className="rounded-lg p-2 text-slate-600 transition hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
          >
            {mounted && dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          {mounted && user ? (
            <div className="flex items-center gap-2">
              {isEditorial() && (
                <Link
                  href="/admin"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F172A] px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-slate-800 dark:bg-[#F97316] dark:hover:bg-[#EA580C]"
                >
                  <LayoutDashboard className="h-3.5 w-3.5" />
                  <span className="hidden sm:inline">Admin Studio</span>
                </Link>
              )}
              <Link
                href="/profile"
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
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
                className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-red-600 dark:hover:bg-slate-800"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                href="/login"
                className="rounded-lg px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                Sign In
              </Link>
              <Link
                href="/register"
                className="rounded-lg bg-[#F97316] px-3.5 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-[#EA580C]"
              >
                Join Free
              </Link>
            </div>
          )}
        </div>
      </div>

      {/* Category Strip */}
      <nav
        aria-label="Primary categories"
        className="hidden border-t border-slate-100 bg-slate-50/70 dark:border-slate-800/80 dark:bg-slate-900/50 lg:block"
      >
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4">
          <div className="flex items-center gap-1 overflow-x-auto py-2">
            <Link
              href="/trending"
              className="inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-bold uppercase tracking-wide text-[#F97316] hover:bg-orange-50 dark:hover:bg-orange-950/30"
            >
              <Flame className="h-3.5 w-3.5" /> Trending
            </Link>
            {NAV_CATEGORIES.map((cat) => (
              <Link
                key={cat.slug}
                href={`/category/${cat.slug}`}
                className="rounded-md px-2.5 py-1 text-xs font-semibold text-slate-700 transition hover:bg-white hover:text-[#0F172A] dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
              >
                {cat.name}
              </Link>
            ))}
          </div>
          <Link
            href="/authors"
            className="text-xs font-medium text-slate-500 hover:text-[#F97316] dark:text-slate-400"
          >
            Authors
          </Link>
        </div>
      </nav>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="border-t border-slate-200 bg-white px-4 py-4 dark:border-slate-800 dark:bg-[#0F172A] lg:hidden">
          <form onSubmit={handleSearch} className="mb-4">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search TENUPS..."
                className="w-full rounded-lg border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
          </form>
          <div className="grid grid-cols-2 gap-2">
            {NAV_CATEGORIES.map((cat) => (
              <Link
                key={cat.slug}
                href={`/category/${cat.slug}`}
                onClick={() => setMobileOpen(false)}
                className="rounded-lg bg-slate-50 px-3 py-2 text-sm font-semibold text-slate-800 dark:bg-slate-800 dark:text-slate-200"
              >
                {cat.name}
              </Link>
            ))}
          </div>
          <div className="mt-4 flex flex-wrap gap-3 border-t border-slate-100 pt-3 text-xs font-medium text-slate-600 dark:border-slate-800 dark:text-slate-400">
            <Link href="/trending" onClick={() => setMobileOpen(false)}>Trending</Link>
            <Link href="/authors" onClick={() => setMobileOpen(false)}>Authors</Link>
            <Link href="/suggest-a-topic" onClick={() => setMobileOpen(false)}>Suggest Topic</Link>
            <Link href="/newsletter" onClick={() => setMobileOpen(false)}>Newsletter</Link>
            <Link href="/about" onClick={() => setMobileOpen(false)}>About</Link>
          </div>
        </div>
      )}
    </header>
  );
}
