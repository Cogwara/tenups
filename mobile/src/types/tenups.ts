export interface Category {
  id: number;
  name: string;
  slug: string;
  description: string;
  color: string;
  cover_image_url: string;
  articles_count: number;
}

export interface RankingItem {
  id: string;
  number: number;
  title: string;
  subtitle: string;
  image: string;
  description: string;
  key_facts: string[];
  supporting_stats: Record<string, string | number>;
  source_name: string;
  source: string;
  reader_votes_count: number;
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
  author: { full_name: string; job_title?: string } | null;
  featured_image: string;
  thumbnail: string;
  published_at: string | null;
  reading_time: number;
  views: number;
  likes: number;
  shares: number;
  is_trending: boolean;
  is_featured: boolean;
}

export interface ArticleDetail extends ArticleSummary {
  conclusion: string;
  ranking_criteria: string;
  allow_reader_voting: boolean;
  allow_comments: boolean;
  ranking_items: RankingItem[];
  sources: { id: number; title: string; publisher: string; url: string }[];
  is_liked: boolean;
  is_saved: boolean;
  user_voted_item_id: string | null;
}

export interface UserSession {
  id: string;
  email: string;
  username: string;
  first_name: string;
  last_name: string;
  full_name: string;
  role_slug: string;
  role: { name: string; slug: string } | null;
  profile?: {
    bio: string;
    preferred_currency: string;
    push_notifications: boolean;
    followed_category_slugs: string[];
  };
}

export interface CommentItem {
  id: string;
  author_name: string;
  body: string;
  created_at: string;
}

export interface PaginatedResponse<T> {
  count: number;
  results: T[];
}
