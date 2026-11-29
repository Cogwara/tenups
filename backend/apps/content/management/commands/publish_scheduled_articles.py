"""
Publish scheduled articles whose scheduled_for timestamp has passed.
Can be run via cron or worker task.
"""

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.analytics.models import AuditLog
from apps.content.models import Article, PublishingSchedule


class Command(BaseCommand):
    help = "Publish all due scheduled articles."

    def handle(self, *args, **options):
        now = timezone.now()
        due_schedules = PublishingSchedule.objects.select_related("article").filter(
            status="pending",
            scheduled_for__lte=now,
        )
        published_count = 0
        for sched in due_schedules:
            article = sched.article
            if article.status in (Article.STATUS_SCHEDULED, Article.STATUS_APPROVED):
                article.status = Article.STATUS_PUBLISHED
                article.published_at = now
                article.save(update_fields=["status", "published_at", "updated_at"])
                sched.status = "published"
                sched.executed_at = now
                sched.save(update_fields=["status", "executed_at", "updated_at"])
                AuditLog.objects.create(
                    user=sched.scheduled_by,
                    action="scheduled_publish",
                    resource_type="Article",
                    resource_id=str(article.id),
                    summary=f"Auto-published scheduled article: {article.title}",
                )
                published_count += 1
        self.stdout.write(self.style.SUCCESS(f"Published {published_count} scheduled article(s)."))
