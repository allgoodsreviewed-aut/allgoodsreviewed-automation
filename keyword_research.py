import requests
import csv
import time
import os
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

# ── CONFIGURATION ─────────────────────────────────────────────────────────────

CATEGORIES = [
    "running shoes",
    "air fryers",
    "laptops",
    "headphones",
    "robot vacuums",
    "air purifiers",
    "blenders",
    "coffee makers",
    "standing desks",
    "hiking boots",
]

# Prefix templates — {q} will be replaced with the category
PREFIXES = [
    "best {q}",
    "top {q}",
    "cheapest {q}",
    "most durable {q}",
]

# Suffix seeds — appended to "best {q} "
SUFFIXES = [
    "for beginners",
    "for men",
    "for women",
    "for seniors",
    "for kids",
    "for wide feet",
    "for flat feet",
    "for knee pain",
    "for back pain",
    "for overpronation",
    "for marathon",
    "for trail",
    "for gym",
    "for home",
    "for small spaces",
    "for apartments",
    "for large families",
    "for meal prep",
    "for college students",
    "for travel",
    "that last long",
    "reddit",
    "2026",
]

MARKET = "us"
LANGUAGE = "en"
DELAY = 0.3  # seconds between requests (be polite)

# ── GOOGLE SUGGEST API ────────────────────────────────────────────────────────

def get_suggestions(query: str, retries: int = 3) -> list[str]:
    url = "https://suggestqueries.google.com/complete/search"
    params = {
        "q": query,
        "client": "firefox",
        "hl": LANGUAGE,
        "gl": MARKET,
    }
    for attempt in range(retries):
        try:
            r = requests.get(url, params=params, timeout=10)
            r.raise_for_status()
            data = r.json()
            return data[1] if len(data) > 1 else []
        except Exception as e:
            if attempt < retries - 1:
                wait = 5 * (attempt + 1)
                print(f"  [retry {attempt+1}/{retries}] '{query}' — waiting {wait}s...")
                time.sleep(wait)
            else:
                print(f"  [warn] Failed for '{query}': {e}")
    return []


# ── MAIN ──────────────────────────────────────────────────────────────────────

def research_category(category: str) -> list[dict]:
    results = {}

    seeds = []

    # Prefix queries (e.g. "best running shoes", "top running shoes")
    for prefix in PREFIXES:
        seeds.append(prefix.format(q=category))

    # Suffix queries (e.g. "best running shoes for beginners")
    for suffix in SUFFIXES:
        seeds.append(f"best {category} {suffix}")

    for seed in seeds:
        suggestions = get_suggestions(seed)
        for s in suggestions:
            s = s.strip().lower()
            if s not in results and category.lower() in s:
                results[s] = seed  # track which seed found it
        time.sleep(DELAY)

    return [{"query": q, "found_via": seed} for q, seed in results.items()]


def run():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_dir = os.path.join(script_dir, "keyword_research")
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d")
    output_path = os.path.join(output_dir, f"keywords_{timestamp}.csv")

    # Load already-completed categories from existing CSV (resume support)
    done_categories = set()
    existing_rows = []
    if os.path.exists(output_path):
        with open(output_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                existing_rows.append(row)
                done_categories.add(row["category"])
        if done_categories:
            print(f"Resuming — already done: {', '.join(sorted(done_categories))}\n")

    all_results = list(existing_rows)

    for category in CATEGORIES:
        if category in done_categories:
            print(f"Skipping (already done): {category}")
            continue
        print(f"\nResearching: {category}")
        rows = research_category(category)
        for row in rows:
            row["category"] = category
        all_results.extend(rows)
        print(f"  → {len(rows)} unique queries found")

        # Save after each category (incremental)
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["category", "query", "found_via"])
            writer.writeheader()
            writer.writerows(sorted(all_results, key=lambda x: (x["category"], x["query"])))

    print(f"\n✓ Saved {len(all_results)} queries to: keyword_research/keywords_{timestamp}.csv")


if __name__ == "__main__":
    run()
