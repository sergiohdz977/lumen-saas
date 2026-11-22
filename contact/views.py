from django.core.validators import EmailValidator
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ContactMessage

MAX_MESSAGE_LENGTH = 2000


class ContactView(APIView):
    """POST /api/contact/ — support form for guests and logged-in users.

    Authenticated users only send a message (identity comes from the
    session). Guests must provide a name and a valid email.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        message = str(request.data.get("message", "")).strip()
        if not message:
            return Response(
                {"detail": "Please write a message."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(message) > MAX_MESSAGE_LENGTH:
            return Response(
                {"detail": f"Messages cannot exceed {MAX_MESSAGE_LENGTH} characters."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if request.user.is_authenticated:
            ContactMessage.objects.create(user=request.user, message=message)
        else:
            name = str(request.data.get("name", "")).strip()
            email = str(request.data.get("email", "")).strip()
            if not name or not email:
                return Response(
                    {"detail": "Name and email are required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                EmailValidator()(email)
            except DjangoValidationError:
                return Response(
                    {"detail": "Please enter a valid email address."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ContactMessage.objects.create(
                name=name, email=email, message=message
            )

        return Response(
            {"detail": "Thanks! We'll get back to you shortly."},
            status=status.HTTP_200_OK,
        )
