import React from "react";
import { EditorialPageShell } from "@/components/layout/EditorialPageShell";

export const metadata = { title: "Terms of Service" };

export default function TermsPage() {
  return (
    <EditorialPageShell
      eyebrow="Legal"
      title="Terms of Service"
      subtitle="Guidelines governing use of the TENUPS platform and APIs."
    >
      <p>
        By accessing TENUPS, you agree to respect intellectual property rights, refrain
        from automated abuse or duplicate-vote manipulation, and follow our community
        discussion standards.
      </p>
      <p>
        Licensed images retain their respective creators&apos; copyrights and attribution
        credits as documented in our media library.
      </p>
    </EditorialPageShell>
  );
}
