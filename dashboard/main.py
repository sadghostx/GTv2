from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import os

from dashboard.routers import channels, category, language_roles
from dashboard import bot_client

app = FastAPI(title="Ghost Translate Dashboard")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

app.include_router(channels.router, prefix="/api/channels", tags=["channels"])
app.include_router(category.router, prefix="/api/category", tags=["category"])
app.include_router(language_roles.router, prefix="/api/language-roles", tags=["language-roles"])


@app.get("/")
async def home(request: Request):
    health = await bot_client.bot_health()
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "bot_status": health},
    )


@app.get("/setup")
async def setup_page(request: Request):
    health = await bot_client.bot_health()
    return templates.TemplateResponse(
        "setup.html",
        {"request": request, "bot_status": health},
    )


@app.get("/api/health")
async def health():
    bot = await bot_client.bot_health()
    return {"dashboard": "ok", "bot": bot}


@app.get("/api/guilds")
async def guilds():
    return {"guilds": await bot_client.list_guilds()}
