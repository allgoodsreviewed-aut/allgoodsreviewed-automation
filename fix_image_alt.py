import json
import os
import re
import sys
import requests
import time
from base64 import b64encode

sys.stdout.reconfigure(encoding='utf-8')

script_dir = os.path.dirname(os.path.abspath(__file__))
config_path = os.path.join(script_dir, 'config.json')

with open(config_path, 'r') as f:
    config = json.load(f)

WP_URL = config['wp_url'].rstrip('/')
USERNAME = config['username']
APP_PASSWORD = config['app_password']

token = b64encode(f"{USERNAME}:{APP_PASSWORD}".encode()).decode()
HEADERS = {
    'Authorization': f'Basic {token}',
    'Content-Type': 'application/json'
}


def parse_frontmatter(content):
    match = re.match(r'^---\n(.*?)\n---\n', content, re.DOTALL)
    if not match:
        return {}
    frontmatter = {}
    for line in match.group(1).split('\n'):
        if ':' in line:
            key, _, value = line.partition(':')
            frontmatter[key.strip()] = value.strip()
    return frontmatter


def main():
    ok = 0
    skipped = 0
    errors = 0

    print("AllGoodsReviewed — Fix Image Alt Text")
    print("=" * 45)

    md_files = []
    for root, _, files in os.walk(os.path.join(script_dir, 'posts')):
        for file in sorted(files):
            if file.endswith('.md'):
                md_files.append(os.path.join(root, file))

    print(f"Found {len(md_files)} post files.\n")

    for filepath in sorted(md_files):
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        meta = parse_frontmatter(content)
        slug = meta.get('slug', '')
        keyphrase = meta.get('keyphrase', '')

        if not slug or not keyphrase:
            print(f"  [skip] {os.path.basename(filepath)} — no slug or keyphrase")
            skipped += 1
            continue

        # Find post in WordPress
        r = requests.get(
            f"{WP_URL}/wp-json/wp/v2/posts?slug={slug}&status=any&per_page=1",
            headers=HEADERS,
            timeout=15
        )
        if r.status_code != 200:
            print(f"  [error] {slug} — API error {r.status_code}")
            errors += 1
            continue

        posts = r.json()
        if not posts:
            print(f"  [skip] {slug} — not found in WordPress")
            skipped += 1
            continue

        media_id = posts[0].get('featured_media', 0)
        if not media_id:
            print(f"  [skip] {slug} — no featured image")
            skipped += 1
            continue

        # Patch alt text and title on the media item
        patch = requests.post(
            f"{WP_URL}/wp-json/wp/v2/media/{media_id}",
            headers=HEADERS,
            json={'alt_text': keyphrase, 'title': keyphrase},
            timeout=15
        )
        if patch.status_code in [200, 201]:
            print(f"  [ok] {slug} → \"{keyphrase}\"")
            ok += 1
        else:
            print(f"  [error] {slug} — {patch.status_code}: {patch.text[:200]}")
            errors += 1

        time.sleep(0.3)

    print(f"\nDone: {ok} updated, {skipped} skipped, {errors} errors.")


if __name__ == '__main__':
    main()
