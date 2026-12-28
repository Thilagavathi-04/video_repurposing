from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import get_settings
from app.providers.gemini import _mask_key

logger = logging.getLogger(__name__)

settings = get_settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_directories()
    logger.info(
        "Server configuration: dry_run=%s, twelvelabs_api_key=%s, gemini_api_key=%s, reasoning_model=%s, video_model=%s",
        settings.dry_run,
        _mask_key(settings.twelvelabs_api_key),
        _mask_key(settings.gemini_api_key),
        settings.gemini_reasoning_model,
        settings.gemini_video_model,
    )
    yield


app = FastAPI(
    title="Intelligent Multi-Video Content Repurposing API",
    version="0.3.0",
    description="Video -> TwelveLabs -> Knowledge Base -> Gemini LLM -> N Scripts -> Video Generation -> QA",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
