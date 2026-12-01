#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$(readlink -f "$0")")"

open_browser=true
case "${1:-}" in
  "") ;;
  --no-browser) open_browser=false ;;
  -h|--help)
    printf 'Usage: ./home.sh [--no-browser]\n\nStarts the existing CleanTaminator Docker Compose stack.\n'
    exit 0
    ;;
  *)
    printf 'Unknown option: %s\nUsage: ./home.sh [--no-browser]\n' "$1" >&2
    exit 2
    ;;
esac

if [[ ! -f .env ]]; then
  printf 'Missing .env. Initialize local credentials first with: ./init-local.sh\n' >&2
  exit 1
fi

printf 'Starting CleanTaminator…\n'
docker compose up -d --build
printf '\nHome Assistant: http://localhost:8123\nGrafana:         http://localhost:3000/d/cleantaminator-purifier/cleantaminator\nInfluxDB:        http://localhost:8086\n\n'
docker compose ps

if [[ "$open_browser" == true ]]; then
  if command -v xdg-open >/dev/null 2>&1; then
    xdg-open 'http://localhost:3000/d/cleantaminator-purifier/cleantaminator' >/dev/null 2>&1 &
  else
    printf '\nNo xdg-open found; open the Grafana link above in your browser.\n'
  fi
fi
