"""
TENUPS AI Editorial Assistant Services.
Handles provider resolution, automatic fallback, usage logging, and editorial guardrails.
NEVER auto-publishes AI-generated articles.
"""

import logging
from datetime import date
from typing import Any, Callable

from django.db import transaction

from apps.ai_engine.models import AIProvider, AIUsageLog
from apps.ai_engine.providers import (
    AIProviderError,
    AIResponse,
    PROVIDER_REGISTRY,
    parse_json_payload,
)
from apps.analytics.services import log_audit
from apps.content.models import Article, Category, RankingItem, ResearchReport, Tag, TopicIdea
from apps.content.services import calculate_reading_time, create_revision

logger = logging.getLogger(__name__)

EDITORIAL_FACTUAL_RULES = (
    "STRICT TENUPS EDITORIAL RULES:\n"
    "1. NEVER invent statistics or fabricate URLs/sources.\n"
    "2. NEVER present estimates as confirmed figures; mark unverified numbers clearly as [NEEDS VERIFICATION].\n"
    "3. Clearly distinguish verifiable facts from editorial opinions.\n"
    "4. Flag conflicting data or missing evidence transparently.\n"
    "5. Output valid JSON strictly matching the requested schema.\n"
)


def _get_ordered_providers(preferred_slug: str = "") -> list[AIProvider]:
    qs = list(AIProvider.objects.filter(is_active=True).order_by("-is_default", "priority"))
    if preferred_slug:
        qs.sort(key=lambda p: (0 if p.slug == preferred_slug else 1, p.priority))
    return qs


def execute_with_fallback(
    task_type: str,
    system_prompt: str,
    user_prompt: str,
    user=None,
    preferred_provider: str = "",
    fallback_builder: Callable[[], dict] | None = None,
) -> tuple[dict, AIResponse]:
    """
    Runs prompt against preferred active AI provider with automatic fallback through
    remaining active providers. Logs every attempt in AIUsageLog.
    If no external provider is configured/reachable in local development, uses the
    editorial scaffold builder and explicitly flags used_template_fallback=True so
    editors know to review/enrich or configure API keys.
    """
    providers = _get_ordered_providers(preferred_provider)
    errors = []

    for idx, provider_cfg in enumerate(providers):
        adapter_cls = PROVIDER_REGISTRY.get(provider_cfg.slug)
        if not adapter_cls:
            continue
        adapter = adapter_cls(
            model_name=provider_cfg.model_name,
            base_url=provider_cfg.base_url,
            api_key_env_var=provider_cfg.api_key_env_var,
            max_tokens=provider_cfg.max_tokens,
            temperature=provider_cfg.temperature,
        )
        if not adapter.is_configured():
            errors.append(f"{provider_cfg.slug}: not configured")
            continue

        try:
            resp = adapter.generate_json(system_prompt, user_prompt)
            parsed = parse_json_payload(resp.content)
            AIUsageLog.objects.create(
                provider=provider_cfg,
                provider_slug=provider_cfg.slug,
                user=user if getattr(user, "is_authenticated", False) else None,
                task_type=task_type,
                model_name=resp.model_name,
                prompt_tokens=resp.prompt_tokens,
                completion_tokens=resp.completion_tokens,
                total_tokens=resp.total_tokens,
                latency_ms=resp.latency_ms,
                status="fallback" if idx > 0 else "success",
            )
            return parsed, resp
        except Exception as exc:
            is_rl = isinstance(exc, AIProviderError) and exc.rate_limited
            AIUsageLog.objects.create(
                provider=provider_cfg,
                provider_slug=provider_cfg.slug,
                user=user if getattr(user, "is_authenticated", False) else None,
                task_type=task_type,
                model_name=provider_cfg.model_name,
                status="rate_limited" if is_rl else "failed",
                error_message=str(exc)[:500],
            )
            errors.append(f"{provider_cfg.slug}: {exc}")
            logger.warning("AI provider %s failed for %s: %s", provider_cfg.slug, task_type, exc)

    if fallback_builder:
        data = fallback_builder()
        resp = AIResponse(
            content="",
            provider_slug="editorial_scaffold",
            model_name="offline-editorial-template",
            used_template_fallback=True,
        )
        AIUsageLog.objects.create(
            provider=None,
            provider_slug="editorial_scaffold",
            user=user if getattr(user, "is_authenticated", False) else None,
            task_type=task_type,
            model_name="offline-editorial-template",
            status="fallback",
            error_message="; ".join(errors)[:450],
            metadata={"fallback_reason": "No live AI provider credentials configured or reachable."},
        )
        return data, resp

    raise AIProviderError("All AI providers failed: " + "; ".join(errors), status_code=503)


def discover_topics(
    category_slug: str = "",
    region_focus: str = "global",
    topic_type: str = "trending",
    count: int = 10,
    save_ideas: bool = False,
    preferred_provider: str = "",
    user=None,
) -> dict:
    count = max(1, min(int(count), 30))
    category = Category.objects.filter(slug=category_slug).first() if category_slug else None
    cat_label = category.name if category else "All Categories (Global, Africa, Nigeria, Tech, Business)"

    system_prompt = (
        "You are the TENUPS Editorial Topic Strategist. "
        + EDITORIAL_FACTUAL_RULES
        + 'Return JSON: {"topics": [{"topic": str, "category_slug": str, "description": str, '
        '"target_audience": str, "search_intent": str, "trend_score": int(1-100), '
        '"priority": "low"|"medium"|"high"|"urgent", "region_focus": "global"|"africa"|"nigeria", '
        '"seo_headlines": [str, str]}]}'
    )
    user_prompt = (
        f"Generate {count} compelling Top 10 / Ranked List topic ideas for TENUPS.\n"
        f"Category focus: {cat_label}\nRegion focus: {region_focus}\nTopic style: {topic_type}\n"
        "Include strong SEO headlines and ensure representation of Global, African, and Nigerian opportunities."
    )

    def _scaffold():
        seeds = [
            ("Top 10 Emerging AI Startups Transforming African Industries", "technology", "africa", 92, "high"),
            ("Top 10 Fastest-Growing Nigerian Fintech & Payment Platforms", "nigeria", "nigeria", 95, "urgent"),
            ("Top 10 Most Innovative Smart Cities Around the World", "world", "global", 88, "high"),
            ("Top 10 Highest-Impact Renewable Energy Projects in Africa", "science", "africa", 90, "high"),
            ("Top 10 Nigerian Creative Exports Winning Global Recognition", "entertainment", "nigeria", 91, "high"),
            ("Top 10 Most Profitable Digital Business Models for Emerging Markets", "business", "global", 87, "medium"),
            ("Top 10 Iconic Sporting Achievements by African Athletes", "sports", "africa", 89, "high"),
            ("Top 10 Historic Trade Routes That Connected Ancient Africa to the World", "history", "africa", 85, "medium"),
            ("Top 10 Underrated Eco-Tourism & Cultural Destinations in Nigeria", "lifestyle", "nigeria", 86, "medium"),
            ("Top 10 Scientific Discoveries Reshaping Global Medicine", "science", "global", 88, "high"),
        ]
        target_slug = category.slug if category else None
        out = []
        for i in range(count):
            base_title, cslug, reg, score, prio = seeds[i % len(seeds)]
            suffix = f" — Edition {i // len(seeds) + 1}" if i >= len(seeds) else ""
            chosen_slug = target_slug or cslug
            chosen_reg = region_focus if region_focus in ("global", "africa", "nigeria") else reg
            out.append(
                {
                    "topic": f"{base_title}{suffix}",
                    "category_slug": chosen_slug,
                    "description": f"Editorial {topic_type} ranking concept tailored for {chosen_reg} discovery readers.",
                    "target_audience": "Global, African, and Nigerian curious readers",
                    "search_intent": "Informational / Top 10 Comparison",
                    "trend_score": max(60, min(99, score - (i % 7))),
                    "priority": prio,
                    "region_focus": chosen_reg,
                    "seo_headlines": [
                        f"{base_title}{suffix} (Complete Ranked Guide)",
                        f"{base_title}{suffix}: Data, Facts & Key Insights",
                    ],
                }
            )
        return {"topics": out}

    data, resp = execute_with_fallback(
        "topic_discovery", system_prompt, user_prompt, user=user, preferred_provider=preferred_provider, fallback_builder=_scaffold
    )
    topics = data.get("topics", [])[:count]

    saved_ids = []
    if save_ideas:
        cat_map = {c.slug: c for c in Category.objects.all()}
        for t in topics:
            c_obj = cat_map.get(t.get("category_slug")) or category
            idea = TopicIdea.objects.create(
                topic=str(t.get("topic", "Untitled Topic"))[:255],
                category=c_obj,
                description=t.get("description", ""),
                target_audience=t.get("target_audience", "Global readers")[:160],
                search_intent=t.get("search_intent", "Informational")[:120],
                trend_score=int(t.get("trend_score", 75)),
                priority=t.get("priority", "medium") if t.get("priority") in ("low", "medium", "high", "urgent") else "medium",
                region_focus=t.get("region_focus", region_focus) if t.get("region_focus") in ("global", "africa", "nigeria") else "global",
                topic_type=topic_type,
                seo_headlines=t.get("seo_headlines", []),
                suggested_date=date.today(),
                suggested_by=user if getattr(user, "is_authenticated", False) else None,
                status="saved",
            )
            saved_ids.append(str(idea.id))

    return {
        "provider_used": resp.provider_slug,
        "model_used": resp.model_name,
        "used_template_fallback": resp.used_template_fallback,
        "count": len(topics),
        "saved_ids": saved_ids,
        "topics": topics,
    }


def generate_research_brief(
    topic: str,
    category_slug: str = "",
    ranking_criteria: str = "",
    preferred_provider: str = "",
    user=None,
) -> tuple[ResearchReport, AIResponse]:
    category = Category.objects.filter(slug=category_slug).first() if category_slug else None
    system_prompt = (
        "You are the TENUPS Research Assistant. "
        + EDITORIAL_FACTUAL_RULES
        + 'Return JSON: {"title": str, "ranking_criteria": str, "research_questions": [str], '
        '"summary": str, "findings": [str], "conflicting_data": [str], '
        '"extracted_statistics": [{"metric": str, "value": str, "verification_note": str}], '
        '"missing_evidence": [str], "sources": [{"title": str, "publisher": str, "url": str, "note": str}]}'
    )
    user_prompt = (
        f"Create a verified editorial research brief for the topic: '{topic}'.\n"
        f"Category: {category.name if category else 'General'}\n"
        f"Proposed Ranking Criteria: {ranking_criteria or 'Define objective, transparent editorial criteria.'}\n"
        "Flag any missing primary evidence or conflicting datasets for human fact-checking."
    )

    def _scaffold():
        return {
            "title": f"Research Brief: {topic}",
            "ranking_criteria": ranking_criteria or "Objective impact, verifiable public metrics, longevity, and regional/global significance.",
            "research_questions": [
                f"What authoritative primary datasets benchmark '{topic}'?",
                "Which official reports provide the latest verified figures?",
                "Where do independent rankings disagree in methodology?",
                "What Africa and Nigeria perspectives should be accurately represented?",
            ],
            "summary": (
                f"Structured research brief scaffold for '{topic}'. Configure a live Gemini, Groq, or Ollama "
                "provider in environment variables for AI-assisted synthesis, and verify all facts before editorial sign-off."
            ),
            "findings": [
                "Transparent ranking methodology must be disclosed in the introduction.",
                "Every ranked entry requires at least one authoritative reference URL and access date.",
            ],
            "conflicting_data": [
                "Third-party estimates frequently diverge depending on reporting year and scope—editor verification required."
            ],
            "extracted_statistics": [
                {"metric": "Primary dataset verification", "value": "[NEEDS VERIFICATION]", "verification_note": "Attach audited public source before publishing."}
            ],
            "missing_evidence": [
                "Latest 2026 primary institutional statistics need manual citation attachment."
            ],
            "sources": [
                {"title": "World Bank Open Data", "publisher": "World Bank", "url": "https://data.worldbank.org/", "note": "Authoritative reference portal to check"},
                {"title": "UN Data Portal", "publisher": "United Nations", "url": "https://data.un.org/", "note": "Authoritative global indicators"},
            ],
        }

    data, resp = execute_with_fallback(
        "research", system_prompt, user_prompt, user=user, preferred_provider=preferred_provider, fallback_builder=_scaffold
    )
    report = ResearchReport.objects.create(
        title=str(data.get("title", f"Research Brief: {topic}"))[:255],
        category=category,
        ranking_criteria=data.get("ranking_criteria", ranking_criteria),
        research_questions=data.get("research_questions", []),
        summary=data.get("summary", ""),
        findings=data.get("findings", []),
        conflicting_data=data.get("conflicting_data", []),
        extracted_statistics=data.get("extracted_statistics", []),
        missing_evidence=data.get("missing_evidence", []),
        sources=data.get("sources", []),
        accessed_date=date.today(),
        human_approved=False,
        created_by=user if getattr(user, "is_authenticated", False) else None,
    )
    log_audit(user, "ai_research_brief", "ResearchReport", str(report.id), f"Generated research brief: {report.title}")
    return report, resp


@transaction.atomic
def generate_article_draft(
    topic: str,
    category_slug: str,
    article_type: str = Article.TYPE_TOP_10,
    ranking_criteria: str = "",
    research_report_id: str | None = None,
    preferred_provider: str = "",
    user=None,
) -> tuple[Article, AIResponse]:
    """
    Generates a complete structured Top 10 / Ranked draft article + SEO + social scripts.
    ALWAYS saved with status = AI_GENERATED (never auto-published!).
    """
    category = Category.objects.filter(slug=category_slug).first() or Category.objects.first()
    report = ResearchReport.objects.filter(id=research_report_id).first() if research_report_id else None
    item_count = 20 if article_type == Article.TYPE_TOP_20 else 10

    system_prompt = (
        "You are the TENUPS Senior Editorial AI Assistant. "
        + EDITORIAL_FACTUAL_RULES
        + 'Return JSON: {"title": str, "subtitle": str, "introduction": str, "conclusion": str, '
        '"ranking_criteria": str, "seo_title": str, "meta_description": str, "keywords": [str], '
        '"ranking_items": [{"number": int, "title": str, "subtitle": str, "description": str, '
        '"key_facts": [str], "supporting_stats": {}, "source_name": str, "source": str}], '
        '"social_content": {"facebook": str, "instagram": str, "x": str, "linkedin": str, '
        '"tiktok_60s": str, "youtube_shorts_60s": str}}'
    )
    research_context = f"\nApproved Research Summary:\n{report.summary}" if report else ""
    user_prompt = (
        f"Draft a high-quality, engaging, factual TENUPS {article_type} article on: '{topic}'.\n"
        f"Category: {category.name}\nRanking Criteria: {ranking_criteria or 'Clear editorial methodology'}\n"
        f"Include {item_count} ranked entries numbered from {item_count} down to 1.{research_context}\n"
        "Remember: never fabricate statistics or fake URLs. Leave unknown URLs empty for editor verification."
    )

    def _scaffold():
        items = [
            {
                "number": n,
                "title": f"Ranked Entry #{n} — {topic[:60]}",
                "subtitle": f"Editorial draft highlight #{n} (requires human verification)",
                "description": (
                    f"Draft editorial explanation for position #{n} in '{topic}'. "
                    "Edit this entry with verified facts, regional context, and primary citations before publishing."
                ),
                "key_facts": [
                    "Verified fact placeholder — editor review required",
                    "Regional & global significance note",
                ],
                "supporting_stats": {"Verification": "Pending Editor Review"},
                "source_name": "Primary Source (Attach Citation)",
                "source": "",
            }
            for n in range(item_count, 0, -1)
        ]
        return {
            "title": topic if topic.lower().startswith("top") else f"Top {item_count} {topic}",
            "subtitle": f"A researched TENUPS editorial draft examining {topic} with clear ranking criteria.",
            "introduction": (
                f"Welcome to this TENUPS editorial draft exploring {topic}. Before publication, editors should "
                "review every ranked entry, verify supporting statistics, and attach authoritative references."
            ),
            "conclusion": (
                f"These {item_count} entries highlight the most notable stories shaping {topic}. "
                "Share your perspective in the reader poll once published."
            ),
            "ranking_criteria": ranking_criteria or "Objective impact, verifiable records, and editorial relevance.",
            "seo_title": f"{topic[:140]} | TENUPS",
            "meta_description": f"Discover TENUPS's researched breakdown of {topic} — facts, rankings, and insights.",
            "keywords": [category.name, "Top 10", "TENUPS", "Rankings"],
            "ranking_items": items,
            "social_content": _build_social_scaffold(topic, "60 seconds"),
        }

    data, resp = execute_with_fallback(
        "article_generation", system_prompt, user_prompt, user=user, preferred_provider=preferred_provider, fallback_builder=_scaffold
    )

    # STRICT GUARDRAIL: Always saved as AI_GENERATED, NEVER published automatically
    article = Article.objects.create(
        title=str(data.get("title", topic))[:255],
        subtitle=str(data.get("subtitle", ""))[:360],
        article_type=article_type if article_type in dict(Article.ARTICLE_TYPE_CHOICES) else Article.TYPE_TOP_10,
        introduction=data.get("introduction", ""),
        conclusion=data.get("conclusion", ""),
        content=f"{data.get('introduction', '')}\n\n{data.get('conclusion', '')}",
        ranking_criteria=data.get("ranking_criteria", ranking_criteria),
        category=category,
        author=user if getattr(user, "is_authenticated", False) else None,
        featured_image=category.cover_image_url or "",
        featured_image_alt=f"{data.get('title', topic)} — TENUPS draft cover",
        seo_title=str(data.get("seo_title", topic))[:160],
        meta_description=str(data.get("meta_description", ""))[:320],
        keywords=data.get("keywords", []),
        status=Article.STATUS_AI_GENERATED,
        ai_generated=True,
        ai_provider_used=resp.provider_slug,
        research_report=report,
        social_content=data.get("social_content", {}),
    )

    keywords = data.get("keywords", [])
    if keywords:
        tags = [Tag.objects.get_or_create(name=str(k)[:80])[0] for k in keywords[:8] if str(k).strip()]
        article.tags.set(tags)

    seen_numbers = set()
    for raw_item in data.get("ranking_items", []):
        num = int(raw_item.get("number", 0))
        if num < 1 or num in seen_numbers:
            continue
        seen_numbers.add(num)
        RankingItem.objects.create(
            article=article,
            number=num,
            title=str(raw_item.get("title", f"Entry #{num}"))[:255],
            subtitle=str(raw_item.get("subtitle", ""))[:255],
            description=str(raw_item.get("description", "")),
            key_facts=raw_item.get("key_facts", []) if isinstance(raw_item.get("key_facts"), list) else [],
            supporting_stats=raw_item.get("supporting_stats", {}) if isinstance(raw_item.get("supporting_stats"), dict) else {},
            source_name=str(raw_item.get("source_name", ""))[:200],
            source=str(raw_item.get("source", ""))[:600],
            accessed_date=date.today(),
        )

    article.reading_time = calculate_reading_time(article)
    article.save(update_fields=["reading_time"])
    create_revision(article, user, f"AI draft generated via {resp.provider_slug} (awaiting human review)")
    log_audit(user, "ai_generate_article", "Article", str(article.id), f"AI draft created: {article.title}")
    return article, resp


def _build_social_scaffold(title: str, duration: str) -> dict:
    return {
        "facebook_post": f"🌍 THE WORLD, RANKED: {title}\n\nWhich entry surprised you most? Read the full breakdown with facts & sources on TENUPS and cast your vote in the reader poll!",
        "instagram_caption": f"✨ {title}\n\nSwipe through our countdown from #10 to #1 — researched rankings, key facts, and global + African insights.\n\n#TENUPS #TheWorldRanked #Top10 #DiscoverMore",
        "x_post": f"New on @TENUPS: {title} — counted down 10 to 1 with sources & reader voting. Which #1 would you pick? 👇",
        "linkedin_post": f"New TENUPS Editorial Feature: {title}.\n\nWe examined verifiable data, regional momentum, and global context to compile this ranked briefing. Explore the methodology and full list on TENUPS.",
        "tiktok_script": f"[{duration} TikTok Script]\nHOOK (0-5s): You won't believe what took the #1 spot in {title}!\nBODY: Quick countdown of the top 3 surprises with on-screen stat cards.\nCTA (last 5s): Full 10-to-1 breakdown is live on TENUPS — comment your #1!",
        "youtube_shorts_script": f"[{duration} YouTube Shorts Script]\nINTRO: Welcome to TENUPS — The World, Ranked. Today: {title}.\nCOUNTDOWN: Highlight #3, #2, and reveal #1 with a punchy fact.\nOUTRO: Subscribe and read the cited Top 10 at TENUPS.",
        "video_duration": duration,
    }


def generate_social_media_pack(
    article: Article | None = None,
    title: str = "",
    summary: str = "",
    video_duration: str = "60 seconds",
    preferred_provider: str = "",
    user=None,
) -> tuple[dict, AIResponse]:
    target_title = article.title if article else title
    target_summary = (article.subtitle or article.introduction[:400]) if article else summary
    if video_duration not in ("30 seconds", "60 seconds", "90 seconds"):
        video_duration = "60 seconds"

    system_prompt = (
        "You are the TENUPS Social Media & Short-Form Video Producer. "
        'Return JSON: {"facebook_post": str, "instagram_caption": str, "x_post": str, '
        '"linkedin_post": str, "tiktok_script": str, "youtube_shorts_script": str, "video_duration": str}'
    )
    user_prompt = (
        f"Create a multi-platform social content pack for TENUPS ('The World, Ranked.').\n"
        f"Title: {target_title}\nSummary: {target_summary}\nVideo script target duration: {video_duration}"
    )

    data, resp = execute_with_fallback(
        "social_content",
        system_prompt,
        user_prompt,
        user=user,
        preferred_provider=preferred_provider,
        fallback_builder=lambda: _build_social_scaffold(target_title, video_duration),
    )

    if article:
        article.social_content = data
        article.save(update_fields=["social_content", "updated_at"])

    return data, resp
