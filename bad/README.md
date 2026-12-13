# Blum Proprietary Algorithmic Trading Platform — Backend (`bad`)

Modular monolithic FastAPI backend for the proprietary Indian algorithmic trading platform.

## Local Development

1. Copy `.env.example` to `.env` and fill in local credentials (never commit `.env`):
   ```bash
   cp .env.example .env
   ```
2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -e ".[dev]"
   ```
3. Run tests:
   ```bash
   pytest
   ```
4. Start the full stack with Docker Compose:
   ```bash
   docker compose up --build
   ```
