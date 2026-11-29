from django.conf import settings
from django.contrib.syndication.views import Feed

from apps.content.models import Article


class LatestArticlesFeed(Feed):
    title = "TENUPS — The World, Ranked."
    link = "/rss/"
    description = "Researched Top 10 lists, rankings, discoveries, and trending stories from around the world, Africa, and Nigeria."

    def items(self):
        return Article.objects.filter(status=Article.STATUS_PUBLISHED).select_related("category").order_by("-published_at")[:25]

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return item.subtitle or item.introduction[:300]

    def item_link(self, item):
        return f"{settings.SITE_URL.rstrip('/')}/article/{item.slug}"

    def item_pubdate(self, item):
        return item.published_at
