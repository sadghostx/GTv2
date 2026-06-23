"""
Small internal HTTP API that runs *inside* the bot process (on a
background thread/task, alongside the Discord gateway connection).

Why this exists: the dashboard is a separate, stateless process and
cannot hold its own discord.Client connection (Discord doesn't support
two simultaneous gateway sessions for one bot token in a way that's
safe or useful here). Instead, actions that require live Discord API
calls with the bot's permissions (creating categories/channels, editing
role permissions) are sent here as plain HTTP requests, and this module
executes them using the bot's already-connected `client`.

Security: this API is protected by a shared secret (INTERNAL_API_SECRET)
that both the bot and dashboard read from the environment. It should
never be exposed publicly - bind it to localhost/internal networking
only, or put it behind your hosting platform's private networking
(Fly.io private networking, Railway internal domains, etc.).
"""

import os
from aiohttp import web

from category_mirror import duplicate_category, restrict_category_to_role

INTERNAL_API_SECRET = os.getenv("INTERNAL_API_SECRET")
INTERNAL_API_PORT = int(os.getenv("INTERNAL_API_PORT", "8081"))


def _check_auth(request: web.Request) -> bool:
    if not INTERNAL_API_SECRET:
        # If no secret is configured, refuse all requests rather than
        # silently running unauthenticated - fail closed, not open.
        return False
    return request.headers.get("X-Internal-Secret") == INTERNAL_API_SECRET


def create_app(client) -> web.Application:
    app = web.Application()

    async def handle_duplicate_category(request: web.Request):
        if not _check_auth(request):
            return web.json_response({"error": "unauthorized"}, status=401)

        data = await request.json()
        result = await duplicate_category(
            client=client,
            guild_id=int(data["guild_id"]),
            source_category_id=int(data["source_category_id"]),
            target_language=data["target_language"],
            language_label=data.get("language_label"),
        )
        status = 400 if "error" in result else 200
        return web.json_response(result, status=status)

    async def handle_restrict_category(request: web.Request):
        if not _check_auth(request):
            return web.json_response({"error": "unauthorized"}, status=401)

        data = await request.json()
        result = await restrict_category_to_role(
            client=client,
            guild_id=int(data["guild_id"]),
            category_id=int(data["category_id"]),
            role_id=int(data["role_id"]),
        )
        status = 400 if "error" in result else 200
        return web.json_response(result, status=status)

    async def handle_list_guilds(request: web.Request):
        if not _check_auth(request):
            return web.json_response({"error": "unauthorized"}, status=401)

        guilds = [
            {"id": str(g.id), "name": g.name, "member_count": g.member_count}
            for g in client.guilds
        ]
        return web.json_response({"guilds": guilds})

    async def handle_list_categories(request: web.Request):
        if not _check_auth(request):
            return web.json_response({"error": "unauthorized"}, status=401)

        guild_id = int(request.query.get("guild_id", 0))
        guild = client.get_guild(guild_id)
        if not guild:
            return web.json_response({"error": "guild not found"}, status=404)

        categories = [
            {
                "id": str(cat.id),
                "name": cat.name,
                "channels": [
                    {"id": str(c.id), "name": c.name} for c in cat.text_channels
                ],
            }
            for cat in guild.categories
        ]
        return web.json_response({"categories": categories})

    async def handle_list_roles(request: web.Request):
        if not _check_auth(request):
            return web.json_response({"error": "unauthorized"}, status=401)

        guild_id = int(request.query.get("guild_id", 0))
        guild = client.get_guild(guild_id)
        if not guild:
            return web.json_response({"error": "guild not found"}, status=404)

        roles = [
            {"id": str(r.id), "name": r.name}
            for r in guild.roles
            if not r.is_default()
        ]
        return web.json_response({"roles": roles})

    async def handle_health(request: web.Request):
        return web.json_response({"status": "ok", "ready": client.is_ready()})

    app.router.add_post("/internal/category/duplicate", handle_duplicate_category)
    app.router.add_post("/internal/category/restrict", handle_restrict_category)
    app.router.add_get("/internal/guilds", handle_list_guilds)
    app.router.add_get("/internal/categories", handle_list_categories)
    app.router.add_get("/internal/roles", handle_list_roles)
    app.router.add_get("/internal/health", handle_health)

    return app


async def start_internal_api(client):
    """Call this once from bot.py's on_ready (or setup_hook) to start serving."""
    app = create_app(client)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", INTERNAL_API_PORT)
    await site.start()
    print(f"[Internal API] listening on port {INTERNAL_API_PORT}")
