# Momentum: guide for contributors and coding agents

Momentum is a homegrown habit tracker with trophies, a leaderboard and friends, plus a job-application
tracker, a reading list and a food/weight log. It is a server-rendered Django app: Postgres, Tailwind,
Google sign-in, and an optional OpenAI "insights" button.

This file is the source of truth for how the code is organised and why. `README.md` covers setup.

## Commands

```bash
honcho start                      # web server + Tailwind watcher (see Procfile)
pytest                            # full suite, in parallel, against a throwaway Postgres database
pytest habits -k streak           # one app / one topic
pytest --cov                      # with coverage
ruff check . && ruff format .     # lint + format (think RuboCop)
python manage.py makemigrations   # after changing a model
python manage.py migrate
python manage.py shell            # models are auto-imported, like `rails console`
```

Before committing: `ruff check .`, `ruff format --check .`, `pytest`, and
`python manage.py makemigrations --check` must all pass.

## Where things live

| Path            | What it owns                                                                          |
| --------------- | ------------------------------------------------------------------------------------- |
| `momentum/`     | Project config: `settings.py`, `settings_test.py`, `urls.py`                          |
| `momentum/templates/` | Shared templates: `base.html`, `layouts/` (page skeletons), `components/` (partials) |
| `core/`         | Shared Python: CRUD base views, base form, abstract model, template tags              |
| `habits/`       | Habits, completions, streaks, analytics, AI insights                                  |
| `applications/` | Job applications, their status history, and contacts                                  |
| `books/`        | Reading list                                                                          |
| `nutrition/`    | Food log and weigh-ins                                                                |
| `social/`       | Dashboard, friendships, trophies, leaderboard                                         |
| `theme/`        | Tailwind config and the source stylesheet                                             |
| `conftest.py`   | Fixtures shared by every test                                                         |

Every feature app has the same shape, so once you know one you know them all:

```
books/
  models.py      the data and its rules
  forms.py       which fields are editable, and how they are presented
  views.py       request in, response out, nothing else
  urls.py        routes
  admin.py       /admin/ registration
  templates/books/book_{list,detail,form,confirm_delete}.html
  tests/         factories.py, test_models.py, test_views.py, ...
```

Logic that spans several models gets a plain module named after what it does: `habits/analytics.py`,
`habits/ai_summary.py`, `social/badges.py`. These are functions, not `SomethingService` classes.

### Which app may import which

`core` imports no feature app. `habits`, `applications`, `books` and `nutrition` do not import each other
or `social`. `social` sits on top and may import from any of them. When something in a lower app should
have a social effect (finishing a habit earns a trophy), `social/signals.py` listens for it.

## Coming from Rails

| Rails                                   | Here                                                                |
| --------------------------------------- | ------------------------------------------------------------------- |
| `config/routes.rb`                      | `momentum/urls.py`, which includes each app's `urls.py`             |
| Controller                              | `views.py` (yes, really)                                            |
| View / partial / layout                 | template / `{% include %}` / `{% extends %}`                        |
| `current_user.books.find(params[:id])`  | `OwnedDetailView` (`core/views.py`)                                 |
| `current_user.books.build(book_params)` | `OwnedCreateView`                                                   |
| Strong parameters + `form_with`         | `ModelForm`: `Meta.fields` is the permit list                       |
| `redirect_to @book`                     | `Book.get_absolute_url`                                             |
| `scope :pending, -> { ... }`            | a method on a `QuerySet` subclass, e.g. `FriendshipQuerySet`        |
| `enum :status`                          | `models.TextChoices`                                                |
| `t.timestamps`                          | `core.models.TimestampedModel`                                      |
| `validates :name, uniqueness: { scope: :user_id }` | `UniqueConstraint` on the model                          |
| Validations run on every `save`          | they run in forms and the admin only; `save()` skips them           |
| `after_commit` callback / notification  | signal receiver (`social/signals.py`)                               |
| `includes(:completions)`                | `prefetch_related("completions")`                                   |
| View helper                             | template tag or filter (`core/templatetags/ui.py`)                  |
| `db/schema.rb`                          | no equivalent: `models.py` is the schema, migrations are generated  |
| `config/environments/test.rb`           | `momentum/settings_test.py`                                         |
| FactoryBot / RSpec `let`                | `factory_boy` / pytest fixtures                                     |

## Conventions

**Convention over configuration.** Django's generic views look for `<app>/<model>_<action>.html` by
default. Name templates that way and never set `template_name` on a CRUD view.

**Thin views, rich models.** A view filters, authorises and picks a template. Questions about one record
("what is the current streak?") are methods on the model. Reusable queries are queryset methods.

**Everything belongs to a user.** Views over user data must inherit from the `Owned*View` classes in
`core/views.py`. They require login and scope the queryset, so someone else's record is a 404. Add every
new route to `core/tests/test_access_control.py`.

**State changes are POST.** Never a link. Use a small `<form>` with `{% csrf_token %}` and a button.

**Per-user uniqueness** is a `UniqueConstraint` with a `violation_error_message`. `OwnedModelForm` turns
it into a normal form error.

**Dates.** "Today" is `timezone.localdate()`. Never `date.today()`, `timezone.now().date()` or
`some_datetime.date()`: those give the UTC day, which is already tomorrow on a Denver evening.

**Templates.** Reach for `momentum/templates/components/` before writing markup, `{% icon "name" %}` before
pasting an SVG, and the `btn`/`card`/`link` classes in `theme/static_src/src/styles.css` before repeating a
string of utilities. Tailwind only ships class names it can find as complete literals, so never build one
(`bg-{{ color }}-100`). Class names living in Python must be in a file listed in `tailwind.config.js`.

**Comments.** A docstring says why something exists or what would surprise you. Every module with logic in it
starts with one; boilerplate (`admin.py`, `apps.py`, `forms.py`, `urls.py`) and anything whose name says it
all can go without. Don't narrate what the next line plainly does. In templates use `{# one line #}` or
`{% comment %}` (after `{% extends %}`), which are stripped, not `<!-- ... -->`, which reaches the browser.

**Keep it simple.** Three similar lines beat a premature abstraction. Delete dead code; git remembers it.

## Domain rules worth knowing

- A habit is measured in **periods**: a day for daily habits, a Monday-to-Sunday week for weekly ones.
  Streaks, completion rates and "is it done?" are all derived from periods (`habits/models.py`).
- A **current streak** counts back from the current period, so it reads 0 until today's check-in is done.
- **Badges are permanent.** Breaking a streak or deleting a habit never takes one away. Checking for badges
  is idempotent, so it is always safe to do again.
- A **trophy** is what people see: a family of badges, showing the best one earned (`social/badges.py`).
- **Dashboards are private** to their owner and accepted friends. The leaderboard shows every user.
- After a friend request is **declined**, only the person who declined can open a new one.

## Tests

pytest style: plain functions, bare `assert`, fixtures from `conftest.py`, records from each app's
`tests/factories.py`. Prefer testing through the client over testing internals. Freeze time with
`freezegun` whenever the result depends on the date. Tests never touch the network. A bug fix starts with a
test that fails.

## Git

Small commits, each of which passes the suite, titled `Type: what changed` with one of `Feat`, `Fix`,
`Refactor`, `Test`, `Style`, `Docs`, `Setup`. Say why in the body when the diff doesn't. Never commit `.env`.
