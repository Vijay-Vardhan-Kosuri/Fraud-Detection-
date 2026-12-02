import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger("fraudguard")


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        return response

    logger.exception("Unhandled API exception", exc_info=exc)
    return Response(
        {"detail": "An internal server error occurred. The incident has been logged."},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )

# Safe API error masking prevents exposing tracebacks or secrets in responses
