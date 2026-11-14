import hashlib
import json
import os
import re
import sys
import time
import requests
from base64 import b64encode

# Load config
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


def get_categories():
    response = requests.get(f"{WP_URL}/wp-json/wp/v2/categories?per_page=100", headers=HEADERS)
    response.raise_for_status()
    return {cat['slug']: cat['id'] for cat in response.json()}


def parse_frontmatter(content):
    match = re.match(r'^---\n(.*?)\n---\n(.*)$', content, re.DOTALL)
    if not match:
        return {}, content
    frontmatter = {}
    for line in match.group(1).split('\n'):
        if ':' in line:
            key, _, value = line.partition(':')
            frontmatter[key.strip()] = value.strip()
    return frontmatter, match.group(2).strip()


def md_to_html(text):
    # Never fall back to publishing raw markdown: fail loudly instead.
    try:
        import markdown
    except ImportError:
        sys.exit("ERROR: the 'markdown' package is missing. Run: python3 -m pip install markdown requests")
    # Python-Markdown needs a blank line before a list, e.g. after "**What we love:**"
    text = re.sub(r'^(?![ \t]*[-*+] )(?![ \t]*\d+\. )(.+)\n(?=[ \t]*[-*+] )', r'\1\n\n', text, flags=re.M)
    html = markdown.markdown(text, extensions=['tables', 'fenced_code'])
    if re.search(r'^\s*(#{2,} |\*\*|\|---)', html, re.M) or '<p>## ' in html:
        sys.exit("ERROR: markdown conversion looks incomplete (raw markdown in output). Aborting publish.")
    return re.sub(
        r'<a href="(https://www\.amazon\.com/[^"]+)">',
        r'<a href="\1" rel="nofollow sponsored" target="_blank">',
        html
    )


def upload_image(image_url, post_slug, alt_text=None):
    try:
        if image_url.startswith('http'):
            r = requests.get(image_url, timeout=30)
            r.raise_for_status()
            content = r.content
            content_type = r.headers.get('content-type', 'image/jpeg').split(';')[0]
        else:
            # Local file path, relative to the repo root (e.g. images/stock/kitchen/123.jpg)
            local_path = os.path.join(script_dir, image_url)
            with open(local_path, 'rb') as f:
                content = f.read()
            content_type = 'image/png' if image_url.lower().endswith('.png') else 'image/jpeg'
        ext = 'jpg' if 'jpeg' in content_type else content_type.split('/')[-1]
        filename = f"{post_slug}.{ext}"
        media_headers = {
            'Authorization': f'Basic {token}',
            'Content-Disposition': f'attachment; filename="{filename}"',
            'Content-Type': content_type,
        }
        upload_r = requests.post(
            f"{WP_URL}/wp-json/wp/v2/media",
            headers=media_headers,
            data=content,
            timeout=60
        )
        if upload_r.status_code in [200, 201]:
            media_id = upload_r.json()['id']
            if alt_text:
                requests.post(
                    f"{WP_URL}/wp-json/wp/v2/media/{media_id}",
                    headers=HEADERS,
                    json={'alt_text': alt_text, 'title': alt_text},
                    timeout=15
                )
            return media_id
        else:
            print(f"  [warn] Image upload failed: {upload_r.status_code}")
            return None
    except Exception as e:
        print(f"  [warn] Image upload error: {e}")
        return None


def publish_item(filepath, categories_map, force_images=False):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    meta, body = parse_frontmatter(content)

    if not meta.get('title'):
        print(f"  [skip] {filepath} — no title in frontmatter")
        return

    item_type = meta.get('type', 'post')  # 'post' or 'page'
    endpoint = f"{WP_URL}/wp-json/wp/v2/{item_type}s"

    item_data = {
        'title': meta['title'],
        'content': md_to_html(body),
        'status': meta.get('status', 'draft'),
        'comment_status': 'closed',
        'ping_status': 'closed',
    }

    if item_type == 'post':
        category_slug = meta.get('category', '')
        category_id = categories_map.get(category_slug)
        if category_slug and not category_id:
            print(f"  [warn] Category '{category_slug}' not found in WordPress")
        item_data['categories'] = [category_id] if category_id else []

    if meta.get('excerpt'):
        item_data['excerpt'] = meta['excerpt']

    meta_fields = {}
    if meta.get('keyphrase'):
        meta_fields['_yoast_wpseo_focuskw'] = meta['keyphrase']
    if meta.get('excerpt'):
        meta_fields['_yoast_wpseo_metadesc'] = meta['excerpt']
    if meta_fields:
        item_data['meta'] = meta_fields

    if meta.get('date'):
        item_data['date'] = meta['date']

    slug = meta.get('slug', '')

    def do_request(method, url, **kwargs):
        for attempt in range(3):
            try:
                r = method(url, headers=HEADERS, timeout=30, **kwargs)
                return r
            except requests.exceptions.ConnectionError as e:
                if attempt < 2:
                    time.sleep(3 * (attempt + 1))
                else:
                    raise

    image_url = meta.get('image', '').strip()

    if slug:
        item_data['slug'] = slug
        existing = do_request(requests.get, f"{endpoint}?slug={slug}&status=any&per_page=1")
        existing_items = existing.json() if existing.status_code == 200 else []
        if existing_items and isinstance(existing_items, list) and len(existing_items) > 0:
            item_id = existing_items[0]['id']
            # Upload image if post has no featured image, or if force_images is set
            if image_url and (force_images or not existing_items[0].get('featured_media', 0)):
                media_id = upload_image(image_url, slug, alt_text=meta.get('keyphrase') or None)
                if media_id:
                    item_data['featured_media'] = media_id
            response = do_request(requests.post, f"{endpoint}/{item_id}", json=item_data)
            action = "Updated"
        else:
            if image_url:
                media_id = upload_image(image_url, slug or 'post-image', alt_text=meta.get('keyphrase') or None)
                if media_id:
                    item_data['featured_media'] = media_id
            response = do_request(requests.post, endpoint, json=item_data)
            action = "Published"
    else:
        response = do_request(requests.post, endpoint, json=item_data)
        action = "Published"

    if response.status_code in [200, 201]:
        item_url = response.json().get('link', '')
        print(f"  [{action}] [{item_type}] {meta['title']}")
        if item_url:
            print(f"           {item_url}")
    else:
        print(f"  [error] {response.status_code} — {response.text[:300]}")


def file_hash(filepath):
    with open(filepath, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


STATE_FILE = os.path.join(script_dir, 'published_state.json')


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'r') as f:
            return json.load(f)
    return {}


def save_state(state):
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)


def main():
    force = '--force' in sys.argv
    force_images = '--force-images' in sys.argv or force

    print("AllGoodsReviewed — WordPress Publisher")
    print("=" * 45)
    if force:
        print("Mode: FORCE (all files will be processed)\n")
    elif force_images:
        print("Mode: FORCE-IMAGES (images will be re-uploaded)\n")

    print("Connecting to WordPress...")
    try:
        categories = get_categories()
    except Exception as e:
        print(f"Connection error: {e}")
        sys.exit(1)
    print(f"Categories found: {', '.join(categories.keys())}\n")

    state = load_state()

    md_files = []
    for folder in ['pages', 'posts']:
        folder_path = os.path.join(script_dir, folder)
        if os.path.exists(folder_path):
            for root, _, files in os.walk(folder_path):
                for file in files:
                    if file.endswith('.md'):
                        md_files.append(os.path.join(root, file))

    if not md_files:
        print("No .md files found in pages/ or posts/ folders.")
        sys.exit(1)

    to_process = []
    skipped = 0
    for filepath in sorted(md_files):
        key = os.path.relpath(filepath, script_dir)
        content_hash = file_hash(filepath)
        if not force and state.get(key) == content_hash:
            skipped += 1
        else:
            to_process.append((filepath, key, content_hash))

    print(f"Found {len(md_files)} file(s): {len(to_process)} to process, {skipped} unchanged (skipped).\n")

    if not to_process:
        print("Nothing to do. Use --force to reprocess all files.")
        return

    for filepath, key, content_hash in to_process:
        print(f"Processing: {key}")
        try:
            publish_item(filepath, categories, force_images=force_images)
            state[key] = content_hash
            save_state(state)
        except Exception as e:
            print(f"  [error] {e}")

    print("\nDone!")


if __name__ == '__main__':
    main()
