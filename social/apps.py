from django.apps import AppConfig


class SocialConfig(AppConfig):
    name = "social"

    def ready(self):
        # Importing the module is what connects its receivers.
        from . import signals  # noqa: F401
