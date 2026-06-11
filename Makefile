.PHONY: seed install test check-integrations api web

seed:
	python3 backend/scripts/generate_seed.py

install:
	python3 -m pip install -e "./backend[dev]"
	cd frontend && npm install

test:
	cd backend && pytest
	cd frontend && npm run lint
	cd frontend && npm run build

check-integrations:
	cd backend && ../.venv/bin/python scripts/check_integrations.py

api:
	cd backend && uvicorn app.main:app --reload --port 8000

web:
	cd frontend && npm run dev
