# Ghost Translate

A Discord bot that mirrors messages between language-specific channels in
real time, plus a dashboard for setting it all up without touching code.

## How it fits together

```
project/
├── bot/            # Discord bot - the only process with a live gateway connection
├── dashboard/       # FastAPI web UI - talks to the bot via its internal API
├── shared/          # SQLAlchemy models + DB session, used by both
└── .env.example
```

The bot and dashboard are two separate deployable services that share one
Postgres database. The dashboard never connects to Discord directly - any
action that needs live Discord data (listing categories, creating channels,
editing role permissions) is sent as an HTTP request to a small internal API
that runs inside the bot process, since the bot is the only thing holding
an actual Discord connection. See `bot/api.py` and `dashboard/bot_client.py`.

## What it does

- **Channel mirroring**: messages posted in a source channel are translated
  and re-posted into linked target channels via webhook, preserving the
  original author's name and avatar. Edits and deletes propagate too.
- **Loop prevention**: every mirrored message is recorded in the database,
  so the bot never re-mirrors a message it created itself.
- **Category mirroring**: duplicate an entire category (and all its
  channels) into a new language section in one action from the dashboard.
- **Language roles + visibility**: map a Discord role (assigned via
  Discord's built-in onboarding screen) to a language, and optionally
  restrict a mirrored category so only that role can see it.
- **Flag reactions**: react to any message with a flag emoji to get an
  on-demand translation reply, independent of channel mirroring.

## Local setup

1. Copy `.env.example` to `.env` and fill in `DATABASE_URL` and
   `DISCORD_TOKEN`. Generate `INTERNAL_API_SECRET` with:
   ```
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
2. Install dependencies for each service:
   ```
   pip install -r bot/requirements.txt
   pip install -r dashboard/requirements.txt
   ```
3. Create the database tables:
   ```
   cd bot && python init_db.py
   ```
4. Run the bot (from the project root, so `shared` is importable):
   ```
   PYTHONPATH=. python bot/bot.py
   ```
5. In a second terminal, run the dashboard:
   ```
   PYTHONPATH=. uvicorn dashboard.main:app --reload --port 8000
   ```
6. Visit `http://localhost:8000`.

## Discord setup

1. Create an application and bot user at
   https://discord.com/developers/applications, copy its token into
   `DISCORD_TOKEN`.
2. Under **Bot**, enable the **Server Members Intent** and
   **Message Content Intent** - the bot needs both.
3. Invite the bot with at least these permissions: Manage Channels,
   Manage Webhooks, Manage Roles, Read Messages, Send Messages,
   Read Message History, Add Reactions.
4. In your server's **Onboarding** settings, create one role per
   language and add them as onboarding role-select options. This is
   how members pick a language when they join, per your requirements -
   the bot doesn't need to build its own role-picker for this.
5. In the dashboard's Setup tab, map each of those roles to a language
   code, then mirror your categories. Restricting a mirrored category to
   its role is what makes each member only see their language's channels.

## Deployment (free, no credit card)

This project is built to run on **Koyeb** (compute, always-on, no card
required at signup) with **Supabase** (Postgres, no card required). Both
the bot and the dashboard ship with a `Dockerfile` already set up for this.

Free-tier limits and signup requirements change over time - confirm
current terms on each platform before deploying, but as of this writing
neither requires a card and Koyeb does not sleep idle services (which
matters here, since Render-style sleep-on-idle breaks a Discord bot's
persistent connection).

### 1. Database (Supabase)

1. Create a project at https://supabase.com.
2. Project Settings -> Database -> Connection string -> copy the URI.
3. Use that as `DATABASE_URL` for both services below.

### 2. Bot (Koyeb)

1. Push this repo to GitHub.
2. In Koyeb, create a new service from the repo, pointing at
   `bot/Dockerfile` as the build method.
3. Set environment variables: `DATABASE_URL`, `DISCORD_TOKEN`,
   `INTERNAL_API_SECRET`.
4. Expose port `8081` (the internal API) if you want the dashboard to
   reach it over a public URL; otherwise use Koyeb's private networking
   between services if available on your plan.
5. Before first boot, run `python init_db.py` once (either locally
   against the Supabase URL, or as a one-off Koyeb job) to create tables.

### 3. Dashboard (Koyeb)

1. Create a second Koyeb service from the same repo, pointing at
   `dashboard/Dockerfile`.
2. Set environment variables: `DATABASE_URL` (same Supabase URL),
   `INTERNAL_API_SECRET` (same value as the bot), and `BOT_INTERNAL_URL`
   (the bot service's URL, including the `8081` port).
3. Deploy. Visit the dashboard's public URL.

## Security notes

- Never commit `.env` or paste a real token/secret anywhere. If a token
  is ever exposed, reset it immediately in the Discord Developer Portal.
- `INTERNAL_API_SECRET` gates the bot's internal API - without it, anyone
  who finds that URL could create channels or edit role permissions in
  your server. Keep it private and don't expose port 8081 publicly unless
  you trust your platform's network isolation.
