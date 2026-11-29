export interface Category {
  id: number;
  name: string;
  slug: string;
  description: string;
  icon: string;
  color: string;
  cover_image_url: string;
  display_order: number;
  is_featured: boolean;
  meta_title?: string;
  meta_description?: string;
  articles_count: number;
  subcategories?: { id: number; name: string; slug: string; description: string }[];
}

export interface Tag {
  id: number;
  name: string;
  slug: string;
  description?: string;
  articles_count?: number;
}

export interface AuthorPublic {
  id: string;
  username: string;
  first_name: string;
  last_name: string;
  full_name: string;
  bio: string;
  job_title: string;
  avatar_url: string;
  location: string;
  twitter_handle: string;
  articles_count: number;
}

export interface RankingItem {
  id: string;
  number: number;
  title: string;
  subtitle: string;
  image: string;
  image_alt: string;
  image_credit: string;
  description: string;
  key_facts: string[];
  supporting_stats: Record<string, string | number>;
  source_name: string;
  source: string;
  accessed_date: string | null;
  is_sponsored_item: boolean;
  reader_votes_count: number;
}

export interface ArticleSource {
  id: number;
  ranking_item: string | null;
  title: string;
  publisher: string;
  url: string;
  published_date: string | null;
  accessed_date: string | null;
  notes: string;
  is_authoritative: boolean;
}

export interface AffiliateItem {
  id: string;
  name: string;
  product_name: string;
  merchant: string;
  slug: string;
  description: string;
  price_display: string;
  currency: string;
  image_url: string;
  disclosure_text: string;
}

export interface ArticleSummary {
  id: string;
  title: string;
  slug: string;
  subtitle: string;
  article_type: string;
  article_type_display: string;
  introduction: string;
  category: Category;
  author: AuthorPublic | null;
  tags: Tag[];
  featured_image: string;
  featured_image_alt: string;
  thumbnail: string;
  status: string;
  status_display: string;
  is_featured: boolean;
  is_editors_pick: boolean;
  is_trending: boolean;
  is_demo_content: boolean;
  is_sponsored: boolean;
  sponsor_name: string;
  ai_generated: boolean;
  published_at: string | null;
  updated_at: string;
  scheduled_for: string | null;
  reading_time: number;
  views: number;
  likes: number;
  shares: number;
  ranking_count: number;
}

export interface ArticleDetail extends ArticleSummary {
  content: string;
  conclusion: string;
  ranking_criteria: string;
  featured_image_credit: string;
  seo_title: string;
  meta_description: string;
  keywords: string[];
  canonical_url: string;
  allow_reader_voting: boolean;
  allow_comments: boolean;
  ai_provider_used: string;
  social_content: Record<string, string>;
  approved_at: string | null;
  ranking_items: RankingItem[];
  sections: { id: number; heading: string; body: string; order: number }[];
  sources: ArticleSource[];
  affiliate_links: AffiliateItem[];
  comments_count: number;
  is_liked: boolean;
  is_saved: boolean;
  user_voted_item_id: string | null;
}

export interface CompactRankEntry {
  id: string;
  number: number;
  title: string;
  subtitle: string;
  image: string;
}

export interface RankingItemDetailResponse {
  item: RankingItem;
  extended_info: {
    provider: string;
    headline: string;
    extended_summary: string;
    extra_facts: string[];
    reference_url: string;
    reference_label: string;
    secondary_url: string;
    secondary_label: string;
    fallback_image?: string;
    topics: string[];
  };
  article: {
    id: string;
    slug: string;
    title: string;
    subtitle: string;
    published_at: string | null;
    ranking_criteria: string;
    allow_reader_voting: boolean;
    total_items: number;
    category: Category | null;
    author: AuthorPublic | null;
  };
  comparison: {
    rank: number;
    total_items: number;
    is_top_pick: boolean;
    is_podium: boolean;
    leader: CompactRankEntry | null;
    reader_votes_count: number;
    total_article_votes: number;
    vote_share_percent: number;
    user_voted_item_id: string | null;
  };
  navigation: {
    higher_rank: CompactRankEntry | null;
    lower_rank: CompactRankEntry | null;
    all_ranks: CompactRankEntry[];
  };
  sources: {
    id: string;
    title: string;
    publisher: string;
    url: string;
    notes: string;
  }[];
}

export interface UserSession {
  id: string;
  email: string;
  username: string;
  first_name: string;
  last_name: string;
  full_name: string;
  role_slug: string;
  role: { id: number; slug: string; name: string } | null;
  email_verified: boolean;
  is_active: boolean;
  profile?: {
    bio: string;
    job_title: string;
    avatar_url: string;
    location: string;
    country: string;
    preferred_currency: string;
    followed_category_slugs: string[];
  };
}

export interface CommentItem {
  id: string;
  article: string;
  article_title?: string;
  parent: string | null;
  author_name: string;
  author_avatar: string;
  body: string;
  status: string;
  is_correction_feedback: boolean;
  likes_count: number;
  created_at: string;
}

export interface PaginatedResponse<T> {
  count: number;
  total_pages: number;
  current_page: number;
  page_size: number;
  next: string | null;
  previous: string | null;
  results: T[];
}
