"""
Seed TENUPS database with realistic demonstration data across all 10 categories,
6 user roles, AI providers, Top 10 articles with 10-to-1 ranked items, sources,
media assets, monetisation samples, and editorial records.

Usage:
    python manage.py seed_tenups
    python manage.py seed_tenups --if-empty
"""

from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Role, User, UserProfile
from apps.ai_engine.models import AIProvider, AIUsageLog
from apps.analytics.models import AuditLog, SearchQueryLog
from apps.content.models import (
    Article,
    ArticleRevision,
    ArticleSection,
    ArticleSource,
    Category,
    PublishingSchedule,
    RankingItem,
    ResearchReport,
    Subcategory,
    Tag,
    TopicIdea,
)
from apps.engagement.models import (
    Comment,
    NewsletterCampaign,
    NewsletterSubscriber,
    Notification,
)
from apps.media_library.models import MediaAsset
from apps.monetisation.models import Advertisement, AffiliateLink, SponsoredCampaign


CATEGORIES_DATA = [
    ("World", "world", "Countries, cities, global rankings and international discoveries.", "globe", "#0EA5E9", 1, "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1200&q=80"),
    ("Africa", "africa", "African countries, people, businesses, achievements and discoveries.", "compass", "#F97316", 2, "https://images.unsplash.com/photo-1516026672322-bc52d61a55d5?auto=format&fit=crop&w=1200&q=80"),
    ("Nigeria", "nigeria", "Nigerian people, businesses, opportunities and developments.", "map-pin", "#16A34A", 3, "https://images.unsplash.com/photo-1618828665011-0abd973f7bb8?auto=format&fit=crop&w=1200&q=80"),
    ("Technology", "technology", "AI, software, gadgets, inventions and technological innovation.", "cpu", "#6366F1", 4, "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&q=80"),
    ("Business", "business", "Companies, entrepreneurs, investments, wealth and business opportunities.", "briefcase", "#0F172A", 5, "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=1200&q=80"),
    ("Entertainment", "entertainment", "Movies, music, celebrities, television and popular culture.", "film", "#EC4899", 6, "https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3?auto=format&fit=crop&w=1200&q=80"),
    ("Sports", "sports", "Football, basketball, athletes, competitions and sporting records.", "trophy", "#EF4444", 7, "https://images.unsplash.com/photo-1574629810360-7efbbe195018?auto=format&fit=crop&w=1200&q=80"),
    ("Science", "science", "Space, research, scientific discoveries and inventions.", "atom", "#14B8A6", 8, "https://images.unsplash.com/photo-1446776811953-b23d57bd21aa?auto=format&fit=crop&w=1200&q=80"),
    ("History", "history", "Historical events, personalities, civilizations and discoveries.", "landmark", "#B45309", 9, "https://images.unsplash.com/photo-1539650116574-8efeb43e2750?auto=format&fit=crop&w=1200&q=80"),
    ("Lifestyle", "lifestyle", "Travel, food, fashion, health and lifestyle discoveries.", "sparkles", "#8B5CF6", 10, "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1200&q=80"),
    ("YouTube", "youtube", "Top 10 YouTube countdowns, viral videos, African creators, tech, science, and sports highlights playable right inside TENUPS.", "play-circle", "#EF4444", 11, "https://images.unsplash.com/photo-1611162616475-46b635cb6868?auto=format&fit=crop&w=1200&q=80"),
    ("Forbes", "forbes", "Forbes Real-Time Billionaires, Africa's richest leaders, global wealth rankings, business powerhouses, and innovation lists.", "award", "#D97706", 12, "https://images.unsplash.com/photo-1565514020179-026b92b84bb6?auto=format&fit=crop&w=1200&q=80"),
]

SUBCATEGORIES_MAP = {
    "world": ["Global Cities", "Demographics", "Infrastructure"],
    "africa": ["Innovation Hubs", "Economy & Trade", "Culture & Heritage"],
    "nigeria": ["Tech & Startups", "Business Leaders", "Cities & Travel"],
    "technology": ["Artificial Intelligence", "Consumer Tech", "Fintech"],
    "business": ["Global Markets", "Entrepreneurs", "Wealth & Investing"],
    "entertainment": ["Afrobeats & Music", "Cinema & Nollywood", "Streaming"],
    "sports": ["Football", "Athletics", "Basketball"],
    "science": ["Space Exploration", "Climate & Energy", "Medicine"],
    "history": ["Ancient Civilizations", "African Empires", "Modern Milestones"],
    "lifestyle": ["Travel Destinations", "World Cuisine", "Wellness"],
}

ROLES_DATA = [
    (Role.SUPER_ADMIN, "Super Admin", "Unrestricted access to all platform settings, users, AI, and content.", ["*"]),
    (Role.ADMIN, "Administrator", "Manage content, users, analytics, monetisation, and AI providers.", ["manage_content", "manage_users", "manage_ai", "manage_monetisation", "publish"]),
    (Role.EDITOR, "Editor", "Review, approve, schedule, and publish editorial and AI-assisted articles.", ["review_content", "approve_content", "publish", "use_ai"]),
    (Role.AUTHOR, "Author", "Draft articles, manage research briefs, and submit for editorial review.", ["create_content", "edit_own_content", "use_ai"]),
    (Role.CONTRIBUTOR, "Contributor", "Submit draft articles and topic ideas for review.", ["create_draft", "suggest_topics"]),
    (Role.READER, "Registered Reader", "Save articles, vote in reader polls, comment, and manage reading history.", ["read", "comment", "save", "vote"]),
]


def _make_ten_items(entries, fallback_img):
    items = []
    for num, title, subtitle, desc, facts, stats, source_name, source_url, img in entries:
        items.append(
            {
                "number": num,
                "title": title,
                "subtitle": subtitle,
                "description": desc,
                "key_facts": facts,
                "supporting_stats": stats,
                "source_name": source_name,
                "source": source_url,
                "image": img or fallback_img,
                "image_alt": f"{title} — TENUPS ranked highlight",
                "image_credit": "Photo via Unsplash (Demonstration Content)",
            }
        )
    return items


DEMO_ARTICLES = [
    {
        "title": "Top 10 Fastest-Growing Tech & Startup Hubs in Africa",
        "slug": "top-10-fastest-growing-tech-startup-hubs-in-africa",
        "subtitle": "From Lagos's Yaba corridor to Nairobi's Silicon Savannah, these ten urban ecosystems are defining Africa's digital decade.",
        "category_slug": "africa",
        "subcategory": "Innovation Hubs",
        "article_type": Article.TYPE_TOP_10,
        "author_email": "amara.okafor@tenups.com",
        "featured_image": "https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?auto=format&fit=crop&w=1400&q=80",
        "featured_image_alt": "Modern African technology skyline and digital innovation",
        "featured_image_credit": "Photo via Unsplash (Licensed Editorial Demo)",
        "is_featured": True,
        "is_editors_pick": True,
        "is_trending": True,
        "views": 48920,
        "likes": 1420,
        "shares": 680,
        "reading_time": 9,
        "tags": ["Africa", "Startups", "Technology", "Fintech", "Lagos", "Nairobi"],
        "ranking_criteria": "Ranked using startup ecosystem density, venture funding momentum, developer talent growth, accelerator presence, and regional market reach (Demonstration Dataset).",
        "introduction": (
            "Africa's technology sector has matured from early mobile-money experiments into a multi-billion-dollar "
            "innovation landscape spanning fintech, AI, climate tech, logistics, and healthtech. This demonstration "
            "ranking highlights ten standout hubs powering the continent's next wave of global companies."
        ),
        "conclusion": (
            "While the Big Four ecosystems continue to attract the majority of institutional capital, secondary hubs "
            "across Kigali, Dakar, and Accra are rapidly closing the infrastructure and policy gap—proving that Africa's "
            "digital transformation is genuinely continent-wide."
        ),
        "items": _make_ten_items(
            [
                (10, "Abidjan, Côte d'Ivoire", "Francophone West Africa's Rising Fintech Gateway", "Abidjan combines deep regional commerce with a fast-expanding mobile payments and agritech scene serving the WAEMU market.", ["Gateway to 8-nation WAEMU currency zone", "Rapid mobile money interoperability", "Growing francophone VC syndicates"], {"Ecosystem Focus": "Fintech & Agritech", "Region": "West Africa"}, "GSMA Sub-Saharan Africa Report", "https://www.gsma.com/", "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=900&q=80"),
                (9, "Kampala, Uganda", "East Africa's Resilient Builder Community", "Kampala's founders excel in off-grid solar, mobility, and SME software tailored to high-growth East African markets.", ["Strong university engineering pipeline", "Active mobility and clean-energy startups", "Vibrant local innovation spaces"], {"Ecosystem Focus": "Mobility & CleanTech", "Region": "East Africa"}, "Startup Genome Global Report", "https://startupgenome.com/", "https://images.unsplash.com/photo-1519389950473-47ba0277781c?auto=format&fit=crop&w=900&q=80"),
                (8, "Casablanca, Morocco", "North Africa's Enterprise & Deep-Tech Corridor", "Anchored by Casablanca Finance City and strong engineering universities, Morocco's commercial capital links Africa with Europe.", ["Proximity to European enterprise clients", "Expanding AI and industrial SaaS startups", "Dedicated financial hub incentives"], {"Ecosystem Focus": "Enterprise SaaS & AI", "Region": "North Africa"}, "Partech Africa Tech VC Report", "https://partech.com/", "https://images.unsplash.com/photo-1497366216548-37526070297c?auto=format&fit=crop&w=900&q=80"),
                (7, "Tunis, Tunisia", "AI Talent & Startup Act Pioneer", "Tunisia's landmark Startup Act set a policy benchmark across the continent, fostering world-class AI and software engineering teams.", ["First African nation to pass a Startup Act", "High STEM graduate ratio", "Globally competitive AI research startups"], {"Ecosystem Focus": "AI & Deep Tech", "Region": "North Africa"}, "Startup Tunisia Portal", "https://startup.gov.tn/", "https://images.unsplash.com/photo-1504384308090-c894fdcc538d?auto=format&fit=crop&w=900&q=80"),
                (6, "Dakar, Senegal", "Francophone Innovation & Digital Public Infrastructure", "Dakar has emerged as a magnet for francophone founders, combining mobile fintech success with bold digital public infrastructure.", ["Home to major francophone fintech unicorns", "Dedicated Diamniadio technology park", "Strategic Atlantic subsea cable landings"], {"Ecosystem Focus": "Fintech & GovTech", "Region": "West Africa"}, "World Bank Digital Africa", "https://www.worldbank.org/", "https://images.unsplash.com/photo-1531482615713-2afd69097998?auto=format&fit=crop&w=900&q=80"),
                (5, "Accra, Ghana", "West Africa's International Tech Landing Pad", "Accra attracts global tech giants and diaspora founders alike, anchored by AI research labs and cross-border payments startups.", ["Hosts major global AI research centers", "High ease of regional market entry", "Strong diaspora founder network"], {"Ecosystem Focus": "AI Research & Payments", "Region": "West Africa"}, "Ghana Digital Economy Report", "https://www.worldbank.org/", "https://images.unsplash.com/photo-1522071820081-009f0129c71c?auto=format&fit=crop&w=900&q=80"),
                (4, "Kigali, Rwanda", "Africa's Smart City & Policy Testbed", "Kigali Innovation City and progressive drone, health, and fintech regulation make Rwanda a premier testbed for emerging technologies.", ["Pioneering drone medical delivery regulations", "Kigali Innovation City flagship campus", "High-speed fiber across urban districts"], {"Ecosystem Focus": "DroneTech & HealthTech", "Region": "East Africa"}, "Rwanda Development Board", "https://rdb.rw/", "https://images.unsplash.com/photo-1480714378408-67cf0d13bc1b?auto=format&fit=crop&w=900&q=80"),
                (3, "Cape Town, South Africa", "Africa's Deep-Tech & Venture Capital Powerhouse", "Combining mature capital markets with world-class universities, Cape Town leads in SaaS, e-commerce, and biotech.", ["Deep local institutional VC ecosystem", "Global B2B SaaS export track record", "Top-ranked research universities"], {"Ecosystem Focus": "B2B SaaS & BioTech", "Region": "Southern Africa"}, "SAVCA Venture Capital Survey", "https://savca.co.za/", "https://images.unsplash.com/photo-1580060839134-75a5edca2e99?auto=format&fit=crop&w=900&q=80"),
                (2, "Nairobi, Kenya", "The Iconic Silicon Savannah", "Nairobi pioneered global mobile money and now leads Africa in climate tech, agritech, and pan-African software engineering.", ["Birthplace of global mobile-money innovation", "Continental leader in climate-tech capital", "Major regional offices for global tech firms"], {"Ecosystem Focus": "ClimateTech & Mobile Money", "Region": "East Africa"}, "Africa: The Big Deal Tracker", "https://thebigdeal.substack.com/", "https://images.unsplash.com/photo-1542744173-8e7e53415bb0?auto=format&fit=crop&w=900&q=80"),
                (1, "Lagos, Nigeria", "Africa's Unrivaled Fintech & Startup Capital", "Home to multiple billion-dollar unicorns, Lagos powers Africa's largest startup economy with relentless founder ambition and massive market scale.", ["Home to the majority of Africa's unicorns", "Vibrant Yaba & Victoria Island tech corridors", "Continental leader in fintech transaction volume"], {"Ecosystem Focus": "Fintech, Commerce & AI", "Region": "West Africa"}, "StartupBlink Global Index", "https://www.startupblink.com/", "https://images.unsplash.com/photo-1618828665011-0abd973f7bb8?auto=format&fit=crop&w=900&q=80"),
            ],
            "https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?auto=format&fit=crop&w=900&q=80",
        ),
    },
    {
        "title": "Top 10 Nigerian Innovations Transforming Everyday Life in 2026",
        "slug": "top-10-nigerian-innovations-transforming-everyday-life",
        "subtitle": "From instant interbank transfers to solar mini-grids and creator commerce, Nigerian builders are solving real-world challenges at scale.",
        "category_slug": "nigeria",
        "subcategory": "Tech & Startups",
        "article_type": Article.TYPE_TOP_10,
        "author_email": "chidi.nwosu@tenups.com",
        "featured_image": "https://images.unsplash.com/photo-1618828665011-0abd973f7bb8?auto=format&fit=crop&w=1400&q=80",
        "featured_image_alt": "Lagos cityscape representing Nigerian innovation",
        "featured_image_credit": "Photo via Unsplash (Licensed Editorial Demo)",
        "is_featured": False,
        "is_editors_pick": True,
        "is_trending": True,
        "views": 41250,
        "likes": 1290,
        "shares": 740,
        "reading_time": 8,
        "tags": ["Nigeria", "Innovation", "Fintech", "Energy", "Lagos"],
        "ranking_criteria": "Evaluated on nationwide adoption, measurable impact on households and SMEs, reliability, and exportability across Africa (Demonstration Dataset).",
        "introduction": (
            "Necessity has long driven world-class engineering in Nigeria. Today, homegrown infrastructure in real-time "
            "payments, decentralized energy, agritech logistics, and digital health is reshaping how over 200 million "
            "people work, pay, and connect."
        ),
        "conclusion": (
            "Nigeria's most durable innovations are built for high-volume, mobile-first realities—and increasingly "
            "serve as blueprints for emerging markets worldwide."
        ),
        "items": _make_ten_items(
            [
                (10, "Digital Cooperative & Thrift Apps", "Modernizing Ajo and Esusu Savings", "Automated group savings platforms bring transparency, interest yields, and goal tracking to centuries-old community saving traditions.", ["Automated recurring contributions", "Transparent payout schedules", "Millions of young savers onboarded"], {"Category": "Personal Finance", "Impact": "High"}, "EFInA Access to Finance Report", "https://efina.org.ng/", ""),
                (9, "Cold-Chain Agritech Hubs", "Slashing Post-Harvest Food Loss", "Solar-powered cold storage stations near rural markets extend produce shelf life from two days to over three weeks.", ["Off-grid solar refrigeration", "Pay-as-you-store pricing for farmers", "Boosts smallholder farmer income"], {"Category": "Agritech", "Impact": "Food Security"}, "FAO Nigeria Brief", "https://www.fao.org/", ""),
                (8, "Telemedicine & On-Demand Diagnostics", "Healthcare in Every Smartphone", "Digital health networks connect patients across Nigerian states with licensed doctors, lab pickups, and verified pharmacies.", ["24/7 doctor consultations", "Medication authenticity checks", "Micro-health insurance bundles"], {"Category": "HealthTech", "Impact": "Access to Care"}, "WHO Digital Health Atlas", "https://www.who.int/", ""),
                (7, "Creator Economy Payment Platforms", "Monetizing Nigerian Digital Talent", "Local checkout tools allow Nigerian writers, designers, educators, and musicians to sell globally in NGN, USD, GBP, and EUR.", ["Multi-currency checkout", "Instant local bank settlement", "Supports courses, tickets & downloads"], {"Category": "Creator Tech", "Impact": "Youth Employment"}, "TechCabal State of Tech", "https://techcabal.com/", ""),
                (6, "EdTech Exam Prep & Coding Academies", "Upskilling Africa's Largest Youth Population", "Interactive JAMB/WAEC prep apps and intensive software bootcamps are expanding access to global remote careers.", ["Offline-friendly lesson modules", "Employer-aligned tech tracks", "Nationwide mobile reach"], {"Category": "EdTech", "Impact": "Skills Growth"}, "UNESCO Education Data", "https://www.unesco.org/", ""),
                (5, "Last-Mile E-Commerce & Mobility Logistics", "Connecting Markets Across Dense Cities", "Smart dispatch platforms coordinate bikes, vans, and neighborhood pickup points to power social commerce.", ["Real-time rider tracking", "Cash-on-delivery reconciliation", "Powers Instagram & WhatsApp merchants"], {"Category": "Logistics", "Impact": "SME Growth"}, "Nigerian Postal & Logistics Review", "https://nitda.gov.ng/", ""),
                (4, "Agent Banking & POS Networks", "Financial Inclusion on Every Street Corner", "Hundreds of thousands of human-assisted POS terminals have brought banking services to peri-urban and rural communities.", ["Cash-in and cash-out nationwide", "Bill payments and micro-transfers", "Major job creator for small agents"], {"Category": "Financial Inclusion", "Impact": "Nationwide"}, "Central Bank of Nigeria Reports", "https://www.cbn.gov.ng/", ""),
                (3, "Solar Mini-Grids & Pay-As-You-Go Power", "Reliable Clean Energy for Homes & SMEs", "Modular solar-plus-battery systems are replacing noisy generators across markets, clinics, and estates.", ["Clean 24/7 commercial electricity", "Flexible monthly financing", "Lower lifetime cost than petrol"], {"Category": "Clean Energy", "Impact": "Productivity"}, "Rural Electrification Agency", "https://rea.gov.ng/", ""),
                (2, "Cross-Border Remittance & Multi-Currency Wallets", "Seamless Global Transfers for Diaspora & Freelancers", "Modern fintech wallets dramatically cut remittance fees and give remote workers instant virtual accounts.", ["Fast USD/GBP/EUR settlements", "Transparent FX rates", "Empowers global freelancers"], {"Category": "Cross-Border Fintech", "Impact": "Global Connectivity"}, "World Bank Remittance Tracker", "https://remittanceprices.worldbank.org/", ""),
                (1, "Real-Time Instant Bank Transfers (NIP Infrastructure)", "One of the World's Fastest Payment Rails", "Nigeria's real-time account-to-account payment network processes billions of instant transfers annually, outpacing many legacy Western systems.", ["Sub-second interbank settlement", "Adopted by street vendors and enterprises alike", "Global benchmark for instant payments"], {"Category": "Payment Rails", "Impact": "Transformative"}, "NIBSS Industry Statistics", "https://nibss-plc.com.ng/", ""),
            ],
            "https://images.unsplash.com/photo-1618828665011-0abd973f7bb8?auto=format&fit=crop&w=900&q=80",
        ),
    },
    {
        "title": "Top 10 Most Influential Artificial Intelligence Breakthroughs of the Decade",
        "slug": "top-10-most-influential-ai-breakthroughs-of-the-decade",
        "subtitle": "From the Transformer architecture to multimodal reasoning and protein folding, these breakthroughs reshaped science and industry.",
        "category_slug": "technology",
        "subcategory": "Artificial Intelligence",
        "article_type": Article.TYPE_TOP_10,
        "author_email": "david.mensah@tenups.com",
        "featured_image": "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1400&q=80",
        "featured_image_alt": "Abstract visualization of artificial intelligence neural networks",
        "featured_image_credit": "Photo via Unsplash (Licensed Editorial Demo)",
        "is_featured": False,
        "is_editors_pick": True,
        "is_trending": True,
        "views": 39400,
        "likes": 1150,
        "shares": 590,
        "reading_time": 10,
        "tags": ["AI", "Technology", "Science", "Innovation"],
        "ranking_criteria": "Ranked by scientific originality, real-world adoption across industries, and downstream impact on global research (Demonstration Dataset).",
        "introduction": (
            "Over the past decade, artificial intelligence moved from narrow pattern recognition into general-purpose "
            "reasoning, scientific discovery, and multimodal creativity. Here are ten milestones that defined the era."
        ),
        "conclusion": (
            "As open-weight models and efficient inference hardware bring frontier AI to laptops and smartphones, "
            "the next decade will focus on reliability, grounding, and broad global access."
        ),
        "items": _make_ten_items(
            [
                (10, "On-Device Quantized LLMs", "Frontier Intelligence Without the Cloud", "4-bit and 8-bit quantization enabled capable models to run locally on laptops and mobile phones with privacy.", ["Runs offline on consumer hardware", "Dramatically reduces inference cost", "Enables local privacy-first workflows"], {"Domain": "Edge AI", "Status": "Mainstream"}, "arXiv Machine Learning", "https://arxiv.org/", ""),
                (9, "AI Weather & Climate Forecasting", "Faster, Sharper Atmospheric Prediction", "Graph neural networks and diffusion models now predict global weather patterns in minutes at a fraction of supercomputer cost.", ["10x+ faster forecast generation", "Improved cyclone trajectory tracking", "Vital for agriculture & disaster prep"], {"Domain": "Climate Science", "Status": "Operational"}, "Nature Journal", "https://www.nature.com/", ""),
                (8, "Autonomous Coding & Software Agents", "From Autocomplete to Full-Stack Collaboration", "AI coding systems evolved from single-line suggestions into reasoning collaborators that plan, test, and debug entire codebases.", ["Accelerates software engineering cycles", "Automated test generation", "Multi-file architectural reasoning"], {"Domain": "Software Engineering", "Status": "Rapid Adoption"}, "IEEE Software", "https://www.ieee.org/", ""),
                (7, "Open-Weight Foundation Models", "Democratizing Frontier AI Globally", "Open-weight releases allowed universities, startups, and African AI researchers to fine-tune local-language models affordably.", ["Enables low-resource language AI", "Self-hostable with Ollama & vLLM", "Spurs transparent safety research"], {"Domain": "Open Source", "Status": "Thriving"}, "Hugging Face Hub", "https://huggingface.co/", ""),
                (6, "Real-Time Multilingual Speech Translation", "Breaking Down Global Language Barriers", "Neural speech models preserve speaker tone while translating conversations across dozens of languages with low latency.", ["Supports under-represented languages", "Real-time voice-to-voice pipelines", "Transforms global education & trade"], {"Domain": "Speech AI", "Status": "Expanding"}, "ACL Anthology", "https://aclanthology.org/", ""),
                (5, "Diffusion Models for Visual & Video Synthesis", "A New Canvas for Creative Media", "Denoising diffusion models unlocked photorealistic imagery, architectural visualization, and controllable short-form video.", ["High-fidelity visual generation", "Used in film, design & education", "Spurred digital provenance standards"], {"Domain": "Generative Media", "Status": "Widespread"}, "CVPR Proceedings", "https://cvpr.thecvf.com/", ""),
                (4, "Retrieval-Augmented Generation (RAG)", "Grounding AI in Verified Knowledge", "RAG pairs language models with live search and vetted databases, sharply reducing hallucinations in enterprise and journalism.", ["Cites verifiable primary sources", "Keeps knowledge up to date", "Essential for editorial accuracy"], {"Domain": "Applied AI", "Status": "Industry Standard"}, "NeurIPS Papers", "https://neurips.cc/", ""),
                (3, "Multimodal Reasoning Models", "Unified Understanding of Text, Vision, Audio & Code", "Native multimodal models seamlessly analyze charts, video feeds, documents, and code in a single context window.", ["Unified cross-modal perception", "Long-context document synthesis", "Powers visual accessibility tools"], {"Domain": "Multimodal AI", "Status": "Frontier"}, "Google DeepMind Research", "https://deepmind.google/", ""),
                (2, "AlphaFold & AI Structural Biology", "Solving a 50-Year Grand Challenge", "Predicting 3D protein structures with atomic accuracy accelerated drug discovery, enzyme design, and disease research worldwide.", ["Mapped 200M+ protein structures", "Freely available to global scientists", "Nobel-recognized scientific milestone"], {"Domain": "Biology & Medicine", "Status": "Historic"}, "AlphaFold Protein Database", "https://alphafold.ebi.ac.uk/", ""),
                (1, "The Transformer Architecture", "The Foundation of Modern AI", "Self-attention replaced sequential recurrence, enabling massive parallel training and catalyzing the entire generative AI revolution.", ["Introduced in 'Attention Is All You Need'", "Scales smoothly with compute & data", "Underpins virtually every modern LLM"], {"Domain": "Deep Learning Core", "Status": "Foundational"}, "arXiv:1706.03762", "https://arxiv.org/abs/1706.03762", ""),
            ],
            "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=900&q=80",
        ),
    },
    {
        "title": "Top 10 Most Livable & Dynamic Global Cities to Watch",
        "slug": "top-10-most-livable-and-dynamic-global-cities-to-watch",
        "subtitle": "Where urban sustainability, transit innovation, cultural energy, and economic opportunity converge across five continents.",
        "category_slug": "world",
        "subcategory": "Global Cities",
        "article_type": Article.TYPE_TOP_10,
        "author_email": "amara.okafor@tenups.com",
        "featured_image": "https://images.unsplash.com/photo-1477959858617-67f85cf4f1df?auto=format&fit=crop&w=1400&q=80",
        "featured_image_alt": "Panoramic illuminated global city skyline at dusk",
        "featured_image_credit": "Photo via Unsplash (Licensed Editorial Demo)",
        "is_featured": False,
        "is_editors_pick": False,
        "is_trending": True,
        "views": 33100,
        "likes": 890,
        "shares": 410,
        "reading_time": 8,
        "tags": ["World", "Cities", "Travel", "Global"],
        "ranking_criteria": "Composite editorial index balancing public transit, green space, innovation dynamism, cultural life, and international connectivity (Demonstration Dataset).",
        "introduction": (
            "Great cities are living laboratories of design, culture, and resilience. In this global Top 10 showcase, "
            "we explore ten urban centers blending livability with unmistakable momentum."
        ),
        "conclusion": (
            "The cities thriving today are those investing simultaneously in clean mobility, affordable public spaces, "
            "and open creative economies."
        ),
        "items": _make_ten_items(
            [
                (10, "Kigali, Rwanda", "Africa's Cleanest Smart-City Benchmark", "Renowned for spotless avenues, green urban planning, and car-free Sundays, Kigali sets a rising standard.", ["Monthly community clean-up culture", "Car-free wellness days", "Fast-growing conference hub"], {"Continent": "Africa"}, "UN-Habitat", "https://unhabitat.org/", ""),
                (9, "Lisbon, Portugal", "Atlantic Creativity & Remote-Work Magnet", "Historic tiled neighborhoods meet a vibrant startup and green-transit renaissance along the Tagus River.", ["Walkable historic quarters", "Major international tech summits", "Strong renewable electricity share"], {"Continent": "Europe"}, "OECD Urban Data", "https://www.oecd.org/", ""),
                (8, "Toronto, Canada", "One of the World's Most Multicultural Metropolises", "Over half of Toronto's residents were born outside Canada, fueling unmatched culinary diversity and AI leadership.", ["200+ spoken languages", "Leading North American AI hub", "Extensive waterfront trail system"], {"Continent": "North America"}, "Statistics Canada", "https://www.statcan.gc.ca/", ""),
                (7, "Melbourne, Australia", "Culture, Coffee & Walkable Design", "Iconic laneways, world-class tram networks, and major sporting events keep Melbourne perennially admired.", ["World's largest urban tram network", "Renowned arts & sports calendar", "Lush inner-city parklands"], {"Continent": "Oceania"}, "EIU Global Liveability", "https://www.eiu.com/", ""),
                (6, "Seoul, South Korea", "Hyper-Connected Megacity & Cultural Powerhouse", "From ultra-fast transit and smart parks to global pop culture, Seoul pairs efficiency with vibrant nightlife.", ["Cheonggyecheon urban stream restoration", "World-leading broadband speed", "24/7 safe public transit"], {"Continent": "Asia"}, "Seoul Metropolitan Data", "https://english.seoul.go.kr/", ""),
                (5, "Zurich, Switzerland", "Precision Transit & Alpine Clarity", "Crystal-clear lakes, punctual rail, and leading research institutes make Zurich an emblem of urban calm.", ["Direct rail links across Europe", "ETH Zurich global science hub", "Swimmable city rivers"], {"Continent": "Europe"}, "Mercer Quality of Living", "https://www.mercer.com/", ""),
                (4, "Copenhagen, Denmark", "The Global Capital of Cycling & Green Architecture", "Over half of commuters travel by bike in a harbor city pioneering climate-neutral urban heating.", ["Dedicated elevated cycle superhighways", "Swimmable harbor baths", "Award-winning Nordic architecture"], {"Continent": "Europe"}, "C40 Cities Network", "https://www.c40.org/", ""),
                (3, "Singapore", "The Garden City of Vertical Sustainability", "Biophilic skyscrapers, efficient rail, and world-class port logistics make Singapore a model of density done right.", ["Nearly 50% green cover", "Seamless integrated transit", "Global aviation & trade nexus"], {"Continent": "Asia"}, "Urban Redevelopment Authority", "https://www.ura.gov.sg/", ""),
                (2, "Vienna, Austria", "Timeless Architecture Meets Social Housing Innovation", "Vienna pairs imperial cultural heritage with affordable public housing and one of Europe's best metro systems.", ["High share of affordable municipal housing", "Rich classical & modern arts", "Extensive green belt"], {"Continent": "Europe"}, "EIU Global Liveability", "https://www.eiu.com/", ""),
                (1, "Tokyo, Japan", "Unmatched Scale, Safety & Culinary Mastery", "Despite being the world's largest metro area, Tokyo delivers serene neighborhood streets, punctual rail, and endless discovery.", ["World's most extensive rail network", "More Michelin-starred eateries than any city", "Remarkable cleanliness and public safety"], {"Continent": "Asia"}, "Global Power City Index", "https://mori-m-foundation.or.jp/", ""),
            ],
            "https://images.unsplash.com/photo-1477959858617-67f85cf4f1df?auto=format&fit=crop&w=900&q=80",
        ),
    },
    {
        "title": "Top 10 Business Models Driving High-Growth Companies in Emerging Markets",
        "slug": "top-10-business-models-driving-high-growth-companies",
        "subtitle": "How visionary founders across Africa, Asia, and Latin America are turning structural bottlenecks into scalable enterprises.",
        "category_slug": "business",
        "subcategory": "Entrepreneurs",
        "article_type": Article.TYPE_TOP_10,
        "author_email": "chidi.nwosu@tenups.com",
        "featured_image": "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=1400&q=80",
        "featured_image_alt": "Modern glass business skyscrapers",
        "featured_image_credit": "Photo via Unsplash (Licensed Editorial Demo)",
        "is_featured": False,
        "is_editors_pick": False,
        "is_trending": False,
        "views": 24800,
        "likes": 620,
        "shares": 310,
        "reading_time": 7,
        "tags": ["Business", "Entrepreneurs", "Africa", "Finance"],
        "ranking_criteria": "Assessed on unit economics, capital efficiency, customer retention, and cross-border scalability (Demonstration Dataset).",
        "introduction": (
            "Building enduring companies in emerging markets requires more than copying Silicon Valley playbooks. "
            "These ten business models consistently unlock durable revenue and resilient growth."
        ),
        "conclusion": (
            "Across Lagos, Jakarta, São Paulo, and Bangalore, winning businesses combine digital distribution with "
            "trusted physical execution."
        ),
        "items": _make_ten_items(
            [
                (i, f"Business Model #{11 - i}: " + name, sub, desc, [f"Strong fit for high-growth markets", f"Proven unit economics at scale"], {"Scalability": "High"}, "IFC Emerging Markets", "https://www.ifc.org/", "")
                for i, (name, sub, desc) in zip(
                    range(10, 0, -1),
                    [
                        ("Fractional Asset Ownership", "Making real estate & solar investable", "Micro-investing platforms lower entry barriers so everyday savers can co-own income-generating assets."),
                        ("Social Commerce Enablement", "Turning chat apps into storefronts", "Tools that automate catalog, checkout, and delivery inside WhatsApp and Instagram power millions of micro-merchants."),
                        ("Pay-As-You-Go Hardware", "Asset financing via mobile money", "IoT-enabled solar kits, smartphones, and electric motorbikes become affordable through daily micro-payments."),
                        ("Vertical B2B Marketplaces", "Digitizing informal retail supply chains", "Aggregating inventory for neighborhood kiosks cuts stockouts and unlocks embedded working-capital credit."),
                        ("Embedded Finance & APIs", "Banking inside everyday software", "Logistics, payroll, and school-management platforms embed payments and credit directly into workflows."),
                        ("Cross-Border Talent Networks", "Connecting emerging talent with global demand", "Vetted remote engineering, design, and operations platforms export services and earn hard currency."),
                        ("Asset-Light Logistics Aggregation", "Orchestrating fragmented fleets", "Cloud dispatch systems match shippers with independent truckers and riders without owning heavy fleets."),
                        ("Micro-SaaS for Local SMEs", "Affordable cloud bookkeeping & inventory", "Mobile-first subscription tools replace paper ledgers for salons, pharmacies, and restaurants."),
                        ("Creator & Knowledge Subscriptions", "Direct-to-fan digital media", "Paid communities, newsletters, and niche academies monetize trusted expertise directly."),
                        ("Digital Payment Infrastructure", "The rails beneath modern commerce", "Interoperable checkout gateways, instant settlement APIs, and merchant POS networks sit at the heart of digital GDP."),
                    ],
                )
            ],
            "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=900&q=80",
        ),
    },
    {
        "title": "Top 10 Afrobeats & African Music Milestones That Conquered the Global Stage",
        "slug": "top-10-afrobeats-african-music-milestones-global-stage",
        "subtitle": "From sold-out London stadiums to historic Grammy categories, African sound has become a permanent pillar of world pop culture.",
        "category_slug": "entertainment",
        "subcategory": "Afrobeats & Music",
        "article_type": Article.TYPE_TOP_10,
        "author_email": "zainab.bello@tenups.com",
        "featured_image": "https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3?auto=format&fit=crop&w=1400&q=80",
        "featured_image_alt": "Packed global music concert arena with dramatic stage lighting",
        "featured_image_credit": "Photo via Unsplash (Licensed Editorial Demo)",
        "is_featured": False,
        "is_editors_pick": True,
        "is_trending": True,
        "views": 37600,
        "likes": 1580,
        "shares": 920,
        "reading_time": 7,
        "tags": ["Entertainment", "Afrobeats", "Nigeria", "Africa", "Music"],
        "ranking_criteria": "Selected for cultural impact, global chart milestones, touring breakthroughs, and long-term influence on international music (Demonstration Dataset).",
        "introduction": (
            "Few cultural exports of the 21st century match the global ascent of Afrobeats and Amapiano. Born in Lagos, "
            "Accra, and Johannesburg, these rhythms now anchor world charts and stadium tours."
        ),
        "conclusion": (
            "With independent labels, global touring infrastructure, and next-generation producers rising across Africa, "
            "the continent's sonic influence is only beginning."
        ),
        "items": _make_ten_items(
            [
                (i, title, sub, desc, ["Landmark cultural breakthrough", "Expanded global African music audience"], {"Era": "Modern Global Wave"}, "IFPI Global Music Report", "https://www.ifpi.org/", "")
                for i, (title, sub, desc) in zip(
                    range(10, 0, -1),
                    [
                        ("African Film & Soundtrack Crossovers", "Nollywood & Hollywood sonic bridges", "African composers and vocalists increasingly shape blockbuster soundtracks worldwide."),
                        ("Tiny Desk & Live Acoustic Showcases", "Raw musicianship wins critics", "Intimate live band performances showcased the deep instrumentation behind modern Afrobeats."),
                        ("Amapiano's Global Dancefloor Takeover", "South Africa's log-drum revolution", "Born in Gauteng townships, Amapiano's hypnotic basslines transformed clubs from London to Tokyo."),
                        ("Global Festival Headliners", "Coachella, Glastonbury & Afro Nation", "African headliners turned major global festivals into celebrations of pan-African sound."),
                        ("Cross-Continental Super-Collaborations", "Lagos meets London, Kingston & Atlanta", "Seamless collaborations blended Afrobeats with R&B, dancehall, and hip-hop without diluting its roots."),
                        ("Billion-Stream Catalogs", "Streaming era endurance", "African hit records crossed the billion-stream threshold across Spotify, Apple Music, and YouTube."),
                        ("Creation of the Best African Music Performance Grammy", "Institutional recognition at the highest level", "The Recording Academy established a dedicated category celebrating Africa's diverse genres."),
                        ("Billboard Afrobeats Chart Launch", "Dedicated global chart visibility", "Billboard introduced an official U.S. Afrobeats Songs chart, cementing mainstream commercial stature."),
                        ("Historic European & US Arena Runs", "O2 Arena & Madison Square Garden sellouts", "Back-to-back sold-out iconic arenas proved massive global ticket-buying power."),
                        ("Sold-Out Stadium Headline Shows", "60,000+ fans singing in unison", "Headlining major European and international football stadiums marked Afrobeats' arrival as a top-tier global force."),
                    ],
                )
            ],
            "https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3?auto=format&fit=crop&w=900&q=80",
        ),
    },
    {
        "title": "Top 10 Greatest Football Rivalries on Planet Earth",
        "slug": "top-10-greatest-football-rivalries-on-planet-earth",
        "subtitle": "Passion, history, and unforgettable atmospheres — from Cairo and Lagos to Buenos Aires and Madrid.",
        "category_slug": "sports",
        "subcategory": "Football",
        "article_type": Article.TYPE_TOP_10,
        "author_email": "david.mensah@tenups.com",
        "featured_image": "https://images.unsplash.com/photo-1574629810360-7efbbe195018?auto=format&fit=crop&w=1400&q=80",
        "featured_image_alt": "Football stadium pitch under floodlights",
        "featured_image_credit": "Photo via Unsplash (Licensed Editorial Demo)",
        "is_featured": False,
        "is_editors_pick": False,
        "is_trending": True,
        "views": 31800,
        "likes": 1040,
        "shares": 530,
        "reading_time": 8,
        "tags": ["Sports", "Football", "World", "Africa"],
        "ranking_criteria": "Ranked on historical intensity, stadium atmosphere, global viewership, and cultural significance (Demonstration Dataset).",
        "introduction": (
            "Football rivalries transcend 90 minutes on the pitch. They embody regional identity, multi-generational pride, "
            "and some of the loudest atmospheres in world sport."
        ),
        "conclusion": (
            "Whether played in Buenos Aires, Cairo, Madrid, or across West Africa, these fixtures remind us why football "
            "remains the world's shared language."
        ),
        "items": _make_ten_items(
            [
                (i, title, sub, desc, ["Iconic matchday atmosphere", "Decades of competitive history"], {"Sport": "Football"}, "FIFA Archives", "https://www.fifa.com/", "")
                for i, (title, sub, desc) in zip(
                    range(10, 0, -1),
                    [
                        ("Soweto Derby (Kaizer Chiefs vs Orlando Pirates)", "South Africa's flagship clash", "Over 90,000 fans pack FNB Stadium in Johannesburg for one of Africa's most colorful spectacles."),
                        ("Nigeria vs Ghana (The Jollof Derby)", "West Africa's fiercest international rivalry", "Every friendly and qualifier carries continental bragging rights across football, music, and culture."),
                        ("Intercontinental Derby (Galatasaray vs Fenerbahçe)", "Two continents, one city", "Dividing Istanbul across the Bosphorus, this derby is famed for deafening noise and choreographed displays."),
                        ("Derby della Madonnina (AC Milan vs Inter Milan)", "Two European giants sharing one cathedral", "San Siro hosts an unmatched blend of tactical drama and historic Italian football elegance."),
                        ("Old Firm (Celtic vs Rangers)", "Glasgow's century-old duel", "Deep cultural roots and relentless intensity make Glasgow's derby legendary."),
                        ("North West Derby (Liverpool vs Manchester United)", "England's most decorated clubs collide", "Two titans of English and European football battle for supremacy and legacy."),
                        ("Cairo Derby (Al Ahly vs Zamalek)", "Africa's most intense club rivalry", "Egyptian football's two superpowers bring Cairo to a standstill with unmatched continental pedigree."),
                        ("Brazil vs Argentina (Superclásico de las Américas)", "South American international royalty", "World Cup legends and dazzling skill define international football's premier fixture."),
                        ("El Clásico (Real Madrid vs FC Barcelona)", "The most-watched club match on Earth", "Hundreds of millions tune in worldwide whenever Spain's two football superpowers meet."),
                        ("Superclásico (Boca Juniors vs River Plate)", "Buenos Aires erupts in blue, gold, red, and white", "Unrivaled stadium passion at La Bombonera and El Monumental crowns football's ultimate derby."),
                    ],
                )
            ],
            "https://images.unsplash.com/photo-1574629810360-7efbbe195018?auto=format&fit=crop&w=900&q=80",
        ),
    },
    {
        "title": "Top 10 Space Exploration Missions Redefining Our Understanding of the Universe",
        "slug": "top-10-space-exploration-missions-redefining-the-universe",
        "subtitle": "Deep-space telescopes, lunar return programs, and asteroid sample missions opening a new golden age of discovery.",
        "category_slug": "science",
        "subcategory": "Space Exploration",
        "article_type": Article.TYPE_TOP_10,
        "author_email": "amara.okafor@tenups.com",
        "featured_image": "https://images.unsplash.com/photo-1446776811953-b23d57bd21aa?auto=format&fit=crop&w=1400&q=80",
        "featured_image_alt": "Earth horizon viewed from orbit in deep space",
        "featured_image_credit": "Photo via Unsplash (Licensed Editorial Demo)",
        "is_featured": False,
        "is_editors_pick": False,
        "is_trending": False,
        "views": 21900,
        "likes": 780,
        "shares": 340,
        "reading_time": 8,
        "tags": ["Science", "Space", "Discovery"],
        "ranking_criteria": "Evaluated on scientific breakthroughs, engineering difficulty, and long-term value to planetary science (Demonstration Dataset).",
        "introduction": (
            "Humanity's robotic and crewed explorers are peering further back in cosmic time and venturing deeper into "
            "our solar system than ever before."
        ),
        "conclusion": (
            "From peering into the first galaxies to mapping icy moons for signs of habitability, modern space science "
            "is answering humanity's oldest questions."
        ),
        "items": _make_ten_items(
            [
                (i, title, sub, desc, ["International scientific collaboration", "Open public science archives"], {"Field": "Astrophysics & Planetary Science"}, "NASA / ESA Mission Archives", "https://www.nasa.gov/", "")
                for i, (title, sub, desc) in zip(
                    range(10, 0, -1),
                    [
                        ("African Space Agency & Earth-Observation Satellites", "Building continental orbital capacity", "Earth-observation satellites support agriculture, climate monitoring, and disaster resilience across Africa."),
                        ("Chandrayaan Lunar South Pole Exploration", "Historic precision landing near lunar water ice", "India's lunar program demonstrated frugal, high-precision engineering at the Moon's south polar region."),
                        ("OSIRIS-REx Asteroid Sample Return", "Bringing pristine early-solar-system dust home", "Returning material from asteroid Bennu revealed building blocks of chemistry from 4.5 billion years ago."),
                        ("Euclid Dark Universe Telescope", "Mapping invisible dark matter & dark energy", "ESA's wide-field space observatory is charting billions of galaxies to decode cosmic expansion."),
                        ("Parker Solar Probe", "Touching the Sun's corona", "The fastest human-made object ever built dives through solar plasma to decode space weather."),
                        ("Europa Clipper Mission", "Investigating Jupiter's subsurface ocean moon", "Designed to study Europa's icy shell and salty ocean for ingredients that could support life."),
                        ("Mars Perseverance & Ingenuity", "Ancient delta science and powered flight on Mars", "Collecting core samples in Jezero Crater while proving rotorcraft can fly in Martian air."),
                        ("Artemis Lunar Return Architecture", "Sustained human presence on the Moon", "Preparing international crews to establish a long-term lunar base and test Mars technologies."),
                        ("Voyager 1 & 2 Interstellar Mission", "Humanity's farthest ambassadors", "Nearly five decades after launch, both probes still transmit measurements from beyond the heliosphere."),
                        ("James Webb Space Telescope (JWST)", "Unveiling the dawn of galaxies and exoplanet atmospheres", "Infrared imaging from a million miles away has transformed astrophysics almost overnight."),
                    ],
                )
            ],
            "https://images.unsplash.com/photo-1446776811953-b23d57bd21aa?auto=format&fit=crop&w=900&q=80",
        ),
    },
    {
        "title": "Top 10 Ancient African Kingdoms & Empires That Shaped World History",
        "slug": "top-10-ancient-african-kingdoms-and-empires",
        "subtitle": "Centers of trade, bronze artistry, diplomacy, and scholarship that flourished for centuries across Africa.",
        "category_slug": "history",
        "subcategory": "African Empires",
        "article_type": Article.TYPE_TOP_10,
        "author_email": "zainab.bello@tenups.com",
        "featured_image": "https://images.unsplash.com/photo-1539650116574-8efeb43e2750?auto=format&fit=crop&w=1400&q=80",
        "featured_image_alt": "Ancient stone architecture illuminated by warm sunlight",
        "featured_image_credit": "Photo via Unsplash (Licensed Editorial Demo)",
        "is_featured": False,
        "is_editors_pick": True,
        "is_trending": False,
        "views": 29450,
        "likes": 1120,
        "shares": 610,
        "reading_time": 9,
        "tags": ["History", "Africa", "Nigeria", "Civilizations"],
        "ranking_criteria": "Ranked on longevity, architectural and artistic legacy, trade networks, and preserved historical scholarship (Demonstration Dataset).",
        "introduction": (
            "Long before modern borders existed, powerful African kingdoms pioneered metallurgy, trans-continental commerce, "
            "monumental stone architecture, and renowned centers of learning."
        ),
        "conclusion": (
            "Rediscovering these civilizations enriches our understanding of global history—from the bronzes of Benin "
            "and Ife to the libraries of Timbuktu."
        ),
        "items": _make_ten_items(
            [
                (i, title, sub, desc, ["Enduring archaeological & cultural legacy", "Major regional trade power"], {"Region": reg}, "UNESCO General History of Africa", "https://www.unesco.org/", "")
                for i, (title, sub, desc, reg) in zip(
                    range(10, 0, -1),
                    [
                        ("Kingdom of Kongo", "Central African diplomatic & textile power", "A centralized state with formal diplomatic embassies to Europe and thriving raffia-cloth commerce.", "Central Africa"),
                        ("Kanem-Bornu Empire", "A millennium of Lake Chad statecraft", "One of Africa's longest-lasting empires, linking Central Africa to Mediterranean trade routes.", "West / Central Africa"),
                        ("Great Zimbabwe", "Monumental dry-stone city of Southern Africa", "Towering mortarless granite walls served as the heart of a gold and ivory trading civilization.", "Southern Africa"),
                        ("Oyo Empire", "Yoruba cavalry power & constitutional governance", "Renowned for checks-and-balances governance through the Oyo Mesi council and thriving regional markets.", "West Africa (Nigeria)"),
                        ("Kingdom of Aksum", "Ancient Red Sea trading empire", "Minted its own gold coins, erected towering obelisks, and connected Rome with India.", "Horn of Africa"),
                        ("Carthage", "Mediterranean maritime superpower", "Founded on the Tunisian coast, Carthage mastered naval engineering and Mediterranean commerce.", "North Africa"),
                        ("Songhai Empire", "West Africa's largest imperial state", "Centered on Gao and Timbuktu, Songhai unified administration, river trade, and scholarship.", "West Africa"),
                        ("Kingdom of Benin", "Mastery of bronze casting & urban planning", "Famous for intricate Edo bronzes, vast earthworks, and sophisticated guild craftsmanship.", "West Africa (Nigeria)"),
                        ("Kingdom of Kush", "Nubian pyramids & Nile power", "Built more pyramids than Egypt and ruled a prosperous ironworking kingdom along the Nile.", "Northeast Africa"),
                        ("Mali Empire", "Timbuktu's universities & legendary prosperity", "Home to Sankore's manuscripts and vibrant gold-salt trade that captivated medieval cartographers.", "West Africa"),
                    ],
                )
            ],
            "https://images.unsplash.com/photo-1539650116574-8efeb43e2750?auto=format&fit=crop&w=900&q=80",
        ),
    },
    {
        "title": "Top 10 Must-Visit Cultural & Eco-Travel Destinations Across Africa & Beyond",
        "slug": "top-10-must-visit-cultural-and-eco-travel-destinations",
        "subtitle": "From Obudu's misty mountain plateau and Zanzibar's spice coasts to Kyoto's tranquil gardens.",
        "category_slug": "lifestyle",
        "subcategory": "Travel Destinations",
        "article_type": Article.TYPE_TOP_10,
        "author_email": "zainab.bello@tenups.com",
        "featured_image": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1400&q=80",
        "featured_image_alt": "Turquoise coastal horizon at sunset",
        "featured_image_credit": "Photo via Unsplash (Licensed Editorial Demo)",
        "is_featured": False,
        "is_editors_pick": False,
        "is_trending": False,
        "views": 18700,
        "likes": 540,
        "shares": 290,
        "reading_time": 7,
        "tags": ["Lifestyle", "Travel", "Nigeria", "Africa", "World"],
        "ranking_criteria": "Selected for cultural authenticity, natural beauty, eco-tourism leadership, and visitor hospitality (Demonstration Dataset).",
        "introduction": (
            "Modern travelers are trading rushed checklists for meaningful immersion—seeking landscapes that celebrate "
            "local cuisine, wildlife conservation, and living heritage."
        ),
        "conclusion": (
            "Whether hiking Cross River's misty ridges or exploring island spice markets, responsible travel turns "
            "discovery into lasting connection."
        ),
        "items": _make_ten_items(
            [
                (i, title, sub, desc, ["Rich local culinary traditions", "Community-focused hospitality"], {"Best Season": "Year-round"}, "UN Tourism", "https://www.unwto.org/", "")
                for i, (title, sub, desc) in zip(
                    range(10, 0, -1),
                    [
                        ("Obudu Mountain Resort, Nigeria", "Cool highland clouds in Cross River", "Scenic winding mountain roads, canopy walkways, and crisp highland air offer a serene retreat."),
                        ("Essaouira, Morocco", "Breezy Atlantic medina & arts haven", "Whitewashed ramparts, woodcraft workshops, and ocean breezes create a relaxed coastal gem."),
                        ("Lake Kivu, Rwanda", "Emerald waters & coffee-trail hills", "Kayaking, scenic Congo Nile Trail hikes, and specialty coffee tastings frame one of Africa's Great Lakes."),
                        ("Cape Coast & Kakum, Ghana", "History meets rainforest canopy", "Walk suspended rainforest bridges and explore coastal heritage sites steeped in profound history."),
                        ("Victoria Falls, Zambia & Zimbabwe", "Mosi-oa-Tunya — The Smoke That Thunders", "One of nature's most breathtaking waterfalls paired with Zambezi river safaris."),
                        ("Santorini & Cyclades, Greece", "Volcanic cliffs & Aegean light", "Cliffside villages, sunset viewpoints, and Mediterranean cuisine remain timeless draws."),
                        ("Cape Winelands & Garden Route, South Africa", "Dramatic coastline & culinary valleys", "Towering mountain passes, botanical reserves, and world-renowned coastal drives."),
                        ("Kyoto, Japan", "Bamboo groves & centuries-old craftsmanship", "Tranquil temples, seasonal gardens, and tea houses preserve timeless Japanese aesthetics."),
                        ("Serengeti & Ngorongoro, Tanzania", "Earth's greatest wildlife theater", "Endless savannahs and volcanic craters host the awe-inspiring Great Migration."),
                        ("Zanzibar Archipelago, Tanzania", "Stone Town heritage & turquoise coral reefs", "Swahili architecture, fragrant spice farms, and powder-white beaches make Zanzibar unforgettable."),
                    ],
                )
            ],
            "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=900&q=80",
        ),
    },
]


class Command(BaseCommand):
    help = "Seed TENUPS database with realistic demonstration content."

    def add_arguments(self, parser):
        parser.add_argument(
            "--if-empty",
            action="store_true",
            help="Skip seeding if articles already exist.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options.get("if_empty") and Article.objects.exists():
            self.stdout.write(self.style.WARNING("TENUPS database already seeded. Skipping."))
            return

        self.stdout.write("Seeding TENUPS roles, users, categories, articles, AI providers, and demo modules...")

        # 1. Roles
        roles = {}
        for slug, name, desc, perms in ROLES_DATA:
            role, _ = Role.objects.update_or_create(
                slug=slug,
                defaults={"name": name, "description": desc, "permissions": perms},
            )
            roles[slug] = role

        # 2. Users & Profiles
        users_spec = [
            ("admin@tenups.com", "tenups_admin", "Chukwudi", "Eze", Role.SUPER_ADMIN, True, True, "Founder & Editor-in-Chief", "Lagos, Nigeria", "Nigeria", "Leading TENUPS editorial vision and global rankings strategy."),
            ("editor@tenups.com", "tenups_editor", "Ngozi", "Adeyemi", Role.EDITOR, True, False, "Managing Editor", "Abuja, Nigeria", "Nigeria", "Oversees fact-checking, editorial standards, and AI-assisted research workflows."),
            ("amara.okafor@tenups.com", "amara_okafor", "Amara", "Okafor", Role.AUTHOR, False, False, "Senior Global & Africa Correspondent", "Lagos, Nigeria", "Nigeria", "Covers African innovation ecosystems, urban transformation, and global science."),
            ("chidi.nwosu@tenups.com", "chidi_nwosu", "Chidi", "Nwosu", Role.AUTHOR, False, False, "Business & Nigeria Tech Editor", "Lagos, Nigeria", "Nigeria", "Writes on Nigerian startups, fintech infrastructure, and emerging-market business models."),
            ("david.mensah@tenups.com", "david_mensah", "David", "Mensah", Role.AUTHOR, False, False, "Technology & Sports Analyst", "Accra, Ghana", "Ghana", "Explores artificial intelligence breakthroughs and global football culture."),
            ("zainab.bello@tenups.com", "zainab_bello", "Zainab", "Bello", Role.AUTHOR, False, False, "Culture, History & Lifestyle Writer", "London, UK", "United Kingdom", "Chronicles Afrobeats' global ascent, African civilizations, and eco-travel."),
            ("reader@tenups.com", "demo_reader", "Tunde", "Balogun", Role.READER, False, False, "Avid TENUPS Reader", "Ibadan, Nigeria", "Nigeria", "Curious reader exploring Top 10 lists across tech, Africa, and history."),
        ]

        users = {}
        for email, username, first, last, role_slug, is_staff, is_super, job, loc, country, bio in users_spec:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "username": username,
                    "first_name": first,
                    "last_name": last,
                    "role": roles[role_slug],
                    "is_staff": is_staff,
                    "is_superuser": is_super,
                    "email_verified": True,
                },
            )
            if created:
                user.set_password("TenupsDemo2026!")
                user.save()
            else:
                user.role = roles[role_slug]
                user.save(update_fields=["role"])
            UserProfile.objects.update_or_create(
                user=user,
                defaults={
                    "job_title": job,
                    "location": loc,
                    "country": country,
                    "bio": bio,
                    "avatar_url": f"https://ui-avatars.com/api/?name={first}+{last}&background=0F172A&color=F97316&bold=true",
                },
            )
            users[email] = user

        # 3. Categories, Subcategories, Tags
        categories = {}
        subcategories = {}
        for name, slug, desc, icon, color, order, img in CATEGORIES_DATA:
            cat, _ = Category.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "description": desc,
                    "icon": icon,
                    "color": color,
                    "display_order": order,
                    "cover_image_url": img,
                    "meta_title": f"{name} Top 10 Lists & Rankings | TENUPS",
                    "meta_description": desc,
                },
            )
            categories[slug] = cat
            for sub_name in SUBCATEGORIES_MAP.get(slug, []):
                sub, _ = Subcategory.objects.get_or_create(category=cat, name=sub_name)
                subcategories[(slug, sub_name)] = sub

        # 4. AI Providers (API keys NEVER stored in DB — only env var names)
        ai_providers_data = [
            ("gemini", "Google Gemini", "Primary AI content generation and research assistance", "gemini-2.0-flash", "https://generativelanguage.googleapis.com/v1beta", "GEMINI_API_KEY", True, True, 1, 15),
            ("groq", "Groq", "Fast content generation, rewriting and summarisation", "llama-3.3-70b-versatile", "https://api.groq.com/openai/v1", "GROQ_API_KEY", True, False, 2, 30),
            ("ollama", "Ollama (Local)", "Optional local open-source AI processing", "llama3.2", "http://localhost:11434", "", True, False, 3, 60),
        ]
        providers = {}
        for slug, name, role_desc, model_name, base_url, env_var, active, default, prio, rpm in ai_providers_data:
            p, _ = AIProvider.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "role_description": role_desc,
                    "model_name": model_name,
                    "base_url": base_url,
                    "api_key_env_var": env_var,
                    "is_active": active,
                    "is_default": default,
                    "priority": prio,
                    "rate_limit_per_minute": rpm,
                },
            )
            providers[slug] = p

        # 5. Articles, Ranking Items, Sources, Revisions, Media Assets
        now = timezone.now()
        created_articles = []
        for idx, spec in enumerate(DEMO_ARTICLES):
            cat = categories[spec["category_slug"]]
            sub = subcategories.get((spec["category_slug"], spec["subcategory"]))
            author = users[spec["author_email"]]

            media, _ = MediaAsset.objects.get_or_create(
                title=f"Featured: {spec['title'][:120]}",
                defaults={
                    "url": spec["featured_image"],
                    "thumbnail_url": spec["featured_image"],
                    "alt_text": spec["featured_image_alt"],
                    "attribution": spec["featured_image_credit"],
                    "credit": "Unsplash Editorial Demo",
                    "license_type": "unsplash",
                    "source_url": "https://unsplash.com/",
                    "folder": spec["category_slug"],
                    "uploaded_by": author,
                },
            )

            article, created = Article.objects.update_or_create(
                slug=spec["slug"],
                defaults={
                    "title": spec["title"],
                    "subtitle": spec["subtitle"],
                    "article_type": spec["article_type"],
                    "introduction": spec["introduction"],
                    "conclusion": spec["conclusion"],
                    "content": f"{spec['introduction']}\n\n{spec['conclusion']}",
                    "ranking_criteria": spec["ranking_criteria"],
                    "category": cat,
                    "subcategory": sub,
                    "author": author,
                    "featured_image": spec["featured_image"],
                    "featured_image_alt": spec["featured_image_alt"],
                    "featured_image_credit": spec["featured_image_credit"],
                    "thumbnail": spec["featured_image"],
                    "media_asset": media,
                    "seo_title": f"{spec['title']} | TENUPS",
                    "meta_description": spec["subtitle"][:300],
                    "keywords": spec["tags"],
                    "status": Article.STATUS_PUBLISHED,
                    "is_featured": spec["is_featured"],
                    "is_editors_pick": spec["is_editors_pick"],
                    "is_trending": spec["is_trending"],
                    "is_demo_content": True,
                    "allow_reader_voting": True,
                    "allow_comments": True,
                    "approved_by": users["editor@tenups.com"],
                    "approved_at": now - timedelta(days=idx + 1),
                    "published_at": now - timedelta(days=idx + 1, hours=idx * 2),
                    "reading_time": spec["reading_time"],
                    "views": spec["views"],
                    "likes": spec["likes"],
                    "shares": spec["shares"],
                },
            )

            tag_objs = []
            for tname in spec["tags"]:
                t, _ = Tag.objects.get_or_create(name=tname)
                tag_objs.append(t)
            article.tags.set(tag_objs)

            # Ranking items (10 to 1)
            for item_data in spec["items"]:
                ri, _ = RankingItem.objects.update_or_create(
                    article=article,
                    number=item_data["number"],
                    defaults={
                        "title": item_data["title"],
                        "subtitle": item_data["subtitle"],
                        "image": item_data["image"],
                        "image_alt": item_data["image_alt"],
                        "image_credit": item_data["image_credit"],
                        "description": item_data["description"],
                        "key_facts": item_data["key_facts"],
                        "supporting_stats": item_data["supporting_stats"],
                        "source_name": item_data["source_name"],
                        "source": item_data["source"],
                        "accessed_date": date.today(),
                    },
                )
                if item_data["number"] in (1, 2, 3):
                    ArticleSource.objects.get_or_create(
                        article=article,
                        ranking_item=ri,
                        title=f"{item_data['source_name']} — Reference for {item_data['title']}",
                        defaults={
                            "publisher": item_data["source_name"],
                            "url": item_data["source"],
                            "accessed_date": date.today(),
                            "is_authoritative": True,
                        },
                    )

            ArticleSection.objects.get_or_create(
                article=article,
                order=1,
                defaults={
                    "heading": "Methodology & Ranking Criteria",
                    "body": spec["ranking_criteria"],
                },
            )

            if not article.revisions.exists():
                ArticleRevision.objects.create(
                    article=article,
                    version_number=1,
                    title=article.title,
                    subtitle=article.subtitle,
                    introduction=article.introduction,
                    content=article.content,
                    status_at_revision=article.status,
                    change_summary="Initial demonstration publication.",
                    edited_by=author,
                )

            created_articles.append(article)

        # Create 1 Draft & 1 AI-Generated (Under Review) & 1 Scheduled article for Admin Dashboard realism
        draft_article, _ = Article.objects.get_or_create(
            slug="top-10-african-renewable-energy-megaprojects",
            defaults={
                "title": "Top 10 African Renewable Energy Megaprojects Powering 2030",
                "subtitle": "Solar parks, geothermal plants, and green hydrogen hubs transforming continental energy.",
                "article_type": Article.TYPE_TOP_10,
                "category": categories["africa"],
                "author": users["amara.okafor@tenups.com"],
                "introduction": "Draft editorial review of major clean-energy initiatives across Africa (Demo Draft).",
                "status": Article.STATUS_UNDER_REVIEW,
                "ai_generated": True,
                "ai_provider_used": "gemini",
                "is_demo_content": True,
                "featured_image": "https://images.unsplash.com/photo-1509391366360-2e959784a276?auto=format&fit=crop&w=1200&q=80",
            },
        )
        sched_article, _ = Article.objects.get_or_create(
            slug="top-10-nigerian-universities-producing-global-tech-founders",
            defaults={
                "title": "Top 10 Nigerian Universities Producing Global Tech Founders",
                "subtitle": "Tracing the campuses behind Africa's fastest-growing startups.",
                "article_type": Article.TYPE_TOP_10,
                "category": categories["nigeria"],
                "author": users["chidi.nwosu@tenups.com"],
                "introduction": "Scheduled upcoming feature analyzing alumni founder networks across Nigeria (Demo Scheduled).",
                "status": Article.STATUS_SCHEDULED,
                "scheduled_for": now + timedelta(days=3),
                "approved_by": users["editor@tenups.com"],
                "approved_at": now,
                "is_demo_content": True,
                "featured_image": "https://images.unsplash.com/photo-1541339907198-e08756dedf3f?auto=format&fit=crop&w=1200&q=80",
            },
        )
        PublishingSchedule.objects.get_or_create(
            article=sched_article,
            defaults={
                "scheduled_for": now + timedelta(days=3),
                "status": "pending",
                "notes": "Scheduled for Monday morning editorial slot.",
                "scheduled_by": users["editor@tenups.com"],
            },
        )

        # 6. Topic Ideas & Research Reports
        sample_topics = [
            ("Top 10 Fastest-Growing Digital Banks in Nigeria", "nigeria", "nigeria", 94, "high", "saved"),
            ("Top 10 Countries Leading Global AI Governance", "technology", "global", 89, "high", "researching"),
            ("Top 10 Largest Infrastructure Megaprojects in Africa", "africa", "africa", 91, "urgent", "new"),
            ("Top 10 Highest-Grossing Nollywood Films of All Time", "entertainment", "nigeria", 87, "medium", "saved"),
            ("Top 10 Breakthrough Clean-Energy Inventions Changing Homes", "science", "global", 84, "medium", "new"),
        ]
        first_topic = None
        for topic_text, cat_slug, region, score, prio, st in sample_topics:
            ti, _ = TopicIdea.objects.get_or_create(
                topic=topic_text,
                defaults={
                    "category": categories[cat_slug],
                    "description": f"Researched Top 10 ranking opportunity focusing on {topic_text}.",
                    "target_audience": "Global & African digital readers",
                    "search_intent": "Informational / Top 10 Comparison",
                    "trend_score": score,
                    "priority": prio,
                    "status": st,
                    "region_focus": region,
                    "seo_headlines": [topic_text, f"{topic_text} (2026 Verified Guide)"],
                    "suggested_date": date.today(),
                    "suggested_by": users["editor@tenups.com"],
                },
            )
            if first_topic is None:
                first_topic = ti

        ResearchReport.objects.get_or_create(
            title="Research Brief: Top 10 Fastest-Growing Digital Banks in Nigeria",
            defaults={
                "topic_idea": first_topic,
                "category": categories["nigeria"],
                "ranking_criteria": "Active user adoption, regulatory licensing, app reliability, transaction features, and transparency.",
                "research_questions": [
                    "Which digital banks hold CBN microfinance or commercial licenses?",
                    "How do transaction uptime and customer support compare across providers?",
                    "What verified user metrics have been publicly disclosed?",
                ],
                "summary": "Preliminary editorial research brief compiled for human review prior to drafting.",
                "findings": [
                    "Mobile-first banks significantly expanded SME and retail account access.",
                    "Publicly disclosed user counts vary in methodology (registered vs active).",
                ],
                "conflicting_data": ["Some platforms report cumulative downloads rather than monthly active accounts."],
                "extracted_statistics": [{"metric": "Verification status", "value": "Pending editor cross-check with latest CBN filings"}],
                "missing_evidence": ["Latest audited 2026 active customer numbers for two private neobanks."],
                "sources": [{"title": "Central Bank of Nigeria Licensed Institutions", "url": "https://www.cbn.gov.ng/", "accessed_date": str(date.today())}],
                "accessed_date": date.today(),
                "human_approved": False,
                "created_by": users["editor@tenups.com"],
            },
        )

        # 7. Comments, Newsletter Subscribers & Campaigns, Notifications
        if created_articles:
            Comment.objects.get_or_create(
                article=created_articles[0],
                user=users["reader@tenups.com"],
                body="Fantastic breakdown of Africa's tech corridors! Would love to see a dedicated deep dive into Abuja and Ibadan's emerging developer communities next.",
                defaults={"status": "published"},
            )
            Comment.objects.get_or_create(
                article=created_articles[1],
                guest_name="Kemi A.",
                body="Instant bank transfers in Nigeria really spoil you when you travel abroad. Great list!",
                defaults={"status": "published"},
            )

        for email, name in [
            ("reader@tenups.com", "Tunde Balogun"),
            ("amina.sule@example.com", "Amina Sule"),
            ("alex.johnson@example.com", "Alex Johnson"),
        ]:
            NewsletterSubscriber.objects.get_or_create(
                email=email,
                defaults={"name": name, "is_active": True, "source": "homepage"},
            )

        NewsletterCampaign.objects.get_or_create(
            title="TENUPS Weekly Digest #01 — Africa's Rising Innovation Hubs",
            defaults={
                "subject": "The World, Ranked: Top 10 African Tech Hubs + Nigerian Innovations",
                "preview_text": "This week's most-read Top 10 rankings from TENUPS.",
                "body_html": "<h1>TENUPS Weekly</h1><p>Explore this week's curated Top 10 stories from across the globe.</p>",
                "body_text": "Explore this week's curated Top 10 stories from across the globe.",
                "status": "sent",
                "sent_at": now - timedelta(days=2),
                "recipient_count": 3,
                "created_by": users["editor@tenups.com"],
            },
        )

        Notification.objects.get_or_create(
            user=users["reader@tenups.com"],
            event_type="article_published",
            title="New Top 10 in Africa: Fastest-Growing Tech & Startup Hubs",
            defaults={
                "message": "Discover how Lagos, Nairobi, Cape Town, and Kigali ranked in our latest global edition.",
                "link_url": f"/article/{created_articles[0].slug}",
                "channel": "web",
            },
        )

        # 8. Monetisation Samples (Configurable & Transparently Disclosed)
        Advertisement.objects.get_or_create(
            name="Homepage Mid-Feed Responsive Banner",
            defaults={
                "network": "adsense",
                "placement": "homepage_feed",
                "ad_unit_code": "ca-pub-demo-tenups-homepage",
                "is_active": True,
                "responsive": True,
                "impressions": 14200,
                "clicks": 318,
            },
        )
        Advertisement.objects.get_or_create(
            name="In-Article Mid-Ranking Slot",
            defaults={
                "network": "adsense",
                "placement": "in_article_mid",
                "ad_unit_code": "ca-pub-demo-tenups-article",
                "is_active": True,
                "responsive": True,
                "impressions": 9840,
                "clicks": 245,
            },
        )
        if created_articles:
            AffiliateLink.objects.get_or_create(
                slug="recommended-african-tech-book",
                defaults={
                    "name": "Recommended Reading — Africa's Digital Economy",
                    "product_name": "The Innovator's Guide to African Tech Ecosystems",
                    "merchant": "Global Bookshop",
                    "destination_url": "https://example.com/books/african-tech",
                    "article": created_articles[0],
                    "description": "Curated companion reading for founders and investors exploring African innovation hubs.",
                    "price_display": "$24.99",
                    "currency": "USD",
                    "clicks": 84,
                    "is_active": True,
                },
            )
            SponsoredCampaign.objects.get_or_create(
                campaign_name="Q4 Cloud Credits for African Startups",
                defaults={
                    "advertiser_name": "Demo Cloud Partner",
                    "contact_email": "partners@example.com",
                    "budget_amount": Decimal("2500.00"),
                    "currency": "USD",
                    "status": "active",
                    "disclosure_label": "Sponsored Partner Spotlight",
                    "notes": "Editorial rankings remain strictly independent of sponsorship.",
                },
            )

        # 9. Sample AI Usage & Search Logs & Audit Log
        if not AIUsageLog.objects.exists():
            AIUsageLog.objects.create(
                provider=providers["gemini"],
                provider_slug="gemini",
                user=users["editor@tenups.com"],
                task_type="topic_discovery",
                model_name="gemini-2.0-flash",
                prompt_tokens=420,
                completion_tokens=1180,
                total_tokens=1600,
                latency_ms=1450,
                status="success",
            )
            AIUsageLog.objects.create(
                provider=providers["groq"],
                provider_slug="groq",
                user=users["editor@tenups.com"],
                task_type="social_content",
                model_name="llama-3.3-70b-versatile",
                prompt_tokens=510,
                completion_tokens=840,
                total_tokens=1350,
                latency_ms=620,
                status="success",
            )

        for term, cnt in [("Nigeria fintech", 4), ("Africa tech hubs", 6), ("AI breakthroughs", 5), ("Afrobeats", 3), ("Lagos startups", 5)]:
            SearchQueryLog.objects.get_or_create(query=term, defaults={"results_count": cnt})

        AuditLog.objects.get_or_create(
            action="seed_database",
            resource_type="System",
            defaults={
                "user": users["admin@tenups.com"],
                "summary": "Initialized TENUPS demonstration dataset across all 10 categories.",
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"TENUPS seed complete: {Category.objects.count()} categories, "
                f"{Article.objects.count()} articles, {RankingItem.objects.count()} ranking items, "
                f"{User.objects.count()} users."
            )
        )
