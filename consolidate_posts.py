"""Consolidate near-duplicate 'for-X' posts into their main guide.

1. Installs/updates a Code Snippets snippet with 301 redirects (old slug -> target).
2. Trashes the redirected posts on WordPress.
3. Cleans internal links in the remaining posts (WP + local .md):
   - list items linking to a removed post are dropped
   - inline links are pointed to the target (or unwrapped if that is the post itself)
4. Removes the local .md files of the redirected posts.

Usage: python consolidate_posts.py [--apply]
"""
import glob
import json
import os
import re
import sys
from base64 import b64encode

import requests

APPLY = '--apply' in sys.argv
SNIPPET_NAME = 'AllGoodsReviewed - Consolidation redirects'

TARGETS = {
    'best-hiking-boots-2026': [
        'best-hiking-boots-for-women-with-wide-feet', 'best-hiking-boots-for-men-with-flat-feet',
        'best-hiking-boots-for-kids', 'best-hiking-boots-for-overpronation',
        'best-hiking-boots-for-men-with-wide-feet', 'best-hiking-boots-for-knee-pain',
        'best-hiking-boots-for-kids-with-wide-feet', 'best-hiking-boots-for-flat-feet',
        'best-hiking-boots-for-back-pain'],
    'best-running-shoes-2026': [
        'best-running-shoes-for-wide-feet', 'best-running-shoes-for-kids',
        'best-running-shoes-for-plantar-fasciitis', 'best-running-shoes-for-college-students',
        'best-running-shoes-for-overpronation', 'best-running-shoes-for-heel-strikers',
        'best-running-shoes-for-flat-feet', 'best-running-shoes-for-back-pain'],
    'best-wireless-headphones-2026': [
        'best-headphones-for-beginners', 'best-headphones-for-marathon-runners',
        'best-headphones-for-trail-running', 'best-headphones-for-gym',
        'best-headphones-for-college-students'],
    'best-headphones-for-kids': [
        'best-headphones-for-kids-with-sensory-issues', 'best-headphones-for-kids-at-concerts',
        'best-headphones-for-kids-on-planes'],
    'best-air-fryers-2026': [
        'best-air-fryers-for-meal-prep', 'best-air-fryers-for-large-families',
        'best-air-fryers-for-apartments', 'best-air-fryers-for-college-students'],
    'best-coffee-makers-2026': [
        'best-coffee-makers-for-apartments', 'best-coffee-makers-for-travel',
        'best-coffee-makers-for-small-spaces', 'best-coffee-makers-for-college-students'],
    'best-laptops-2026': ['best-laptops-for-kids'],
    'best-blenders-2026': [
        'best-blenders-for-meal-prep', 'best-blenders-for-apartments',
        'best-blenders-for-kids', 'best-blenders-for-college-students'],
    'best-air-purifiers-2026': [
        'best-air-purifiers-for-apartments', 'best-air-purifiers-for-kids',
        'best-air-purifiers-for-kids-with-asthma'],
    'best-standing-desks-2026': ['best-standing-desks-for-small-spaces'],
}
REDIRECTS = {old: new for new, olds in TARGETS.items() for old in olds}

c = json.load(open('config.json'))
W = c['wp_url']
H = {'Authorization': 'Basic ' + b64encode(f"{c['username']}:{c['app_password']}".encode()).decode()}

LINK_RE = r'(?:https?://(?:www\.)?allgoodsreviewed\.com)?/{slug}/?'


def snippet_code():
    pairs = ',\n        '.join(f"'{o}' => '{n}'" for o, n in sorted(REDIRECTS.items()))
    return (
        "add_action( 'template_redirect', function () {\n"
        "    $map = array(\n"
        f"        {pairs},\n"
        "    );\n"
        "    $path = trim( (string) parse_url( $_SERVER['REQUEST_URI'], PHP_URL_PATH ), '/' );\n"
        "    if ( isset( $map[ $path ] ) ) {\n"
        "        wp_redirect( home_url( '/' . $map[ $path ] . '/' ), 301 );\n"
        "        exit;\n"
        "    }\n"
        "}, 1 );\n")


def clean_html(raw, own_slug):
    for old, new in REDIRECTS.items():
        link = LINK_RE.format(slug=re.escape(old))
        raw = re.sub(rf'\s*<li>\s*<a href="{link}"[^>]*>.*?</a>\s*</li>', '', raw, flags=re.S)
        if new == own_slug:
            raw = re.sub(rf'<a href="{link}"[^>]*>(.*?)</a>', r'\1', raw, flags=re.S)
        else:
            raw = re.sub(rf'href="{link}"', f'href="/{new}/"', raw)
    return raw


def clean_md(text, own_slug):
    for old, new in REDIRECTS.items():
        link = LINK_RE.format(slug=re.escape(old))
        text = re.sub(rf'^[ \t]*[-*] \[[^\]]*\]\({link}\)[ \t]*\n', '', text, flags=re.M)
        if new == own_slug:
            text = re.sub(rf'\[([^\]]*)\]\({link}\)', r'\1', text)
        else:
            text = re.sub(rf'\]\({link}\)', f'](/{new}/)', text)
    return text


def main():
    posts = []
    for pg in range(1, 5):
        r = requests.get(f'{W}/wp-json/wp/v2/posts', headers=H, params={
            'per_page': 100, 'page': pg, 'context': 'edit', '_fields': 'id,slug,content'})
        if not (r.ok and r.json()):
            break
        posts += r.json()
    by_slug = {p['slug']: p for p in posts}
    missing = [s for s in list(REDIRECTS) + list(TARGETS) if s not in by_slug]
    print(f'Posts: {len(posts)} | to redirect: {len(REDIRECTS)} | missing slugs: {missing}')
    if missing and APPLY:
        sys.exit('Aborting: some slugs are missing.')

    # 1. redirect snippet
    snippets = requests.get(f'{W}/wp-json/code-snippets/v1/snippets', headers=H).json()
    existing = next((s for s in snippets if s['name'] == SNIPPET_NAME), None)
    body = {'name': SNIPPET_NAME, 'code': snippet_code(), 'scope': 'front-end', 'active': True,
            'desc': 'Generated by consolidate_posts.py - 301 redirects for merged posts.'}
    if APPLY:
        if existing:
            r = requests.post(f"{W}/wp-json/code-snippets/v1/snippets/{existing['id']}", headers=H, json=body)
        else:
            r = requests.post(f'{W}/wp-json/code-snippets/v1/snippets', headers=H, json=body)
        print('snippet:', r.status_code, r.json().get('active') if r.ok else r.text[:300])
        if not r.ok:
            sys.exit('Aborting: snippet failed.')

    # 2. clean internal links in remaining posts
    changed = 0
    for p in posts:
        if p['slug'] in REDIRECTS:
            continue
        raw = p['content']['raw']
        new = clean_html(raw, p['slug'])
        if new != raw:
            changed += 1
            if APPLY:
                r = requests.post(f"{W}/wp-json/wp/v2/posts/{p['id']}", headers=H, json={'content': new}, timeout=60)
                if not r.ok:
                    print('  [ERROR]', p['slug'], r.status_code)
    print('posts with links cleaned:', changed)

    # 3. trash redirected posts
    if APPLY:
        for slug in REDIRECTS:
            r = requests.delete(f"{W}/wp-json/wp/v2/posts/{by_slug[slug]['id']}", headers=H)
            if not r.ok:
                print('  [ERROR trash]', slug, r.status_code)

    # 4. local files
    md_changed = removed = 0
    for path in glob.glob('posts/*/*.md'):
        slug = os.path.splitext(os.path.basename(path))[0]
        if slug in REDIRECTS:
            removed += 1
            if APPLY:
                os.remove(path)
            continue
        text = open(path, encoding='utf-8').read()
        new = clean_md(text, slug)
        if new != text:
            md_changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print(f'local: {removed} files removed, {md_changed} files with links cleaned')
    print('APPLIED' if APPLY else 'DRY RUN')


if __name__ == '__main__':
    main()
