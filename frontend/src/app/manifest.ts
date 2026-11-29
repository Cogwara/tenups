import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "TENUPS — The World, Ranked.",
    short_name: "TENUPS",
    description:
      "Global Digital Media, Top 10 Ranking and Discovery Platform with strong Africa & Nigeria representation.",
    start_url: "/",
    display: "standalone",
    background_color: "#0F172A",
    theme_color: "#F97316",
    icons: [
      {
        src: "/tenups-icon.svg",
        sizes: "any",
        type: "image/svg+xml",
      },
    ],
  };
}
