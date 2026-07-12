FROM python:3.12-slim

WORKDIR /tests
COPY . .

# Idles so docker compose exec can drive scenarios/chaos scripts interactively.
CMD ["sleep", "infinity"]
