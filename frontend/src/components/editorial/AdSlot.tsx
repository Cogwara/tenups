import React from "react";
import Link from "next/link";

interface AdSlotProps {
  placement: "homepage_feed" | "in_article_mid" | "sidebar";
}

export function AdSlot({ placement }: AdSlotProps) {
  const adsenseClient = process.env.NEXT_PUBLIC_ADSENSE_CLIENT_ID;
  return (
    <aside
      aria-label="Advertisement"
      data-placement={placement}
      className="my-6 rounded-2xl border border-dashed border-slate-300 bg-slate-100/70 p-4 text-center dark:border-slate-700 dark:bg-slate-900/60"
    >
      <span className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
        Advertisement • Configurable AdSense Slot ({placement})
      </span>
      <div className="mt-2 flex flex-col items-center justify-center py-3">
        {adsenseClient ? (
          <p className="text-xs text-slate-500">
            Google AdSense Active ({adsenseClient})
          </p>
        ) : (
          <p className="text-sm font-medium text-slate-600 dark:text-slate-400">
            Reach global, African & Nigerian readers on TENUPS.{" "}
            <Link href="/advertise" className="font-bold text-[#F97316] underline">
              Partner with us →
            </Link>
          </p>
        )}
      </div>
    </aside>
  );
}
