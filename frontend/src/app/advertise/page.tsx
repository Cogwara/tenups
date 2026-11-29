import React from "react";
import { EditorialPageShell } from "@/components/layout/EditorialPageShell";

export const metadata = { title: "Advertise on TENUPS" };

export default function AdvertisePage() {
  return (
    <EditorialPageShell
      eyebrow="Partnerships"
      title="Advertise & Sponsor on TENUPS"
      subtitle="Connect with curious global, African, and Nigerian audiences through transparent, brand-safe formats."
    >
      <p>
        TENUPS offers responsive display placements, newsletter sponsorships, affiliate
        product spotlights, and clearly disclosed sponsored content campaigns in USD,
        NGN, GBP, and EUR.
      </p>
      <div className="rounded-2xl border border-orange-200 bg-orange-50/60 p-5 dark:border-orange-900 dark:bg-orange-950/20">
        <h2 className="font-display text-sm font-black uppercase text-[#F97316]">
          Editorial Independence Guarantee
        </h2>
        <p className="mt-1 text-sm">
          Sponsors never secretly influence TENUPS editorial rankings. All paid
          placements and affiliate links carry prominent, transparent disclosure labels.
        </p>
      </div>
    </EditorialPageShell>
  );
}
