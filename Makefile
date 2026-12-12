# Perintah Telisik.
# Target backend (setup, dev, migrate, test, fmt) ditambahkan bersama
# backend pada Fase 2; sementara frontend dan fixtures sudah tersedia.

.PHONY: help seed fixtures check frontend-setup frontend-dev frontend-check

help:
	@echo "make seed            muat dan periksa data dummy dari fixtures/"
	@echo "make fixtures        bangkitkan ulang fixtures sintetis"
	@echo "make frontend-setup  pasang dependensi frontend dengan npm ci"
	@echo "make frontend-dev    jalankan frontend di port 3000"
	@echo "make frontend-check  lint, typecheck, uji, dan build frontend"
	@echo "make check           alias frontend-check sampai backend tersedia"

seed:
	python3 scripts/seed_fixtures.py

fixtures:
	python3 scripts/generate_fixtures.py

frontend-setup:
	cd frontend && npm ci

frontend-dev:
	cd frontend && npm run dev

frontend-check:
	cd frontend && npm run lint
	cd frontend && npm run typecheck
	cd frontend && npm test
	cd frontend && npm run build

check: frontend-check
