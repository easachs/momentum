"""Top-level routes (the project's `config/routes.rb`).

Each app defines its own routes and is mounted here under a prefix. To see every route, visit any
unknown URL with DEBUG on: the 404 page lists them.
"""

from allauth.account.decorators import secure_admin_login
from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from core.views import home

# The admin's own login page asks for a password, which nobody here has. Send people through Google
# instead. They still need `is_staff` to get in.
admin.site.login = secure_admin_login(admin.site.login)

urlpatterns = [
    path("", home, name="root"),
    path("accounts/", include("allauth.urls")),
    path("admin/", admin.site.urls),
    path("apps/", include("applications.urls")),
    path("books/", include("books.urls")),
    path("habits/", include("habits.urls")),
    path("nutrition/", include("nutrition.urls")),
]

if settings.DEBUG:
    from debug_toolbar.toolbar import debug_toolbar_urls

    urlpatterns += [
        *debug_toolbar_urls(),
        path("__reload__/", include("django_browser_reload.urls")),
    ]

# Must stay last: it contains /<username>/, which matches any single-segment path.
urlpatterns += [path("", include("social.urls"))]
