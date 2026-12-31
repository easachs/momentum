"""Friendships and badges."""

from django.conf import settings
from django.db import models
from django.db.models import F, Q

from core.models import TimestampedModel


class FriendshipQuerySet(models.QuerySet):
    """Reusable queries. A friendship has a direction (who asked), which these mostly hide."""

    def involving(self, user):
        return self.filter(Q(sender=user) | Q(receiver=user))

    def between(self, user, other):
        return self.filter(Q(sender=user, receiver=other) | Q(sender=other, receiver=user))

    def pending(self):
        return self.filter(status=Friendship.Status.PENDING)

    def accepted(self):
        return self.filter(status=Friendship.Status.ACCEPTED)


class Friendship(TimestampedModel):
    """A friend request, and what became of it."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_friendships"
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_friendships"
    )
    status = models.CharField(max_length=20, choices=Status, default=Status.PENDING)
    rejected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="rejected_friendships",
    )

    objects = FriendshipQuerySet.as_manager()

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["sender", "receiver"], name="one_request_per_direction"
            ),
            models.CheckConstraint(condition=~Q(sender=F("receiver")), name="not_your_own_friend"),
        ]

    def __str__(self):
        return f"{self.sender} -> {self.receiver} ({self.status})"

    def other_user(self, user):
        """The person on the other side from `user`."""
        return self.receiver if user == self.sender else self.sender

    def accept(self):
        self.status = self.Status.ACCEPTED
        self.save()

    def decline(self):
        self.status = self.Status.DECLINED
        self.rejected_by = self.receiver
        self.save()

    def blocks_request_from(self, user):
        """After a request is declined, only the person who declined it may ask again."""
        return self.status == self.Status.DECLINED and self.rejected_by not in (None, user)


class Badge(models.Model):
    """Something achieved, once and for all. How badges are won and shown is in `badges.py`."""

    class Type(models.TextChoices):
        COMPLETIONS_10 = "completions_10", "10 Completions"
        COMPLETIONS_50 = "completions_50", "50 Completions"
        COMPLETIONS_100 = "completions_100", "100 Completions"
        HEALTH_7_DAY = "health_7_day", "7 Day Health Streak"
        HEALTH_30_DAY = "health_30_day", "30 Day Health Streak"
        LEARNING_7_DAY = "learning_7_day", "7 Day Learning Streak"
        LEARNING_30_DAY = "learning_30_day", "30 Day Learning Streak"
        PRODUCTIVITY_7_DAY = "productivity_7_day", "7 Day Productivity Streak"
        PRODUCTIVITY_30_DAY = "productivity_30_day", "30 Day Productivity Streak"
        FIRST_FRIEND = "first_friend", "Made a Friend"
        APPLICATIONS_5 = "applications_5", "5 Apps Created"
        APPLIED_5 = "applied_5", "5 Apps Submitted"
        JOB_OFFERED = "job_offered", "Job Offer Received"
        FIRST_CONTACT = "first_contact", "First Contact Added"
        WISHLIST_EXPIRED = "wishlist_expired", "Wishlist Item Expired"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="badges"
    )
    badge_type = models.CharField(max_length=50, choices=Type)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "badge_type"], name="one_badge_of_each_type")
        ]

    def __str__(self):
        return f"{self.get_badge_type_display()} - {self.user}"
