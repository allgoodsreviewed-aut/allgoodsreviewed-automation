import os
import re

script_dir = os.path.dirname(os.path.abspath(__file__))

# Build post map by category
posts_by_category = {}

for folder in ['kitchen', 'electronics', 'home-garden', 'sport-outdoors', 'beauty-personal-care', 'pet-supplies']:
    folder_path = os.path.join(script_dir, 'posts', folder)
    if not os.path.exists(folder_path):
        continue
    posts_by_category[folder] = []
    for filename in sorted(os.listdir(folder_path)):
        if not filename.endswith('.md'):
            continue
        filepath = os.path.join(folder_path, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        title_match = re.search(r'^title:\s*(.+)$', content, re.MULTILINE)
        slug_match = re.search(r'^slug:\s*(.+)$', content, re.MULTILINE)
        if title_match and slug_match:
            posts_by_category[folder].append({
                'title': title_match.group(1).strip(),
                'slug': slug_match.group(1).strip(),
                'path': filepath,
            })

# Cross-category links (1 per post)
cross_links = {
    'kitchen':              ('Electronics', '/best-robot-vacuums-2026/', 'Best Robot Vacuums of 2026'),
    'electronics':          ('Sport & Outdoors', '/best-fitness-trackers-2026/', 'Best Fitness Trackers of 2026'),
    'home-garden':          ('Kitchen', '/best-coffee-makers-2026/', 'Best Coffee Makers of 2026'),
    'sport-outdoors':       ('Electronics', '/best-smartwatches-2026/', 'Best Smartwatches of 2026'),
    'beauty-personal-care': ('Electronics', '/best-wireless-headphones-2026/', 'Best Wireless Headphones of 2026'),
    'pet-supplies':         ('Home & Garden', '/best-vacuum-cleaners-2026/', 'Best Vacuum Cleaners of 2026'),
}

updated = 0

for folder, posts in posts_by_category.items():
    n = len(posts)
    for i, post in enumerate(posts):
        with open(post['path'], 'r', encoding='utf-8') as f:
            content = f.read()

        if '## Related Reviews' in content:
            continue

        # Pick 3 posts from same category (neighbours in sorted list, wrapping around)
        related = [posts[(i + 1) % n], posts[(i + 2) % n], posts[(i - 1) % n]]
        # Remove duplicates (when category has < 4 posts)
        seen = set()
        unique_related = []
        for r in related:
            if r['slug'] != post['slug'] and r['slug'] not in seen:
                seen.add(r['slug'])
                unique_related.append(r)

        section = "\n\n---\n\n## Related Reviews\n\n"
        for r in unique_related[:3]:
            section += f"- [{r['title']}](/{r['slug']}/)\n"

        # Add cross-category link
        if folder in cross_links:
            cat_label, url, title = cross_links[folder]
            section += f"- [{title}]({url})\n"

        # Insert before "## How We Chose" or append
        if '## How We Chose' in content:
            content = content.replace('\n## How We Chose', section + '\n## How We Chose', 1)
        else:
            content += section

        with open(post['path'], 'w', encoding='utf-8') as f:
            f.write(content)
        updated += 1

print(f"Done: {updated} post aggiornati con link interni.")
