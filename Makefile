COMPOSE_DIR = .docker-compose
DC_BE = docker compose -p panlab-backend -f $(COMPOSE_DIR)/docker-compose.backend.yml
DC_INFRA = docker compose --env-file $(COMPOSE_DIR)/.env -p panlab-backend -f $(COMPOSE_DIR)/docker-compose.infra.yml

.PHONY: be be-stop be-attach build build-nc be-build be-build-nc infra format lint test full-check

be:
	$(DC_BE) up -d --build --wait backend-service

be-stop:
	$(DC_BE) stop backend-service

be-attach:
	$(DC_BE) up --build backend-service

build be-build:
	$(DC_BE) build

build-nc be-build-nc:
	$(DC_BE) build --no-cache

infra:
	$(DC_INFRA) up -d --wait db

format lint test:
	$(MAKE) -C services/backend $@

full-check:
	$(MAKE) format
	$(MAKE) lint
	$(MAKE) test
