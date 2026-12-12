# Perintah Telisik.
# Target backend (setup, dev, migrate, test, check, fmt) ditambahkan bersama
# backend pada Fase 2; sementara hanya fixtures dan seed yang tersedia.

.PHONY: help seed fixtures

help:
	@echo "make seed      muat dan periksa data dummy dari fixtures/"
	@echo "make fixtures  bangkitkan ulang fixtures sintetis"

seed:
	python3 scripts/seed_fixtures.py

fixtures:
	python3 scripts/generate_fixtures.py
