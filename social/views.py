"""The dashboard, friendships and the leaderboard."""

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, TemplateView

from habits.analytics import summarize, summarize_by_category
from habits.models import Habit

from .badges import award_all_badges, earned_trophies, trophy_shelf
from .models import Friendship

User = get_user_model()


class DashboardView(LoginRequiredMixin, DetailView):
    """`/<username>/`: somebody's progress, visible to themselves and their friends."""

    model = User
    slug_field = slug_url_kwarg = "username"
    context_object_name = "viewed_user"  # the default, `user`, would hide the signed-in user
    template_name = "social/dashboard.html"

    def get_context_data(self, **kwargs):
        viewer, owner = self.request.user, self.object
        is_own_dashboard = viewer == owner
        friendship = Friendship.objects.between(viewer, owner).first()
        are_friends = friendship is not None and friendship.status == Friendship.Status.ACCEPTED
        can_view = is_own_dashboard or are_friends

        context = super().get_context_data(
            is_own_dashboard=is_own_dashboard,
            can_view=can_view,
            friendship=friendship,
            whose="Your" if is_own_dashboard else f"{owner.username}'s",
            **kwargs,
        )
        if is_own_dashboard:
            award_all_badges(owner)  # some are earned by a date going by, which saves nothing
            context["friend_requests"] = owner.received_friendships.pending().select_related(
                "sender"
            )
        if can_view:
            habits = owner.habits.prefetch_related("completions")
            context |= {
                "habit_summary": summarize(habits),
                "category_summaries": summarize_by_category(habits),
                "application_summary": owner.applications.summary(),
                "latest_summary": owner.ai_summaries.first(),
                "trophies": trophy_shelf(owner),
            }
        return context


class LeaderboardView(LoginRequiredMixin, TemplateView):
    """Everybody with habits, by completion rate. `?category=` counts only habits of that kind."""

    template_name = "social/leaderboard.html"

    def get_context_data(self, **kwargs):
        habits = Habit.objects.prefetch_related("completions")
        category = self.request.GET.get("category")
        if category in Habit.Category:
            habits = habits.filter(category=category)

        users = User.objects.prefetch_related(
            "badges", Prefetch("habits", queryset=habits, to_attr="ranked_habits")
        )
        rows = [
            {"member": user, "trophies": earned_trophies(user)} | summarize(user.ranked_habits)
            for user in users
            if user.ranked_habits
        ]
        rows.sort(key=lambda row: (row["completion_rate"], row["completed"]), reverse=True)
        return super().get_context_data(
            rows=rows, category_choices=Habit.Category.choices, **kwargs
        )


@login_required
def friends_list(request):
    """Your friends, and requests in both directions."""
    user = request.user
    friendships = Friendship.objects.involving(user).select_related("sender", "receiver")
    context = {
        "friends": [
            (friendship, friendship.other_user(user)) for friendship in friendships.accepted()
        ],
        "incoming_requests": friendships.pending().filter(receiver=user),
        "outgoing_requests": friendships.pending().filter(sender=user),
    }
    return render(request, "social/friends_list.html", context)


@require_POST
@login_required
def send_friend_request(request, username):
    receiver = get_object_or_404(User, username=username)
    existing = Friendship.objects.between(request.user, receiver).first()

    if receiver == request.user:
        messages.error(request, "You can't send a friend request to yourself!")
    elif existing and existing.status == Friendship.Status.PENDING:
        messages.info(request, f"You already have a pending request with {username}")
    elif existing and existing.status == Friendship.Status.ACCEPTED:
        messages.info(request, f"You're already friends with {username}! 🎉")
    elif existing and existing.blocks_request_from(request.user):
        messages.error(request, f"Cannot send friend request to {username}")
    else:
        if existing:
            existing.delete()  # declined earlier; start afresh, possibly in the other direction
        Friendship.objects.create(sender=request.user, receiver=receiver)
        messages.success(request, f"Friend request sent to {username}! 🤝")

    return redirect("social:dashboard", username=username)


@require_POST
@login_required
def handle_friend_request(request, friendship_id, action):
    """Accept or decline (`action`) a request somebody sent you."""
    requests = request.user.received_friendships.pending()
    friendship = get_object_or_404(requests, pk=friendship_id)
    sender = friendship.sender.username
    if action == "accept":
        friendship.accept()
        messages.success(request, f"You are now friends with {sender}! 🎉")
    else:
        friendship.decline()
        messages.info(request, f"Friend request from {sender} declined")
    return redirect("social:dashboard", username=request.user.username)


@require_POST
@login_required
def unfriend(request, friendship_id):
    friendships = Friendship.objects.involving(request.user).accepted()
    friendship = get_object_or_404(friendships, pk=friendship_id)
    friend = friendship.other_user(request.user).username
    friendship.delete()
    messages.success(request, f"You are no longer friends with {friend}")
    return redirect("social:dashboard", username=request.user.username)
