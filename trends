#!/usr/bin/env python3
"""
Ежедневный дайджест трендов в области хранения данных.
Требуется переменная окружения PERPLEXITY_API_KEY.
Создаёт trends.json для portfolio.html.
"""
import os
import json
from datetime import datetime, timezone
from urllib.request import Request, urlopen

API_URL = "https://api.perplexity.ai/search"
OUTPUT = "trends.json"
MAX_ITEMS = 18

QUERIES = [
    ("Облачные хранилища", "object storage cloud storage trends news last 7 days"),
    ("Базы данных", "database data platform trends news last 7 days"),
    ("AI и данные", "vector database RAG data infrastructure trends news last 7 days"),
    ("Инфраструктура", "data storage infrastructure NVMe Ceph backup trends news last 7 days"),
]

def search(query):
    payload = json.dumps({
        "query": query,
        "max_results": 8,
        "recency_filter": "week"
    }).encode()
    req = Request(
        API_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {os.environ['PERPLEXITY_API_KEY']}",
            "Content-Type": "application/json"
        },
        method="POST"
    )
    with urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode())

def normalize(result, topic):
    return {
        "title": result.get("title", "Без названия"),
        "url": result.get("url", ""),
        "source": result.get("domain") or (result.get("url") or "").split("/")[2] if result.get("url") else "",
        "date": result.get("published_date") or result.get("date") or "",
        "summary": (result.get("snippet") or result.get("text") or "")[:350],
        "topic": topic,
        "why": ""
    }

def main():
    api_key = os.environ.get("PERPLEXITY_API_KEY")
    if not api_key:
        raise SystemExit("Установите переменную окружения PERPLEXITY_API_KEY")

    items, seen = [], set()
    for topic, query in QUERIES:
        response = search(query)
        for result in response.get("results", []):
            url = result.get("url", "")
            if not url or url in seen:
                continue
            seen.add(url)
            items.append(normalize(result, topic))

    items = items[:MAX_ITEMS]
    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "items": items
    }
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Сохранено {len(items)} материалов в {OUTPUT}")

if __name__ == "__main__":
    main()
