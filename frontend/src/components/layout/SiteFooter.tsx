import React from "react";
import Link from "next/link";
import { TenupsLogo } from "@/components/brand/TenupsLogo";

const CATEGORIES = [
  "world",
  "africa",
  "nigeria",
  "technology",
  "business",
  "entertainment",
  "sports",
  "science",
  "history",
  "lifestyle",
  "youtube",
  "forbes",
];

export function SiteFooter() {
  return (
    <footer className="mt-20 border-t border-slate-200 bg-[#0F172A] text-slate-300 dark:border-slate-800">
      <div className="mx-auto max-w-7xl px-4 py-14">
        <div className="grid gap-10 md:grid-cols-2 lg:grid-cols-4">
          {/* Brand */}
          <div className="space-y-4">
            <TenupsLogo variant="light" size="md" showTagline />
            <p className="text-sm leading-relaxed text-slate-400">
              TENUPS is a global digital media and discovery publication
              delivering researched Top 10 rankings, facts, comparisons, and
              stories worldwide — with deep representation of Africa and
              Nigeria.
            </p>
            <p className="text-xs font-semibold uppercase tracking-widest text-[#F97316]">
              Discover More. Know More.
            </p>
          </div>

          {/* Categories */}
          <div>
            <h3 className="mb-4 text-xs font-bold uppercase tracking-wider text-white">
              Explore Categories
            </h3>
            <ul className="grid grid-cols-2 gap-2 text-sm">
              {CATEGORIES.map((slug) => (
                <li key={slug}>
                  <Link
                    href={`/category/${slug}`}
                    className="capitalize text-slate-400 transition hover:text-[#F97316]"
                  >
                    {slug}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Publication */}
          <div>
            <h3 className="mb-4 text-xs font-bold uppercase tracking-wider text-white">
              Publication
            </h3>
            <ul className="space-y-2 text-sm">
              <li><Link href="/about" className="text-slate-400 hover:text-white">About TENUPS</Link></li>
              <li><Link href="/authors" className="text-slate-400 hover:text-white">Editorial Team & Authors</Link></li>
              <li><Link href="/trending" className="text-slate-400 hover:text-white">Trending Top 10</Link></li>
              <li><Link href="/suggest-a-topic" className="text-slate-400 hover:text-white">Suggest a Topic</Link></li>
              <li><Link href="/newsletter" className="text-slate-400 hover:text-white">Newsletter</Link></li>
              <li><Link href="/advertise" className="text-slate-400 hover:text-white">Advertise & Partnerships</Link></li>
              <li><Link href="/contact" className="text-slate-400 hover:text-white">Contact Us</Link></li>
            </ul>
          </div>

          {/* Trust & Policies */}
          <div>
            <h3 className="mb-4 text-xs font-bold uppercase tracking-wider text-white">
              Editorial Standards & Legal
            </h3>
            <ul className="space-y-2 text-sm">
              <li><Link href="/editorial-policy" className="text-slate-400 hover:text-white">Editorial & AI Policy</Link></li>
              <li><Link href="/corrections-policy" className="text-slate-400 hover:text-white">Corrections Policy</Link></li>
              <li><Link href="/privacy-policy" className="text-slate-400 hover:text-white">Privacy Policy</Link></li>
              <li><Link href="/terms" className="text-slate-400 hover:text-white">Terms of Service</Link></li>
              <li><Link href="/admin" className="text-slate-400 hover:text-[#F97316]">Editorial Dashboard</Link></li>
            </ul>
          </div>
        </div>

        <div className="mt-12 flex flex-col items-center justify-between gap-4 border-t border-slate-800 pt-6 text-xs text-slate-500 sm:flex-row">
          <p>© {new Date().getFullYear()} TENUPS Digital Media. All rights reserved.</p>
          <p>
            Editorial rankings are strictly independent of sponsors & reader polls.
          </p>
        </div>
      </div>
    </footer>
  );
}
