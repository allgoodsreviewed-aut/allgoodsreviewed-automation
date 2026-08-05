import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

script_dir = os.path.dirname(os.path.abspath(__file__))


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


def keyphrase_to_heading(keyphrase):
    # Remove trailing year (e.g. "best dog beds 2026" → "best dog beds")
    cleaned = re.sub(r'\s+\d{4}$', '', keyphrase).strip()
    return cleaned.title()


def main():
    updated = 0
    skipped = 0
    no_buying_guide = []

    for root, _, files in os.walk(os.path.join(script_dir, 'posts')):
        for file in sorted(files):
            if not file.endswith('.md'):
                continue
            filepath = os.path.join(root, file)
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            meta = parse_frontmatter(content)
            slug = meta.get('slug', file.replace('.md', ''))
            keyphrase = meta.get('keyphrase', '')

            if not keyphrase:
                print(f"  [skip] {slug} — no keyphrase")
                skipped += 1
                continue

            # Skip if keyphrase already present in an H2
            if re.search(r'^##.*' + re.escape(keyphrase), content, re.MULTILINE | re.IGNORECASE):
                print(f"  [skip] {slug} — keyphrase already in H2")
                skipped += 1
                continue

            heading_text = keyphrase_to_heading(keyphrase)
            new_heading = f'## {heading_text}: How to Choose'

            new_content, count = re.subn(
                r'^## Buying Guide[:\s].*$',
                new_heading,
                content,
                count=1,
                flags=re.MULTILINE
            )

            if count == 0:
                print(f"  [warn] {slug} — no '## Buying Guide' heading found")
                no_buying_guide.append(slug)
                skipped += 1
                continue

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f"  [ok] {slug}")
            print(f"       → \"{new_heading}\"")
            updated += 1

    print(f"\nDone: {updated} updated, {skipped} skipped.")
    if no_buying_guide:
        print(f"\nPosts without '## Buying Guide' — check manually:")
        for s in no_buying_guide:
            print(f"  - {s}")


if __name__ == '__main__':
    main()
