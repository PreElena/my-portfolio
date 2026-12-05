#!/usr/bin/env python3
"""
Сбор свежих статей с Хабра (https://habr.com/ru/articles/) через официальную RSS-ленту.
API-ключ не нужен, используется только стандартная библиотека Python.
Каждая статья получает оценку релевантности по словам-маркерам (название > теги > описание).
Результат накапливается в habr.json (до MAX_ITEMS статей).
"""
import html
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen

FEED_URL = "https://habr.com/ru/rss/articles/"
OUTPUT = "habr.json"
MAX_ITEMS = 100
SUMMARY_LEN = 350
MIN_SCORE = 4

# Вес слова: 2 - сильный маркер темы, 1 - общее слово.
# Слово ищется с начала слова (основа), поэтому "данны" найдёт "данные", "данных".
STEMS = {
    "lakehouse": 2, "data lake": 2, "озер": 1, "data governance": 2, "lineage": 2,
    "метаданн": 2, "каталог данн": 2, "качеств данн": 2, "data quality": 2,
    "data mesh": 2, "data product": 2, "clickhouse": 2, "greenplum": 2, "postgres": 2,
    "kafka": 2, "spark": 2, "iceberg": 2, "delta lake": 2, "debezium": 2, "airflow": 2,
    "dbt": 2, "ceph": 2, "erasure": 2, "бэкап": 1, "резервн": 1, "субд": 2,
    "dwh": 2, "хранилищ": 1, "хранени": 1, "базы данн": 2, "баз данн": 2, "данны": 1,
    "векторн": 2, "ии-агент": 1, "ai-агент": 1, "mcp": 1, "семантическ": 2, "онтолог": 2,
    "архитектур": 1, "банк": 1, "маскирован": 2, "kubernetes": 1,
}
# Короткие слова ищутся целиком, чтобы не ловить "fragment" по "rag".
WORDS = {"etl": 2, "elt": 2, "cdc": 2, "mdm": 2, "rag": 2, "llm": 1, "s3": 2, "sql": 1, "olap": 2}

DC_CREATOR = "{http://purl.org/dc/elements/1.1/}creator"


def fetch_feed():
    req = Request(FEED_URL, headers={"User-Agent": "Mozilla/5.0 (portfolio-bot)"})
    with urlopen(req, timeout=60) as response:
        return response.read()


def clean(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text).replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def parse(xml_bytes):
    root = ET.fromstring(xml_bytes)
    items = []
    for node in root.iter("item"):
        link = (node.findtext("link") or "").strip().split("?")[0]
        if not link:
            continue
        summary = clean(node.findtext("description"))
        summary = re.sub(r"\s*(Читать далее|Под кат)\s*$", "", summary)
        if len(summary) > SUMMARY_LEN:
            summary = summary[:SUMMARY_LEN].rsplit(" ", 1)[0] + "…"
        try:
            date = parsedate_to_datetime(node.findtext("pubDate")).astimezone(timezone.utc).isoformat()
        except Exception:
            date = ""
        items.append({
            "title": clean(node.findtext("title")) or "Без названия",
            "url": link,
            "author": (node.findtext(DC_CREATOR) or "").strip(),
            "date": date,
            "tags": [clean(c.text) for c in node.findall("category") if c.text],
            "summary": summary,
        })
    return items


def _patterns():
    result = []
    for stem, weight in STEMS.items():
        result.append((stem, weight, re.compile(r"(?<!\w)" + re.escape(stem), re.I)))
    for word, weight in WORDS.items():
        result.append((word, weight, re.compile(r"(?<!\w)" + re.escape(word) + r"(?!\w)", re.I)))
    return result


PATTERNS = _patterns()


def score(item):
    fields = [(item["title"], 3), (" ".join(item["tags"]), 2), (item["summary"], 1)]
    total, matched = 0, []
    for name, weight, pattern in PATTERNS:
        best = max((mult for text, mult in fields if pattern.search(text)), default=0)
        if best:
            total += weight * best
            matched.append(name)
    return total, matched


def load_existing():
    try:
        with open(OUTPUT, encoding="utf-8") as f:
            return json.load(f).get("items", [])
    except Exception:
        return []


def main():
    fresh = []
    for item in parse(fetch_feed()):
        item["score"], item["matched"] = score(item)
        if item["score"] >= MIN_SCORE:
            fresh.append(item)

    old = load_existing()
    merged = {it["url"]: it for it in old}
    merged.update({it["url"]: it for it in fresh})
    items = sorted(merged.values(), key=lambda it: it.get("date", ""), reverse=True)[:MAX_ITEMS]

    if items == old:
        print("Новых статей нет, файл не меняется")
        return

    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": FEED_URL,
        "items": items,
    }
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Найдено подходящих: {len(fresh)}, всего в {OUTPUT}: {len(items)}")


if __name__ == "__main__":
    main()
