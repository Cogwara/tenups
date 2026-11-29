import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Returns consistent, structured JSON error responses across web and mobile clients:
    {
        "error": {
            "code": "validation_error",
            "message": "Human readable summary",
            "status_code": 400,
            "details": {...}
        }
    }
    """
    response = exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled API exception: %s", exc)
        return Response(
            {
                "error": {
                    "code": "internal_server_error",
                    "message": "An unexpected error occurred. Please try again later.",
                    "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                    "details": {},
                }
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    code_map = {
        400: "validation_error",
        401: "authentication_error",
        403: "permission_denied",
        404: "not_found",
        405: "method_not_allowed",
        409: "conflict",
        429: "rate_limit_exceeded",
    }
    code = code_map.get(response.status_code, "api_error")
    data = response.data
    message = "Request failed."

    if isinstance(data, dict):
        if "detail" in data:
            message = str(data["detail"])
        else:
            first_key = next(iter(data), None)
            if first_key:
                val = data[first_key]
                first_msg = val[0] if isinstance(val, list) and val else val
                message = f"{first_key}: {first_msg}"
    elif isinstance(data, list) and data:
        message = str(data[0])

    response.data = {
        "error": {
            "code": code,
            "message": message,
            "status_code": response.status_code,
            "details": data if isinstance(data, dict) else {"errors": data},
        }
    }
    return response
