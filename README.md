# Momentum

A habit tracker with streaks, trophies and friends, which grew a job-application tracker, a food log and a
reading list. Built with Django, Postgres and Tailwind CSS.

![The dashboard, with habit statistics by category](docs/screenshots/dashboard.jpg)

## What it does

**Habits.** Daily or weekly, in three categories. Check them off, build a streak, and see how often you
really do the things you say you do.

![The habit list, with streaks and check-off buttons](docs/screenshots/habits.jpg)

**Trophies and friends.** Badges for streaks, completions, job-hunting milestones and making a friend.
Friends can see each other's dashboards, and everybody meets on the leaderboard.

![AI insights and the trophy shelf](docs/screenshots/trophies.jpg)

**Job applications.** Each application from wishlist to offer, with its due date, notes and status history,
plus the people you met along the way.

![The application list](docs/screenshots/applications.jpg)

**And also** a food and weight log, a reading list, and an optional "Get Insights" button that asks OpenAI
for a pep talk about your progress.

## Setup

You need Python 3.12 or newer, Node 16 or newer, and Postgres running locally.

1. Get the code and install the Python packages:

   ```bash
   git clone https://github.com/easachs/momentum.git
   cd momentum
   python -m venv env
   source env/bin/activate
   pip install -r requirements-dev.txt
   ```

2. Create your settings file, then fill it in. Every setting is explained inside.

   ```bash
   cp .env.example .env
   ```

   Signing in goes through Google, so you need an OAuth client from the
   [Google Cloud console](https://console.cloud.google.com/apis/credentials). Its redirect URI is
   `http://localhost:8000/accounts/google/login/callback/`.

3. Create the database and install Tailwind:

   ```bash
   createdb momentum
   python manage.py migrate
   python manage.py tailwind install
   ```

4. Start the web server and the Tailwind watcher together, and open <http://localhost:8000>:

   ```bash
   honcho start
   ```

To use `/admin/`, sign in once and then make yourself an administrator:

```bash
python manage.py shell -c "User.objects.filter(email='you@example.com').update(is_staff=True, is_superuser=True)"
```

## Development

```bash
pytest                            # tests (Postgres must be running; no .env needed)
ruff check . && ruff format .     # lint and format
```

[AGENTS.md](AGENTS.md) is the guide to the code: where things live, the conventions, the domain rules, and
a Rails-to-Django dictionary. Read it before changing anything, whether you are a person or a coding agent.

| App             | What it owns                                             |
| --------------- | -------------------------------------------------------- |
| `core/`         | Shared views, forms and template tags                    |
| `habits/`       | Habits, streaks, statistics, AI insights                 |
| `applications/` | Job applications and contacts                            |
| `books/`        | Reading list                                             |
| `nutrition/`    | Food and weight log                                      |
| `social/`       | Dashboard, friends, trophies, leaderboard                |
| `theme/`        | Tailwind                                                 |
| `momentum/`     | Settings, routes, and the templates every app shares     |
