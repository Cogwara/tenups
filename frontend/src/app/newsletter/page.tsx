import React from "react";
import { NewsletterBox } from "@/components/editorial/NewsletterBox";

export default function NewsletterPage() {
  return (
    <div className="mx-auto max-w-5xl space-y-8 px-4 py-12">
      <div className="text-center">
        <p className="text-xs font-bold uppercase tracking-widest text-[#F97316]">
          Weekly Editorial Briefing
        </p>
        <h1 className="mt-2 font-display text-4xl font-black text-[#0F172A] dark:text-white">
          TENUPS Dispatch Newsletter
        </h1>
        <p className="mx-auto mt-3 max-w-2xl text-slate-600 dark:text-slate-400">
          Curated Top 10 rankings, verified statistics, and standout stories from
          Nigeria, Africa, and around the world.
        </p>
      </div>
      <NewsletterBox source="newsletter_page" />
    </div>
  );
}
