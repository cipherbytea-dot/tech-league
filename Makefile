# Perintah Telisik.
# Target backend tersedia sejak subfase 2.1. Perintah dev dan migrate
# ditambahkan saat titik masuk FastAPI dan migrasi Alembic dibuat.

.PHONY: help setup seed seed-demo replay-demo fixtures dev migrate test fmt check \
	backend-setup backend-dev backend-test backend-check backend-fmt \
	frontend-setup frontend-dev frontend-check

help:
	@echo "make setup           pasang dependensi backend dan frontend"
	@echo "make dev             migrasi lalu jalankan backend port 8000 dan frontend port 3000"
	@echo "make migrate         jalankan migrasi Alembic"
	@echo "make seed            muat dan periksa data dummy dari fixtures/"
	@echo "make seed-demo       muat akun, proyek, run, dan event demo sintetis"
	@echo "make replay-demo     putar ulang event demo dengan jeda"
	@echo "make fixtures        bangkitkan ulang fixtures sintetis"
	@echo "make test            jalankan seluruh uji backend"
	@echo "make fmt             rapikan kode backend dan frontend"
	@echo "make check           ruff, pytest, ESLint, tsc, dan build frontend"
	@echo "make frontend-dev    jalankan frontend di port 3000"
	@echo "make frontend-check  lint, typecheck, uji, dan build frontend"

setup: backend-setup frontend-setup

backend-setup:
	cd backend && uv sync

dev: migrate
	@if ss -ltn 2>/dev/null | grep -qE ':8000[[:space:]]'; then \
		echo "Port 8000 sudah dipakai. Hentikan server backend lain lalu ulangi."; \
		exit 1; \
	fi
	@if ss -ltn 2>/dev/null | grep -qE ':3000[[:space:]]'; then \
		echo "Port 3000 sudah dipakai. Hentikan server frontend lain lalu ulangi."; \
		exit 1; \
	fi
	@backend_pid=; frontend_pid=; \
	cleanup() { \
		if [ -n "$$backend_pid" ]; then kill "$$backend_pid" 2>/dev/null || true; fi; \
		if [ -n "$$frontend_pid" ]; then kill "$$frontend_pid" 2>/dev/null || true; fi; \
	}; \
	trap cleanup INT TERM EXIT; \
	(cd backend && uv run uvicorn app.main:app --reload --port 8000) & backend_pid=$$!; \
	(cd frontend && npm run dev) & frontend_pid=$$!; \
	wait

migrate:
	cd backend && uv run alembic upgrade head

backend-dev:
	cd backend && uv run uvicorn app.main:app --reload --port 8000

frontend-setup:
	cd frontend && npm ci

test: backend-test

backend-test:
	cd backend && uv run pytest -q

backend-check:
	cd backend && uv run ruff check .
	cd backend && uv run ruff format --check .

backend-fmt:
	cd backend && uv run ruff format .
	cd backend && uv run ruff check --fix .

fmt: backend-fmt
	cd frontend && npm run lint -- --fix

frontend-dev:
	cd frontend && npm run dev

frontend-check:
	cd frontend && npm run lint
	cd frontend && npm run typecheck
	cd frontend && npm test
	cd frontend && npm run build

check: backend-check backend-test frontend-check

seed:
	python3 scripts/seed_fixtures.py

seed-demo:
	cd backend && uv run python ../scripts/seed_demo_run.py

replay-demo:
	cd backend && uv run python ../scripts/replay_run_events.py

fixtures:
	python3 scripts/generate_fixtures.py
