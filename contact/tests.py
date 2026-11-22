from rest_framework.test import APITestCase

from users.models import User

from .models import ContactMessage


class ContactViewTests(APITestCase):
    url = "/api/contact/"

    def test_guest_requires_name_and_email(self):
        response = self.client.post(self.url, {"message": "Hello"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_guest_rejects_invalid_email(self):
        response = self.client.post(
            self.url,
            {"name": "Guest", "email": "not-an-email", "message": "Hello"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_guest_message_is_stored(self):
        response = self.client.post(
            self.url,
            {"name": "Guest", "email": "guest@example.com", "message": "Hi"},
        )
        self.assertEqual(response.status_code, 200)
        message = ContactMessage.objects.get()
        self.assertIsNone(message.user)
        self.assertEqual(message.name, "Guest")
        self.assertEqual(message.email, "guest@example.com")

    def test_empty_message_is_rejected(self):
        response = self.client.post(
            self.url, {"name": "Guest", "email": "g@example.com", "message": " "}
        )
        self.assertEqual(response.status_code, 400)

    def test_logged_in_user_uses_session_identity(self):
        user = User.objects.create_user(
            username="aisha", email="aisha@example.com", password="x"
        )
        self.client.force_authenticate(user=user)
        response = self.client.post(
            self.url,
            {"name": "Ignored", "email": "ignored@example.com", "message": "Help"},
        )
        self.assertEqual(response.status_code, 200)
        message = ContactMessage.objects.get()
        self.assertEqual(message.user, user)
        self.assertIsNone(message.name)
        self.assertIsNone(message.email)

