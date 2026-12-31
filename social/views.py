from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import DetailView, TemplateView, View

from habits.analytics import summarize, summarize_by_category
from habits.models import Habit
from social.models import Badge, Friendship
from social.services.badges.badge_service import BadgeService


class DashboardView(LoginRequiredMixin, DetailView):
    model = get_user_model()
    template_name = "social/dashboard.html"
    context_object_name = "viewed_user"
    slug_field = "username"
    slug_url_kwarg = "username"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        viewed_user = self.object

        is_own_dashboard = self.request.user == viewed_user
        context["is_own_dashboard"] = is_own_dashboard
        context["whose"] = "Your" if is_own_dashboard else f"{viewed_user.username}'s"

        # Get friendship status
        friendship = (
            Friendship.objects.select_related("sender", "receiver")
            .filter(
                (Q(sender=self.request.user) & Q(receiver=viewed_user))
                | (Q(sender=viewed_user) & Q(receiver=self.request.user))
            )
            .first()
        )

        context["friendship"] = friendship

        # Add friend requests if viewing own dashboard
        if self.request.user == viewed_user:
            context["friend_requests"] = Friendship.objects.select_related(
                "sender", "receiver"
            ).filter(receiver=self.request.user, status="pending")

        # Only include analytics if viewing own profile or is friend
        if self.request.user == viewed_user or (friendship and friendship.status == "accepted"):
            habits = viewed_user.habits.prefetch_related("completions")
            context.update(
                habit_summary=summarize(habits),
                category_summaries=summarize_by_category(habits),
                application_summary=viewed_user.applications.summary(),
                latest_summary=viewed_user.ai_summaries.first(),
            )

        # If user doesn't have wishlist badge yet, check for expired items
        if viewed_user == self.request.user:
            badge_service = BadgeService(viewed_user)
            badge_service.check_application_badges()  # This will check wishlist expired among others

        return context


class FriendRequestView(LoginRequiredMixin, View):
    def get(self, request, username):
        receiver = get_object_or_404(get_user_model(), username=username)

        if receiver == request.user:
            messages.error(request, "You can't send a friend request to yourself!")
            return redirect("social:dashboard", username=username)

        friendship = Friendship.objects.filter(
            Q(sender=request.user, receiver=receiver) | Q(sender=receiver, receiver=request.user)
        ).first()

        if friendship:
            if friendship.status == "pending":
                messages.info(
                    request, f"You already have a pending request with {receiver.username}"
                )
            elif friendship.status == "accepted":
                messages.info(request, f"You're already friends with {receiver.username}! 🎉")
            elif friendship.status == "declined":
                if friendship.rejected_by is None or friendship.rejected_by == request.user:
                    friendship.delete()
                    Friendship.objects.create(
                        sender=request.user, receiver=receiver, status="pending"
                    )
                    messages.success(request, f"Friend request sent to {receiver.username}! 🤝")
                else:
                    messages.error(request, f"Cannot send friend request to {receiver.username}")
        else:
            Friendship.objects.create(sender=request.user, receiver=receiver, status="pending")
            messages.success(request, f"Friend request sent to {receiver.username}! 🤝")

        return redirect("social:dashboard", username=username)


class HandleFriendRequestView(LoginRequiredMixin, View):
    def get(self, request, friendship_id, action):
        friendship = get_object_or_404(Friendship, id=friendship_id)

        if friendship.receiver != request.user:
            messages.error(request, "You cannot handle this friend request!")
            return redirect("social:dashboard", username=request.user.username)

        if action == "accept":
            friendship.status = "accepted"
            friendship.save()

            # Check for first friend badge
            BadgeService(request.user).check_social_badges()
            BadgeService(friendship.sender).check_social_badges()

            messages.success(request, f"You are now friends with {friendship.sender.username}! 🎉")
        elif action == "decline":
            friendship.status = "declined"
            friendship.rejected_by = request.user
            friendship.save()
            messages.info(request, f"Friend request from {friendship.sender.username} declined")

        return redirect("social:dashboard", username=request.user.username)


class UnfriendView(LoginRequiredMixin, View):
    def post(self, request, friendship_id):
        return self.handle_unfriend(request, friendship_id)

    def get(self, request, friendship_id):
        return self.handle_unfriend(request, friendship_id)

    def handle_unfriend(self, request, friendship_id):
        friendship = get_object_or_404(Friendship, id=friendship_id, status="accepted")

        if request.user not in [friendship.sender, friendship.receiver]:
            messages.error(request, "You cannot unfriend these users!")
            return redirect("social:dashboard", username=request.user.username)

        other_user = friendship.receiver if request.user == friendship.sender else friendship.sender

        friendship.delete()
        messages.success(request, f"You are no longer friends with {other_user.username}")
        return redirect("social:dashboard", username=request.user.username)


class FriendsListView(LoginRequiredMixin, View):
    template_name = "social/friends_list.html"

    def get(self, request):
        context = {
            "friends": Friendship.objects.filter(
                (Q(sender=request.user) | Q(receiver=request.user)), status="accepted"
            ),
            "incoming_requests": Friendship.objects.filter(receiver=request.user, status="pending"),
            "outgoing_requests": Friendship.objects.filter(sender=request.user, status="pending"),
        }
        return render(request, self.template_name, context)


class LeaderboardView(LoginRequiredMixin, TemplateView):
    """Every member with habits, by completion rate. `?category=` counts only habits of that kind."""

    template_name = "social/leaderboard.html"

    def get_context_data(self, **kwargs):
        habits = Habit.objects.prefetch_related("completions")
        category = self.request.GET.get("category")
        if category in Habit.Category:
            habits = habits.filter(category=category)

        members = get_user_model().objects.prefetch_related(
            Prefetch("habits", queryset=habits, to_attr="ranked_habits")
        )
        rows = [
            {"member": member, "badges": Badge.get_user_highest_badges(member)}
            | summarize(member.ranked_habits)
            for member in members
            if member.ranked_habits
        ]
        for row in rows:
            row["badge_count"] = sum(1 for badge in row["badges"].values() if badge)
        rows.sort(key=lambda row: (row["completion_rate"], row["completed"]), reverse=True)

        return super().get_context_data(
            rows=rows, category_choices=Habit.Category.choices, **kwargs
        )
