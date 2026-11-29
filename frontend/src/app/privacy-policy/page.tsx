import React from "react";
import { EditorialPageShell } from "@/components/layout/EditorialPageShell";

export const metadata = { title: "Privacy Policy" };

export default function PrivacyPolicyPage() {
  return (
    <EditorialPageShell
      eyebrow="Legal"
      title="Privacy Policy"
      subtitle="How TENUPS collects, protects, and uses your data across web and mobile apps."
    >
      <p>
        Visitors may browse TENUPS freely without creating an account. When you
        register as a reader or subscribe to our newsletter, we collect only the
        information required to deliver saved articles, reading history, notifications,
        and email dispatches.
      </p>
      <p>
        Passwords are securely hashed, sessions use rotating JWT refresh tokens, and
        you may unsubscribe from newsletters or request account deletion at any time.
      </p>
    </EditorialPageShell>
  );
}
