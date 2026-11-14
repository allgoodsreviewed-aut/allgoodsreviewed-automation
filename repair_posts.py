"""Repair posts published as raw markdown, fix pros/cons lists, trash -N duplicates.

Usage: python repair_posts.py            (dry run)
       python repair_posts.py --apply    (write changes to WordPress)
"""
import json
import os
import re
import sys

sys.argv, _args = sys.argv[:1], sys.argv[1:]
import publish  # noqa: E402  (reuses config, HEADERS, md_to_html)

APPLY = '--apply' in _args
WP, H = publish.WP_URL, publish.HEADERS
import requests  # noqa: E402

LOG = []


def fetch_all():
    posts, page = [], 1
    while True:
        r = requests.get(f"{WP}/wp-json/wp/v2/posts", headers=H, timeout=60, params={
            'per_page': 100, 'page': page, 'context': 'edit', 'status': 'publish',
            '_fields': 'id,slug,date,title,categories,excerpt,meta,content'})
        if r.status_code != 200 or not r.json():
            break
        posts += r.json()
        page += 1
    return posts


def is_markdown(raw):
    return bool(re.search(r'^(## |\*\*|\|---)', raw, re.M))


LIST_RE = re.compile(r'<p>((?:(?!</p>).)*?)\n((?:- [^\n]*(?:\n|(?=</p>)))+)</p>', re.S)


def fix_html_lists(raw):
    def repl(m):
        items = [i[2:].strip() for i in m.group(2).strip().split('\n') if i.startswith('- ')]
        lis = '\n'.join(f'<li>{i}</li>' for i in items)
        return f'<p>{m.group(1)}</p>\n<ul>\n{lis}\n</ul>'
    return LIST_RE.sub(repl, raw)


def save_local(p, cats, html_source_md):
    cat = next((cats[c] for c in p['categories'] if c in cats), 'uncategorized')
    meta = p.get('meta') or {}
    fm = [
        '---',
        f"title: {p['title']['raw']}",
        f"slug: {p['slug']}",
        f"keyphrase: {meta.get('_yoast_wpseo_focuskw', '')}",
        f"category: {cat}",
        'status: publish',
        f"date: {p['date']}",
        f"excerpt: {p['excerpt']['raw'].strip()}",
        '---',
        '',
    ]
    os.makedirs(os.path.join('posts', cat), exist_ok=True)
    path = os.path.join('posts', cat, p['slug'] + '.md')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(fm) + html_source_md.strip() + '\n')
    return path


def main():
    os.chdir(publish.script_dir)
    cats = {c['id']: c['slug'] for c in requests.get(
        f"{WP}/wp-json/wp/v2/categories?per_page=100", headers=H).json()}
    posts = fetch_all()
    slugs = {p['slug'] for p in posts}
    dups = [p for p in posts if re.search(r'-\d$', p['slug'])
            and re.sub(r'-\d$', '', p['slug']) in slugs]
    canon = [p for p in posts if p not in dups]
    print(f"Posts: {len(posts)} | canonical: {len(canon)} | duplicates: {len(dups)}")

    md_fixed = list_fixed = 0
    for p in canon:
        raw = p['content']['raw']
        if is_markdown(raw):
            new = publish.md_to_html(raw)
            kind = 'markdown'
        else:
            new = fix_html_lists(raw)
            kind = 'lists'
            if new == raw:
                continue
        if APPLY:
            r = requests.post(f"{WP}/wp-json/wp/v2/posts/{p['id']}", headers=H,
                              json={'content': new}, timeout=60)
            ok = r.status_code == 200
            if kind == 'markdown' and ok:
                save_local(p, cats, raw)
        else:
            ok = True
        md_fixed += kind == 'markdown'
        list_fixed += kind == 'lists'
        print(f"  [{'ok' if ok else 'ERROR'}] {kind:8} {p['slug']}")

    for p in dups:
        if APPLY:
            r = requests.delete(f"{WP}/wp-json/wp/v2/posts/{p['id']}", headers=H, timeout=60)
            ok = r.status_code == 200
        else:
            ok = True
        print(f"  [{'ok' if ok else 'ERROR'}] trash    {p['slug']}")

    print(f"\n{'APPLIED' if APPLY else 'DRY RUN'}: markdown repaired {md_fixed}, "
          f"lists fixed {list_fixed}, duplicates trashed {len(dups)}")


if __name__ == '__main__':
    main()
