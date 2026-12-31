"""Asks OpenAI for a short, encouraging summary of how somebody's habits and job search are going."""

import logging

import openai
from django.conf import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are an encouraging AI assistant that helps users track their habits and job search "
    "progress. Provide insights, encouragement, and suggestions in a friendly tone. "
    "Format your response in markdown."
)

INSTRUCTIONS = """\
Please provide:
1. A brief summary of overall progress (both habits and job search)
2. Achievements to celebrate
3. Suggestions for improvement
4. A motivational quote related to their journey
Avoid clarifying questions or using emojis."""


class SummaryError(Exception):
    """No summary could be made. The message is safe to show to the user."""


def create_summary(user):
    """Generate a summary and save it. Raises SummaryError if that isn't possible."""
    if not settings.OPENAI_API_KEY:
        raise SummaryError("AI insights are not set up on this server.")
    if not user.habits.exists():
        raise SummaryError("Add a habit first, so there is something to look at.")

    client = openai.OpenAI(api_key=settings.OPENAI_API_KEY, timeout=60)
    try:
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_prompt(user)},
            ],
        )
    except openai.OpenAIError as error:
        # The details can reveal account information, so they go to the log and not to the user.
        logger.exception("OpenAI request failed")
        raise SummaryError("The AI service is not responding. Please try again later.") from error

    return user.ai_summaries.create(content=response.choices[0].message.content)


def build_prompt(user):
    """Describe the user's habits and applications in plain text, followed by what we want back."""
    lines = [f"Analyze the following habits and progress for {user.username}:", ""]
    for habit in user.habits.prefetch_related("completions"):
        lines += [
            f"- {habit.name} ({habit.category})",
            f"  * Frequency: {habit.frequency}",
            f"  * Current streak: {habit.current_streak()}",
        ]
    if total := user.applications.count():
        lines += [
            "",
            "Job Search Status:",
            f"- Total Applications: {total}",
            f"- Active Applications: {user.applications.active().count()}",
        ]
    return "\n".join([*lines, "", INSTRUCTIONS])
