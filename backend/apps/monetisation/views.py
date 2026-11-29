from django.db.models import F
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole, IsEditorialStaff
from apps.monetisation.models import Advertisement, AffiliateLink, SponsoredCampaign


class AdvertisementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Advertisement
        fields = "__all__"


class SponsoredCampaignSerializer(serializers.ModelSerializer):
    article_title = serializers.CharField(source="article.title", read_only=True, default="")

    class Meta:
        model = SponsoredCampaign
        fields = [
            "id",
            "advertiser_name",
            "campaign_name",
            "contact_email",
            "budget_amount",
            "currency",
            "status",
            "article",
            "article_title",
            "newsletter_campaign",
            "disclosure_label",
            "start_date",
            "end_date",
            "notes",
            "created_at",
        ]


class AffiliateLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = AffiliateLink
        fields = "__all__"


class PublicAdsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        placement = request.query_params.get("placement")
        qs = Advertisement.objects.filter(is_active=True)
        if placement:
            qs = qs.filter(placement=placement)
        return Response(AdvertisementSerializer(qs, many=True).data)


class AffiliateClickTrackView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, slug):
        link = get_object_or_404(AffiliateLink, slug=slug, is_active=True)
        AffiliateLink.objects.filter(pk=link.pk).update(clicks=F("clicks") + 1)
        link.refresh_from_db(fields=["clicks"])
        return Response(
            {
                "slug": link.slug,
                "destination_url": link.destination_url,
                "clicks": link.clicks,
                "disclosure_text": link.disclosure_text,
            }
        )


class AdminAdvertisementListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = AdvertisementSerializer
    queryset = Advertisement.objects.all()


class AdminAdvertisementDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = AdvertisementSerializer
    queryset = Advertisement.objects.all()


class AdminSponsoredListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = SponsoredCampaignSerializer
    queryset = SponsoredCampaign.objects.select_related("article").all()


class AdminSponsoredDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = SponsoredCampaignSerializer
    queryset = SponsoredCampaign.objects.all()


class AdminAffiliateListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = AffiliateLinkSerializer
    queryset = AffiliateLink.objects.all()


class AdminAffiliateDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = AffiliateLinkSerializer
    queryset = AffiliateLink.objects.all()
