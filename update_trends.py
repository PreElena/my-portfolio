#!/usr/bin/env python3
"""
Ежедневный дайджест трендов в области хранения данных.
Требуется переменная окружения PERPLEXITY_API_KEY.
Создаёт trends.json для portfolio.html.
"""
import os
import re
import json
from datetime import datetime, timezone
from urllib.request import Request, urlopen

API_URL = "https://api.perplexity.ai/search"
def add_why(items):
    lines = [f"{i + 1}. {it['title']} — {it['summary'][:200]}" for i, it in enumerate(items)]
    prompt = (
        "Для каждого материала напиши одну короткую фразу по-русски (до 20 слов): "
        "чем это важно для специалиста по хранению данных. "
        "Верни только JSON-массив строк, по одной на материал, в том же порядке, "
        "без пояснений и без ссылок.\n\n" + "\n".join(lines)
    )
    try:
        resp = post(CHAT_URL, {"effort": "fast", "input": prompt})
        text = resp.get("output_text") or ""
        if not text:
            for out in resp.get("output", []):
                if out.get("type") == "message":
                    for part in out.get("content", []):
                        text += part.get("text", "")
        start, end = text.find("["), text.rfind("]")
        answers = json.loads(text[start:end + 1])
        for item, why in zip(items, answers):
            item["why"] = re.sub(r"\[\d+\]", "", str(why)).strip()
    except Exception as e:
        print(f"Не удалось заполнить why: {e}")
OUTPUT = "trends.json"
PER_TOPIC = 4

QUERIES = [
    ("Облачные хранилища", "object storage cloud storage trends news last 7 days"),
    ("Базы данных", "database data platform trends news last 7 days"),
    ("AI и данные", "vector database RAG data infrastructure trends news last 7 days"),
    ("Инфраструктура", "data storage infrastructure NVMe Ceph backup trends news last 7 days"),
]


def post(url, payload):
    req = Request(
        url,
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['PERPLEXITY_API_KEY']}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode())


def search(query):
    return post(API_URL, {"query": query, "max_results": 8, "recency_filter": "week"})


def normalize(result, topic):
    url = result.get("url") or ""
    parts = url.split("/")
    return {
        "title": result.get("title", "Без названия"),
        "url": url,
        "source": result.get("domain") or (parts[2] if len(parts) > 2 else ""),
        "date": result.get("published_date") or result.get("date") or "",
        "summary": (result.get("snippet") or result.get("text") or "")[:350],
        "topic": topic,
        "why": "",
    }


def add_why(items):
    lines = [f"{i + 1}. {it['title']} — {it['summary'][:200]}" for i, it in enumerate(items)]
    prompt = (
        "Для каждого материала напиши одну короткую фразу по-русски (до 20 слов): "
        "чем это важно для специалиста по хранению данных. "
        "Верни только JSON-массив строк, по одной на материал, в том же порядке, "
        "без пояснений и без ссылок.\n\n" + "\n".join(lines)
    )
    try:
        resp = post(CHAT_URL, {
            "model": "sonar",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
        })
        text = resp["choices"][0]["message"]["content"]
        start, end = text.find("["), text.rfind("]")
        answers = json.loads(text[start:end + 1])
        for item, why in zip(items, answers):
            item["why"] = re.sub(r"\[\d+\]", "", str(why)).strip()
    except Exception as e:
        print(f"Не удалось заполнить why: {e}")


def main():
    if not os.environ.get("PERPLEXITY_API_KEY"):
        raise SystemExit("Установите переменную окружения PERPLEXITY_API_KEY")

    items, seen = [], set()
    for topic, query in QUERIES:
        count = 0
        for result in search(query).get("results", []):
            url = result.get("url", "")
            if not url or url in seen:
                continue
            seen.add(url)
            items.append(normalize(result, topic))
            count += 1
            if count >= PER_TOPIC:
                break

    add_why(items)

    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "items": items,
    }
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Сохранено {len(items)} материалов в {OUTPUT}")


if __name__ == "__main__":
    main()
