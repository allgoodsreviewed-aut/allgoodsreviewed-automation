import csv
import os
import re
import glob
import sys

sys.stdout.reconfigure(encoding='utf-8')

# ── PRIORITY SCORING ──────────────────────────────────────────────────────────

PRIORITY_RULES = [
    # (score, list of keywords that must appear in the query)
    (10, ["knee pain"]),
    (10, ["back pain"]),
    (10, ["plantar fasciitis"]),
    (10, ["overpronation"]),
    (10, ["flat feet"]),
    (10, ["wide feet"]),
    (10, ["heel striker"]),
    (9,  ["seniors"]),
    (9,  ["over 50"]),
    (9,  ["over 60"]),
    (9,  ["college student"]),
    (9,  ["plus size"]),
    (9,  ["kids"]),
    (8,  ["vs "]),
    (8,  ["trail"]),
    (8,  ["marathon"]),
    (8,  ["gym"]),
    (8,  ["travel"]),
    (8,  ["small space"]),
    (8,  ["apartment"]),
    (8,  ["large famil"]),
    (8,  ["meal prep"]),
    (8,  ["that last"]),
    (8,  ["most durable"]),
    (7,  ["for beginners"]),
    (5,  ["reddit"]),
    (4,  ["2026"]),
    (3,  ["for men"]),
    (3,  ["for women"]),
]


def score_query(query: str) -> int:
    q = query.lower()
    for score, keywords in PRIORITY_RULES:
        if all(k in q for k in keywords):
            return score
    return 2  # default


# ── READ EXISTING KEYPHRASES ──────────────────────────────────────────────────

def get_existing_keyphrases(script_dir: str) -> set[str]:
    keyphrases = set()
    for folder in ["posts", "pages"]:
        pattern = os.path.join(script_dir, folder, "**", "*.md")
        for filepath in glob.glob(pattern, recursive=True):
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
            match = re.search(r"^keyphrase:\s*(.+)$", content, re.MULTILINE)
            if match:
                keyphrases.add(match.group(1).strip().lower())
    return keyphrases


def is_duplicate(query: str, existing: set[str]) -> bool:
    q = query.lower()
    for existing_kp in existing:
        # Exact match
        if q == existing_kp:
            return True
        # One contains the other (e.g. "best running shoes" vs "best running shoes 2026")
        if existing_kp in q and len(existing_kp) > 15:
            return True
    return False


# ── LOAD LATEST KEYWORD CSV ───────────────────────────────────────────────────

def load_latest_csv(script_dir: str) -> list[dict]:
    csv_dir = os.path.join(script_dir, "keyword_research")
    files = sorted(glob.glob(os.path.join(csv_dir, "keywords_*.csv")), reverse=True)
    if not files:
        print("No keyword CSV found. Run keyword_research.py first.")
        return []
    latest = files[0]
    print(f"Using: {os.path.basename(latest)}\n")
    rows = []
    with open(latest, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


# ── MAIN ──────────────────────────────────────────────────────────────────────

def run():
    script_dir = os.path.dirname(os.path.abspath(__file__))

    rows = load_latest_csv(script_dir)
    if not rows:
        return

    existing = get_existing_keyphrases(script_dir)
    print(f"Existing keyphrases in posts: {len(existing)}\n")

    # Filter duplicates and score
    candidates = []
    for row in rows:
        query = row["query"].strip().lower()
        if not is_duplicate(query, existing):
            candidates.append({
                "category": row["category"],
                "query": query,
                "score": score_query(query),
            })

    # Deduplicate: remove queries that are just "base query + generic suffix"
    NOISE_SUFFIXES = [" men", " women", " reddit", " 2026", " 2025", " uk", " us",
                      " amazon", " walmart", " review", " reviews"]

    def base_query(q):
        for suffix in NOISE_SUFFIXES:
            if q.endswith(suffix):
                return q[:-len(suffix)].strip()
        return q

    # Keep only the shortest version when multiple queries share the same base
    base_seen = {}
    deduped = []
    for c in candidates:
        base = base_query(c["query"])
        if base not in base_seen:
            base_seen[base] = True
            deduped.append(c)
    candidates = deduped

    # Sort by score desc, then category, then query
    candidates.sort(key=lambda x: (-x["score"], x["category"], x["query"]))

    # Filter: show only score >= 6 by default, unless --all is passed
    import sys
    show_all = "--all" in sys.argv
    min_score = 1 if show_all else 5
    visible = [c for c in candidates if c["score"] >= min_score]

    # Print shortlist
    print(f"{'SCORE':<6} {'CATEGORY':<20} {'QUERY'}")
    print("-" * 70)
    for c in visible:
        marker = "🔴" if c["score"] >= 9 else "🟡" if c["score"] >= 7 else "🟢"
        print(f"  {c['score']:<4} {c['category']:<20} {marker} {c['query']}")

    if not show_all:
        hidden = len(candidates) - len(visible)
        print(f"\n  (+ {hidden} low-priority queries hidden — use --all to show them)")

    print(f"\nTotal candidates: {len(candidates)} (from {len(rows)} queries, {len(rows) - len(candidates)} already covered)")

    # Save shortlist CSV
    output_path = os.path.join(script_dir, "keyword_research", "shortlist.csv")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["score", "category", "query"])
        writer.writeheader()
        writer.writerows(candidates)
    print(f"Shortlist saved to: keyword_research/shortlist.csv")


if __name__ == "__main__":
    run()
