"""
Pull fresh live Top 10 articles from reliable internet sources.
Suitable for running every 30 minutes via cron:
    */30 * * * * python manage.py pull_live_articles --count 2
"""

from django.core.management.base import BaseCommand

from apps.content.ingestion import pull_live_top10s


class Command(BaseCommand):
    help = "Pull brand-new live Top 10 articles and publish them to the front page."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=2, help="Number of fresh articles to pull (1-6).")
        parser.add_argument("--category", type=str, default="", help="Optional category slug filter.")

    def handle(self, *args, **options):
        result = pull_live_top10s(
            source_keys=["fresh"],
            count=options["count"],
            filter_category=options["category"],
            publish_immediately=True,
            set_featured=True,
            audit_action="auto_cron_pull",
        )
        for art in result["articles"]:
            self.stdout.write(self.style.SUCCESS(f"Published: {art.title} (/article/{art.slug})"))
        for err in result["errors"]:
            self.stdout.write(self.style.WARNING(f"Warning [{err['source']}]: {err['error']}"))
