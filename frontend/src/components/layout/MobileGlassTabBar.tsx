"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Bookmark,
  Flame,
  Home,
  LayoutDashboard,
  Search,
  User,
} from "lucide-react";
import { useAuthStore } from "@/store/useAuthStore";

export function MobileGlassTabBar() {
  const pathname = usePathname();
  const { user, isEditorial } = useAuthStore();

  const tabs = [
    { href: "/", label: "Home", icon: Home },
    { href: "/trending", label: "Trending", icon: Flame },
    { href: "/search", label: "Search", icon: Search },
    user && isEditorial()
      ? { href: "/admin", label: "Studio", icon: LayoutDashboard }
      : { href: user ? "/profile" : "/login", label: user ? "Saved" : "Sign In", icon: user ? Bookmark : User },
  ];

  return (
    <nav
      aria-label="Mobile navigation dock"
      className="pointer-events-none fixed inset-x-0 bottom-0 z-50 flex justify-center px-4 pb-[max(0.75rem,env(safe-area-inset-bottom))] lg:hidden"
    >
      <div className="glass-dock pointer-events-auto flex w-full max-w-md items-center justify-around rounded-[28px] px-2 py-1.5">
        {tabs.map(({ href, label, icon: Icon }) => {
          const active =
            href === "/" ? pathname === "/" : pathname.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              className={`flex min-w-[68px] flex-col items-center justify-center gap-0.5 rounded-[22px] px-3 py-1.5 text-[10px] font-bold transition-all duration-200 ${
                active
                  ? "bg-[#F97316] text-white shadow-[0_8px_20px_-4px_rgba(249,115,22,0.55)]"
                  : "text-slate-600 hover:text-[#0F172A] dark:text-slate-300 dark:hover:text-white"
              }`}
            >
              <Icon className="h-4 w-4" strokeWidth={active ? 2.5 : 2} />
              <span>{label}</span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
