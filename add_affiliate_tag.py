import os
import re

script_dir = os.path.dirname(os.path.abspath(__file__))
TRACKING_ID = "allgoodsrev-20"

def add_tag(url):
    """Add affiliate tag to Amazon URL, replacing any existing tag."""
    # Remove existing tag if present
    url = re.sub(r'[?&]tag=[^&"\'>\s]+', '', url)
    # Add separator and new tag
    if '?' in url:
        return url + f'&tag={TRACKING_ID}'
    else:
        return url + f'?tag={TRACKING_ID}'

updated_files = 0
updated_links = 0

for folder in ['posts', 'pages']:
    folder_path = os.path.join(script_dir, folder)
    if not os.path.exists(folder_path):
        continue
    for root, _, files in os.walk(folder_path):
        for filename in files:
            if not filename.endswith('.md'):
                continue
            filepath = os.path.join(root, filename)
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            amazon_urls = re.findall(r'https://www\.amazon\.com/[^\s\)"\']+', content)
            if not amazon_urls:
                continue

            new_content = re.sub(
                r'(https://www\.amazon\.com/[^\s\)"\']+)',
                lambda m: add_tag(m.group(1)),
                content
            )

            if new_content != content:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                count = len(amazon_urls)
                updated_links += count
                updated_files += 1
                print(f"  [ok] {os.path.relpath(filepath, script_dir)} ({count} link)")

print(f"\nDone: {updated_links} link aggiornati in {updated_files} file.")
