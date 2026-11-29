import React from "react";
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { TenupsLogo } from "@/components/brand/TenupsLogo";
import { ArticleCard } from "@/components/editorial/ArticleCard";
import { AdSlot } from "@/components/editorial/AdSlot";
import { formatNumber } from "@/lib/api";
import type { ArticleSummary } from "@/types/tenups";

const mockArticle: ArticleSummary = {
  id: "art-1",
  title: "Top 10 Fastest-Growing Tech & Startup Hubs in Africa",
  slug: "top-10-fastest-growing-tech-startup-hubs-in-africa",
  subtitle: "From Lagos to Nairobi, ten hubs defining Africa's digital decade.",
  article_type: "top_10",
  article_type_display: "Top 10",
  introduction: "Intro text",
  category: {
    id: 1,
    name: "Africa",
    slug: "africa",
    description: "African innovation",
    icon: "compass",
    color: "#F97316",
    cover_image_url: "",
    display_order: 2,
    is_featured: true,
    articles_count: 3,
  },
  author: {
    id: "u1",
    username: "amara",
    first_name: "Amara",
    last_name: "Okafor",
    full_name: "Amara Okafor",
    bio: "",
    job_title: "Senior Editor",
    avatar_url: "",
    location: "Lagos",
    twitter_handle: "",
    articles_count: 4,
  },
  tags: [],
  featured_image: "https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5",
  featured_image_alt: "Africa tech",
  thumbnail: "https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5",
  status: "published",
  status_display: "Published",
  is_featured: true,
  is_editors_pick: true,
  is_trending: true,
  is_demo_content: true,
  is_sponsored: false,
  sponsor_name: "",
  ai_generated: false,
  published_at: "2026-11-20T10:00:00Z",
  updated_at: "2026-11-20T10:00:00Z",
  scheduled_for: null,
  reading_time: 9,
  views: 48920,
  likes: 1420,
  shares: 680,
  ranking_count: 10,
};

describe("TENUPS Frontend Components", () => {
  it("renders TenupsLogo with tagline", () => {
    render(<TenupsLogo showTagline />);
    expect(screen.getByText(/The World, Ranked\./i)).toBeInTheDocument();
  });

  it("renders ArticleCard with category, title, author, reading time, and demo label", () => {
    render(<ArticleCard article={mockArticle} />);
    expect(screen.getByText(mockArticle.title)).toBeInTheDocument();
    expect(screen.getByText("Africa")).toBeInTheDocument();
    expect(screen.getByText("Amara Okafor")).toBeInTheDocument();
    expect(screen.getByText(/9 min/i)).toBeInTheDocument();
    expect(screen.getByText("Demo Edition")).toBeInTheDocument();
  });

  it("renders AdSlot clearly labeled as Advertisement", () => {
    render(<AdSlot placement="homepage_feed" />);
    expect(screen.getByLabelText("Advertisement")).toBeInTheDocument();
  });

  it("formats view numbers concisely", () => {
    expect(formatNumber(48920)).toBe("48.9K");
    expect(formatNumber(1250000)).toBe("1.3M");
    expect(formatNumber(42)).toBe("42");
  });
});
