"""The template helpers in `core/templatetags/ui.py`."""

import pytest

from core.icons import ICONS
from core.templatetags.ui import icon, markdown


def test_icon_draws_the_named_shape():
    svg = icon("heart", "h-6 w-6 text-green-600")
    assert ICONS["heart"] in svg
    assert 'class="h-6 w-6 text-green-600"' in svg


def test_unknown_icon_fails_loudly():
    with pytest.raises(KeyError):
        icon("unicorn")


def test_markdown_renders_formatting():
    assert "<strong>great</strong>" in markdown("You are doing **great**")


@pytest.mark.parametrize(
    "attack",
    [
        "<script>alert(1)</script>",
        '<img src=x onerror="alert(1)">',
        "[click me](javascript:alert(1))",
    ],
)
def test_markdown_strips_anything_that_could_run_code(attack):
    assert "alert(1)" not in markdown(attack)


def test_markdown_of_nothing_is_empty():
    assert markdown(None) == ""
