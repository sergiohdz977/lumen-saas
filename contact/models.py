from django.conf import settings
from django.db import models


class ContactMessage(models.Model):
    """Support message sent from the public footer form.

    Logged-in users are identified by ``user``; guests provide a name and
    email instead, stored only for the reply.
    """

    name = models.CharField(max_length=100, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contact_messages",
    )
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        who = self.user or self.email or self.name or "anonymous"
        return f"{who}: {self.message[:40]}"
