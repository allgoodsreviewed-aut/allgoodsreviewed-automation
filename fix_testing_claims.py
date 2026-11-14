"""Replace false first-hand testing claims ("we tested") with honest
review-aggregation wording, on WordPress and in local .md files.

Usage: python fix_testing_claims.py           (dry run)
       python fix_testing_claims.py --apply
"""
import glob
import json
import sys
from base64 import b64encode

import requests

APPLY = '--apply' in sys.argv

FIXES = {
    'best-hair-masks-2026': [
        ('which shows up clearly in before-and-after testing on coarse or curly hair types that need extra richness',
         'and buyers with coarse or curly hair that needs extra richness mention it consistently in their reviews'),
        ('We tested formulas across price points and hair types to find',
         'We analyzed thousands of buyer reviews, expert ratings and ingredient lists across price points and hair types to find'),
    ],
    'best-coffee-makers-for-apartments': [
        ('We tested and researched machines specifically built for small-space living.',
         'We compared specs, expert reviews and thousands of owner reviews to find machines that genuinely suit small-space living.'),
    ],
    'best-under-eye-patches-2026': [
        ('We tested formulas across hydrogel, under-eye mask, and gel-patch types to find',
         'We compared formulas across hydrogel, under-eye mask, and gel-patch types, along with thousands of verified buyer reviews, to find'),
    ],
    'best-cat-scratching-posts-2026': [
        ('We tested and researched the best cat scratching posts of 2026 across',
         'We compared the best cat scratching posts of 2026, and thousands of owner reviews, across'),
    ],
    'best-aquarium-starter-kits-2026': [
        ('We tested filtration performance, build quality, and included equipment across the most popular starter kits',
         "We compared filtration performance, build quality, and included equipment across the most popular starter kits, cross-checking specs against thousands of aquarium owners' reviews,"),
    ],
    'best-facial-rollers-2026': [
        ('We tested rolling technique, cooling retention, and build quality across',
         'We compared cooling retention, build quality, and buyer feedback across'),
    ],
    'best-blenders-for-meal-prep': [
        ('We tested and researched the blenders that actually hold up',
         'We dug through expert reviews and long-term owner feedback to find the blenders that actually hold up'),
    ],
    'best-uv-led-nail-lamps-2026': [
        ('We tested wattage claims, timer presets, sensor reliability, and bead coverage to find',
         'We compared wattage claims, timer presets, sensor reliability, and bead coverage, and checked them against thousands of buyer reviews, to find'),
    ],
    'best-coffee-makers-for-travel': [
        ('We tested across road trips, flights, hotel rooms, and backcountry trails to find the ones worth packing.',
         'We looked at what travelers report after using them on road trips, flights, hotel rooms, and backcountry trails to find the ones worth packing.'),
    ],
    'best-body-groomers-2026': [
        ('We tested the most popular body groomers across skin types and reviewed',
         'We compared the most popular body groomers across skin types and analyzed'),
    ],
    'best-hair-removal-creams-2026': [
        ('better than any other formula we tested', 'better than any other formula we reviewed'),
        ('among the kits we tested', 'among the kits we compared'),
        ('We tested the leading creams across face, legs, bikini area, and sensitive skin to find',
         'We compared the leading creams for face, legs, bikini area, and sensitive skin, drawing on thousands of buyer reviews, to find'),
    ],
    'best-pet-water-fountains-2026': [
        ('We tested filtration, pump noise, capacity, and material across the current market',
         'We compared filtration, pump noise, capacity, and material across the current market, and what pet owners report after months of use,'),
    ],
    'best-dog-toys-2026': [
        ('We tested chew toughness, treat-dispensing mechanics, and durability under real dogs to find',
         'We compared chew toughness, treat-dispensing mechanics, and durability as reported by thousands of dog owners to find'),
    ],
    'best-portable-blenders-for-travel': [
        ('We tested portable blenders across',
         'Drawing on specs and thousands of buyer reviews, we compared portable blenders on'),
    ],
    'best-headphones-for-trail-running': [
        ("the most secure sealed-earbud fit we've tested for trail running",
         "the most secure sealed-earbud fit for trail running in our research, according to runners' reviews"),
    ],
    'best-hiking-boots-for-seniors': [
        ('We tested and researched boots built around those priorities',
         'We analyzed expert reviews and feedback from older hikers to find boots built around those priorities'),
    ],
    'best-mesh-wifi-routers-2026': [
        ('of any mesh system we tested', 'of any mesh system we compared, according to buyer reviews'),
    ],
    'best-electric-shavers-2026': [
        ('We tested the most popular models and reviewed thousands',
         'We compared the most popular models and analyzed thousands'),
    ],
    'best-beard-trimmers-2026': [
        ('We tested the most popular trimmers across beard types and reviewed thousands',
         'We compared the most popular trimmers across beard types and analyzed thousands'),
    ],
    'best-sunscreens-2026': [
        ('We tested dozens of formulas across skin tones and skin types',
         'We compared dozens of formulas, along with dermatologist guidance and thousands of buyer reviews, across skin tones and skin types'),
    ],
}


def main():
    c = json.load(open('config.json'))
    h = {'Authorization': 'Basic ' + b64encode(f"{c['username']}:{c['app_password']}".encode()).decode()}
    total = missing = 0
    for slug, pairs in FIXES.items():
        p = requests.get(f"{c['wp_url']}/wp-json/wp/v2/posts?slug={slug}&context=edit&_fields=id,content",
                         headers=h).json()[0]
        raw = p['content']['raw']
        for old, new in pairs:
            if old in raw:
                raw = raw.replace(old, new)
                total += 1
            else:
                missing += 1
                print(f'  [not found on WP] {slug}: {old[:60]}')
        if APPLY:
            r = requests.post(f"{c['wp_url']}/wp-json/wp/v2/posts/{p['id']}", headers=h,
                              json={'content': raw}, timeout=60)
            print(f"  [{'ok' if r.ok else 'ERROR ' + str(r.status_code)}] {slug}")
        for md in glob.glob(f'posts/*/{slug}.md'):
            text = open(md, encoding='utf-8').read()
            new_text = text
            for old, new in pairs:
                new_text = new_text.replace(old, new)
            if new_text != text and APPLY:
                open(md, 'w', encoding='utf-8').write(new_text)
    print(f"\n{'APPLIED' if APPLY else 'DRY RUN'}: {total} replacements, {missing} not found")


if __name__ == '__main__':
    main()
