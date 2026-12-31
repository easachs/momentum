"""Template helpers available in any template after `{% load ui %}` (think ApplicationHelper)."""

import markdown as markdown_lib
import nh3
from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from core.icons import ICONS

register = template.Library()


@register.simple_tag
def icon(name, css_class="h-5 w-5"):
    """Draw an icon: `{% icon "heart" "h-5 w-5 text-green-600" %}`.

    The names are in `core/icons.py`. An icon is drawn in the current text colour.

    Screen readers skip icons, so a link or button showing nothing else needs an `aria-label`.
    """
    return format_html(
        '<svg class="{}" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">'
        '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="{}"/></svg>',
        css_class,
        ICONS[name],
    )


@register.filter
def markdown(text):
    """Render Markdown as HTML: `{{ summary.content|markdown }}`.

    The result is sanitised because the text comes from a language model whose prompt contains
    user-written habit names, and friends can read the result.
    """
    return mark_safe(nh3.clean(markdown_lib.markdown(text or "")))
