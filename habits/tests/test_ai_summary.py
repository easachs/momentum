"""The AI insights module, with OpenAI replaced by a fake. Nothing here uses the network."""

from types import SimpleNamespace
from unittest import mock

import openai
import pytest
from django.urls import reverse

from applications.tests.factories import ApplicationFactory
from habits.ai_summary import SummaryError, build_prompt, create_summary

from .factories import HabitFactory

URL = reverse("habits:generate_ai_summary")


@pytest.fixture
def ask_openai():
    """The API call, answering "**Nice** work". Set `side_effect` to make it fail instead."""
    message = SimpleNamespace(content="**Nice** work")
    reply = SimpleNamespace(choices=[SimpleNamespace(message=message)])
    with mock.patch("habits.ai_summary.openai.OpenAI") as client:
        create = client.return_value.chat.completions.create
        create.return_value = reply
        yield create


def test_prompt_describes_habits(user):
    HabitFactory(user=user, name="Run", done=[0, 1])
    prompt = build_prompt(user)
    assert "progress for alex" in prompt
    assert "- Run (health)\n  * Frequency: daily\n  * Current streak: 2" in prompt
    assert "Job Search" not in prompt


def test_prompt_mentions_the_job_search_if_there_is_one(user):
    for status in ["applied", "interviewing", "rejected"]:
        ApplicationFactory(user=user, status=status)
    prompt = build_prompt(user)
    assert "- Total Applications: 3" in prompt
    assert "- Active Applications: 2" in prompt


def test_create_summary_asks_the_configured_model_and_saves_the_reply(user, ask_openai, settings):
    settings.OPENAI_MODEL = "some-model"
    HabitFactory(user=user)
    summary = create_summary(user)
    assert user.ai_summaries.get() == summary
    assert summary.content == "**Nice** work"
    assert ask_openai.call_args.kwargs["model"] == "some-model"


def test_nothing_is_sent_without_habits(user, ask_openai):
    with pytest.raises(SummaryError, match="Add a habit first"):
        create_summary(user)
    ask_openai.assert_not_called()


def test_works_without_an_api_key_configured(user, ask_openai, settings):
    settings.OPENAI_API_KEY = None
    with pytest.raises(SummaryError, match="not set up"):
        create_summary(user)
    ask_openai.assert_not_called()


def test_endpoint_returns_html(auth_client, user, ask_openai):
    HabitFactory(user=user)
    assert auth_client.post(URL).json() == {"content": "<p><strong>Nice</strong> work</p>"}


def test_endpoint_does_not_leak_error_details(auth_client, user, ask_openai):
    ask_openai.side_effect = openai.OpenAIError("Incorrect API key provided: sk-secret")
    HabitFactory(user=user)
    response = auth_client.post(URL)
    assert response.status_code == 503
    assert response.json() == {"error": "The AI service is not responding. Please try again later."}
    assert not user.ai_summaries.exists()


def test_endpoint_is_post_only(auth_client):
    assert auth_client.get(URL).status_code == 405
