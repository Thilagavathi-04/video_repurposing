# Intelligent Multi-Video Content Repurposing System

End-to-end 6-layer pipeline:
`Video -> TwelveLabs -> Knowledge Base -> Gemini LLM -> N Video Scripts -> Video Generation -> QA & Display Results`

Runs in **`DRY_RUN=true` mode by default** (no external API keys required) using deterministic TwelveLabs & Gemini simulations plus FFmpeg synthetic MP4 generation.

## Quick Start (using `uv` & `npm`)

1. **Install backend dependencies (`uv`)**:
   ```bash
   cd backend && uv sync --dev
   ```
2. **Install frontend dependencies**:
   ```bash
   cd frontend && npm install
   ```
3. **Run tests & build**:
   ```bash
   ./scripts/run_tests.sh
   ```
4. **Start servers & populate sample data**:
   ```bash
   ./scripts/start_server.sh
   ./scripts/populate_sample_data.sh 3
   ```
   - Frontend: http://localhost:5173
   - Backend API Docs: http://localhost:8000/docs
5. **Run evaluation**:
   ```bash
   ./scripts/run_eval.sh 4
   ```
6. **Stop servers**:
   ```bash
   ./scripts/stop_server.sh
   ```

## Docker

```bash
docker compose up --build
```
