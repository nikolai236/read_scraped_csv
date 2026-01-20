#!/usr/bin/env bash
set -euo pipefail

SERVER_URL="http://127.0.0.1:4000"
NEWS_DIR="/Users/nikolai/imerologio/scripts/forex_factory_calendar_news_scraper/news"

for csv in "$NEWS_DIR"/*.csv; do
	echo "▶ Processing: $csv"
	python3 main.py \
		--server_url "$SERVER_URL" \
		--csv_path "$csv"
done