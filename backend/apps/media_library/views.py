import logging
from django.conf import settings
from rest_framework import generics, serializers, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsEditorialStaff
from apps.analytics.services import log_audit
from apps.media_library.models import MediaAsset

logger = logging.getLogger(__name__)


def upload_to_cloudinary_if_configured(file_obj, folder="tenups"):
    cfg = settings.CLOUDINARY_CONFIG
    if not (cfg.get("CLOUD_NAME") and cfg.get("API_KEY") and cfg.get("API_SECRET")):
        return None
    try:
        import cloudinary
        import cloudinary.uploader

        cloudinary.config(
            cloud_name=cfg["CLOUD_NAME"],
            api_key=cfg["API_KEY"],
            api_secret=cfg["API_SECRET"],
            secure=True,
        )
        result = cloudinary.uploader.upload(
            file_obj,
            folder=f"tenups/{folder}",
            transformation=[{"quality": "auto", "fetch_format": "auto"}],
        )
        return {
            "url": result.get("secure_url", ""),
            "thumbnail_url": result.get("secure_url", "").replace("/upload/", "/upload/w_480,c_fill,q_auto,f_auto/"),
            "public_id": result.get("public_id", ""),
            "width": result.get("width"),
            "height": result.get("height"),
            "bytes": result.get("bytes"),
        }
    except Exception as exc:
        logger.warning("Cloudinary upload failed, falling back to local storage: %s", exc)
        return None


class MediaAssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = MediaAsset
        fields = [
            "id",
            "title",
            "url",
            "thumbnail_url",
            "cloudinary_public_id",
            "alt_text",
            "caption",
            "attribution",
            "copyright_info",
            "license_type",
            "source_url",
            "credit",
            "folder",
            "width",
            "height",
            "file_size",
            "mime_type",
            "created_at",
        ]
        read_only_fields = ["id", "cloudinary_public_id", "created_at"]


class AdminMediaListCreateView(APIView):
    permission_classes = [IsEditorialStaff]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        qs = MediaAsset.objects.all()
        folder = request.query_params.get("folder")
        if folder:
            qs = qs.filter(folder=folder)
        return Response(MediaAssetSerializer(qs[:100], many=True).data)

    def post(self, request):
        file_obj = request.FILES.get("file")
        title = request.data.get("title", "").strip()
        alt_text = request.data.get("alt_text", "").strip()
        url = request.data.get("url", "").strip()
        folder = request.data.get("folder", "general").strip() or "general"

        if not title:
            return Response({"title": ["Title is required."]}, status=status.HTTP_400_BAD_REQUEST)
        if not alt_text:
            return Response({"alt_text": ["Alt text is required for accessibility & SEO."]}, status=status.HTTP_400_BAD_REQUEST)
        if not file_obj and not url:
            return Response({"url": ["Provide either an uploaded image file or a licensed image URL."]}, status=status.HTTP_400_BAD_REQUEST)

        asset_kwargs = {
            "title": title,
            "alt_text": alt_text,
            "caption": request.data.get("caption", ""),
            "attribution": request.data.get("attribution", ""),
            "copyright_info": request.data.get("copyright_info", ""),
            "license_type": request.data.get("license_type", "licensed"),
            "source_url": request.data.get("source_url", ""),
            "credit": request.data.get("credit", ""),
            "folder": folder,
            "uploaded_by": request.user,
        }

        if file_obj:
            cloud = upload_to_cloudinary_if_configured(file_obj, folder=folder)
            if cloud:
                asset_kwargs.update(
                    {
                        "url": cloud["url"],
                        "thumbnail_url": cloud["thumbnail_url"],
                        "cloudinary_public_id": cloud["public_id"],
                        "width": cloud["width"],
                        "height": cloud["height"],
                        "file_size": cloud["bytes"],
                        "mime_type": getattr(file_obj, "content_type", ""),
                    }
                )
            else:
                asset_kwargs["file"] = file_obj
                asset_kwargs["file_size"] = file_obj.size
                asset_kwargs["mime_type"] = getattr(file_obj, "content_type", "")
        else:
            asset_kwargs["url"] = url
            asset_kwargs["thumbnail_url"] = request.data.get("thumbnail_url", "") or url

        asset = MediaAsset.objects.create(**asset_kwargs)
        if asset.file and not asset.url:
            asset.url = request.build_absolute_uri(asset.file.url)
            asset.thumbnail_url = asset.url
            asset.save(update_fields=["url", "thumbnail_url"])

        log_audit(request.user, "media_upload", "MediaAsset", str(asset.id), f"Uploaded media: {asset.title}", request=request)
        return Response(MediaAssetSerializer(asset).data, status=status.HTTP_201_CREATED)


class AdminMediaDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = MediaAssetSerializer
    queryset = MediaAsset.objects.all()
