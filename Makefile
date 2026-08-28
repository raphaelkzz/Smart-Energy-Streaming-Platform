.PHONY: sample test config build up down verify logs

sample:
	python producer/generate_sample_data.py

test:
	python -m unittest discover -s producer/tests -v
	python -m unittest discover -s tests -v

config:
	docker compose config --quiet

build:
	docker compose build producer jobmanager

up: build
	docker compose up -d --no-build

down:
	docker compose down

verify:
	powershell -ExecutionPolicy Bypass -File scripts/verify_stack.ps1

logs:
	docker compose logs -f --tail=200
