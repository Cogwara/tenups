import type { Metadata } from "next";
import "./globals.css";
import { AppProviders } from "@/components/providers/AppProviders";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3010";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: "TENUPS — The World, Ranked.",
    template: "%s | TENUPS",
  },
  description:
    "Researched Top 10 lists, global rankings, discoveries, facts, and trending stories from around the world — with strong representation of Africa and Nigeria.",
  keywords: [
    "TENUPS",
    "Top 10",
    "Rankings",
    "Africa",
    "Nigeria",
    "Global Discovery",
    "Technology",
    "Business",
  ],
  openGraph: {
    type: "website",
    siteName: "TENUPS",
    title: "TENUPS — The World, Ranked.",
    description: "Discover More. Know More. Global Top 10 rankings and stories.",
    url: SITE_URL,
  },
  twitter: {
    card: "summary_large_image",
    title: "TENUPS — The World, Ranked.",
    description: "Researched Top 10 lists and discoveries from around the world.",
  },
  icons: {
    icon: "/tenups-icon.svg",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen font-sans">
        <AppProviders>
          <div className="flex min-h-screen flex-col">
            <SiteHeader />
            <main className="flex-1">{children}</main>
            <SiteFooter />
          </div>
        </AppProviders>
      </body>
    </html>
  );
}
