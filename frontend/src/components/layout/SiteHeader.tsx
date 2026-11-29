"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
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
  { name: "YouTube", slug: "youtube" },
  { name: "Forbes", slug: "forbes" },
];

export function SiteHeader() {
  const router = useRouter();
  const pathname = usePathname();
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
    <header className="glass-bar sticky top-0 z-50">
      {/* Subtle Top Announcement Pill Bar (Desktop) */}
      <div className="hidden bg-[#0F172A]/90 text-white backdrop-blur-md dark:bg-slate-950/90 sm:block">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-1.5 text-xs">
          <div className="flex items-center gap-2 overflow-hidden">
            <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-[#F97316] px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white">
              <Flame className="h-3 w-3" /> Live
            </span>
            <Link
              href="/trending"
              className="truncate text-slate-200 transition hover:text-[#F97316]"
            >
              The World, Ranked — Live Top 10 discoveries across Africa, Nigeria &amp; global innovation →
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

      {/* Main Frosted Glass Navigation Row */}
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-2.5 sm:py-3">
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => setMobileOpen(!mobileOpen)}
            className="glass-pill rounded-full p-2 text-slate-700 transition active:scale-95 dark:text-slate-200 lg:hidden"
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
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
              placeholder="Search Top 10 lists, Nigeria, Africa, AI..."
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

      {/* Swipeable iOS Glass Category Pill Strip (Works beautifully on BOTH Mobile Web & Desktop!) */}
      <nav
        aria-label="Primary categories"
        className="border-t border-white/40 dark:border-white/5"
      >
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4">
          <div className="no-scrollbar flex items-center gap-1.5 overflow-x-auto py-2">
            <Link
              href="/trending"
              className={`inline-flex shrink-0 items-center gap-1 rounded-full px-3 py-1 text-xs font-bold transition ${
                pathname === "/trending"
                  ? "bg-[#F97316] text-white shadow"
                  : "glass-pill text-[#F97316]"
              }`}
            >
              <Flame className="h-3 w-3" /> Trending
            </Link>
            {NAV_CATEGORIES.map((cat) => {
              const active = pathname === `/category/${cat.slug}`;
              return (
                <Link
                  key={cat.slug}
                  href={`/category/${cat.slug}`}
                  className={`shrink-0 rounded-full px-3 py-1 text-xs font-semibold transition ${
                    active
                      ? "bg-[#0F172A] text-white shadow dark:bg-[#F97316]"
                      : "glass-pill text-slate-700 hover:border-[#F97316]/60 hover:text-[#0F172A] dark:text-slate-200 dark:hover:text-white"
                  }`}
                >
                  {cat.name}
                </Link>
              );
            })}
          </div>
          <Link
            href="/authors"
            className="hidden shrink-0 pl-3 text-xs font-semibold text-slate-500 hover:text-[#F97316] dark:text-slate-400 lg:inline-block"
          >
            Authors
          </Link>
        </div>
      </nav>

      {/* Mobile Glass Sheet Menu */}
      {mobileOpen && (
        <div className="border-t border-white/50 bg-white/85 px-4 py-4 backdrop-blur-2xl dark:border-white/10 dark:bg-[#0F172A]/90 lg:hidden">
          <form onSubmit={handleSearch} className="mb-4">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search TENUPS..."
                className="glass-pill w-full rounded-full py-2.5 pl-10 pr-4 text-sm"
              />
            </div>
          </form>
          <div className="grid grid-cols-2 gap-2">
            {NAV_CATEGORIES.map((cat) => (
              <Link
                key={cat.slug}
                href={`/category/${cat.slug}`}
                onClick={() => setMobileOpen(false)}
                className="glass-pill rounded-2xl px-3.5 py-2.5 text-sm font-bold text-slate-800 dark:text-slate-100"
              >
                {cat.name}
              </Link>
            ))}
          </div>
          <div className="mt-4 flex flex-wrap gap-3 border-t border-slate-200/60 pt-3 text-xs font-semibold text-slate-600 dark:border-slate-800 dark:text-slate-300">
            <Link href="/authors" onClick={() => setMobileOpen(false)}>Authors</Link>
            <Link href="/suggest-a-topic" onClick={() => setMobileOpen(false)}>Suggest Topic</Link>
            <Link href="/newsletter" onClick={() => setMobileOpen(false)}>Newsletter</Link>
            <Link href="/about" onClick={() => setMobileOpen(false)}>About</Link>
            <Link href="/admin" onClick={() => setMobileOpen(false)} className="text-[#F97316]">Admin Studio</Link>
          </div>
        </div>
      )}
    </header>
  );
}
