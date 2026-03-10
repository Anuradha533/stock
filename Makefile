COMPOSE = docker compose

.PHONY: up down rebuild logs ps restart clean backend-shell db-shell

up:
	$(COMPOSE) up --build

down:
	$(COMPOSE) down

rebuild:
	$(COMPOSE) up --build --force-recreate

logs:
	$(COMPOSE) logs -f --tail=200

ps:
	$(COMPOSE) ps

restart:
	$(COMPOSE) down && $(COMPOSE) up --build

clean:
	$(COMPOSE) down -v --remove-orphans

backend-shell:
	$(COMPOSE) exec backend sh

db-shell:
	$(COMPOSE) exec db psql -U postgres -d stocks
