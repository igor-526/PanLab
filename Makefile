COMPOSE_DIR = .docker-compose
DC_BE = docker compose -p panlab-backend -f $(COMPOSE_DIR)/docker-compose.backend.yml
DC_FE = docker compose -p panlab-frontend -f $(COMPOSE_DIR)/docker-compose.frontend.yml
DC_INFRA = docker compose --env-file $(COMPOSE_DIR)/.env -p panlab-backend -f $(COMPOSE_DIR)/docker-compose.infra.yml

.PHONY: be be-stop be-attach build build-nc be-build be-build-nc infra format lint test full-check
.PHONY: fe fe-stop fe-attach fe-build fe-build-nc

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
	$(MAKE) -C services/frontend $@

full-check:
	$(MAKE) format
	$(MAKE) lint
	$(MAKE) test

fe:
	$(DC_FE) up -d --build --wait frontend-service

fe-stop:
	$(DC_FE) stop frontend-service

fe-attach:
	$(DC_FE) up --build frontend-service

fe-build:
	$(DC_FE) build

fe-build-nc:
	$(DC_FE) build --no-cache
