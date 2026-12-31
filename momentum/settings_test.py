"""Settings used by pytest (the `config/environments/test.rb` of this project).

Everything here exists to make the suite fast, self-contained and incapable of touching the network.
"""

import os

# Set before importing the real settings so that tests run without a .env file, and so that a real
# OpenAI key in .env can never be used by a test. (load_dotenv does not override existing variables.)
os.environ["DJANGO_SECRET_KEY"] = "not-a-secret"
os.environ["DEBUG"] = "False"
os.environ["GOOGLE_CLIENT_ID"] = "test-client-id"
os.environ["GOOGLE_CLIENT_SECRET"] = "test-client-secret"
os.environ["OPENAI_API_KEY"] = "test-openai-key"

from momentum.settings import *  # noqa: E402, F403

# The default hasher is slow on purpose. Creating a user for nearly every test made it the single
# biggest cost in the suite.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
