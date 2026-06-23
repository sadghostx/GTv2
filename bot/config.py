"""
Bot configuration.

IMPORTANT: DISCORD_TOKEN must live in your .env file (locally) or in your
hosting platform's environment variable settings (in production). Never
commit a real token to source control. If a token has ever been pasted
into a chat, a file, or a git commit, treat it as compromised and reset
it immediately in the Discord Developer Portal under
Applications -> Your App -> Bot -> Reset Token.
"""

import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError(
        "DISCORD_TOKEN is not set. Add it to your .env file locally, or "
        "to your hosting platform's environment variables in production."
    )

DATABASE_URL = os.getenv("DATABASE_URL")

# Command prefix for any text-based bot commands (slash commands don't need this)
COMMAND_PREFIX = os.getenv("COMMAND_PREFIX", "!")
