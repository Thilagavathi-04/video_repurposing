# Changelog

All notable changes to the **Intelligent Multi-Video Content Repurposing System** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.7.2] - 2026-12-28

### Fixed
- Updated default Gemini models in `.env`, `.env.example`, and `backend/app/config.py` from deprecated `gemini-2.5-pro` / `gemini-2.5-flash` to `gemini-3.5-flash` / `gemini-3.5-flash-lite`, and resolved relative data/config paths against `REPO_ROOT`.
- Added async `asyncio.to_thread` execution, masked API key usage logging, and Gemini multimodal video-understanding fallback (`analyze_video_timeline`) in `backend/app/providers/gemini.py`.
- Added masked `TWELVELABS_API_KEY` logging and graceful fallback to Gemini multimodal / dry-run analysis on TwelveLabs API errors (e.g., 401 invalid/expired key) in `backend/app/providers/twelvelabs.py`.
- Added startup configuration logging in `backend/app/main.py` to surface active `DRY_RUN` mode, masked API keys, and model names.

## [0.7.1] - 2026-12-28

### Fixed
- Resolved `.env` lookup in `backend/app/config.py` to always read from the repository root `.env` regardless of working directory.
- Added TwelveLabs v1.3 task polling (`GET /tasks/{task_id}`) and structured JSON segment parsing in `backend/app/providers/twelvelabs.py`.
- Added Pydantic `response_schema` for Gemini opportunity discovery and `operations.get` polling for Gemini Veo video generation in `backend/app/providers/gemini.py`.
- Added `ffprobe` media inspection in `backend/app/pipeline/ingestion.py` and real `ffmpeg` source-video clipping in `DryRunVideoGenerator` (`backend/app/providers/dry_run.py`) so uploaded videos produce real cropped 9:16 clips instead of blank frames.

## [0.7.0] - 2026-12-28

### Added
- Frontend chatbot-style upload & session history persisted in `localStorage` (`frontend/src/storage/history.ts`, `frontend/src/components/HistorySidebar.tsx`).
- Direct file upload support (`uploadAndRunJob` in `frontend/src/api/client.ts`) alongside sample runs, with `+ New`, per-session delete, and clear-history controls in `frontend/src/App.tsx`.

## [0.6.0] - 2026-12-28

### Added
- Dockerfiles for `uv`-powered FastAPI backend (`backend/Dockerfile`), Nginx-served React frontend (`frontend/Dockerfile`, `frontend/nginx.conf`), and `docker-compose.yml`.
- Lifecycle and verification scripts (`scripts/start_server.sh`, `scripts/stop_server.sh`, `scripts/populate_sample_data.sh`, `scripts/run_tests.sh`, `scripts/run_eval.sh`) and `README.md`.

## [0.5.0] - 2026-12-28

### Added
- React + TypeScript + Vite dashboard (`frontend/`) featuring pipeline execution stepper, sample video selector, generated videos & scripts grid with HTML5 MP4 playback, Knowledge Base explorer, Evaluation & Uniqueness dashboard, and an accessible native `<dialog>` QA/evidence inspector modal.

## [0.4.0] - 2026-12-28

### Added
- Automated dry-run pytest suite (`backend/tests/`) covering configuration, ingestion validation, 6-layer pipeline execution, uniqueness replacement, evaluation metrics, and FastAPI endpoints.
- Managed Python dependencies and virtual environment with `uv` (`backend/uv.lock`).

## [0.3.0] - 2026-12-28

### Added
- FastAPI REST server (`backend/app/main.py`) and endpoints (`backend/app/api/routes.py`) for health checks, sample catalog, job creation/upload, sample population, job inspection, and MP4 artifact streaming.

## [0.2.0] - 2026-12-28

### Added
- Portfolio & video-level evaluation framework (`backend/app/evaluation/evaluator.py`) measuring information coverage, content diversity, marginal information value, factual fidelity, duration fit rate, and operational reliability.

## [0.1.0] - 2026-12-28

### Added
- Environment configuration templates (`.env.example`, `.env.dryrun`) with `DRY_RUN=true` default.
- Application and prompt YAML configurations (`config/app.yaml`, `config/prompts.yaml`).
- Python backend project managed with `uv` (`backend/pyproject.toml`, `backend/requirements.txt`).
- Pydantic domain contracts (`backend/app/models/contracts.py`, `backend/app/models/api.py`) covering all 6 architecture layers.
- SQLite job persistence and versioned artifact store (`backend/app/storage/db.py`, `backend/app/storage/artifacts.py`).
- TwelveLabs, Google Gemini, and deterministic dry-run provider adapters (`backend/app/providers/`).
- Six-layer pipeline modules and central stateful orchestrator (`backend/app/pipeline/`).
