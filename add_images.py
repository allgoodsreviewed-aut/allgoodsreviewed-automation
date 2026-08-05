import os
import re

script_dir = os.path.dirname(os.path.abspath(__file__))

def pexels(photo_id):
    return f"https://images.pexels.com/photos/{photo_id}/pexels-photo-{photo_id}.jpeg?auto=compress&cs=tinysrgb&w=800&h=500&dpr=1"

IMAGE_MAP = {
    # Kitchen
    "best-air-fryers-2026":       pexels(35285814),
    "best-blenders-2026":         pexels(19599327),
    "best-coffee-makers-2026":    pexels(6132642),
    "best-food-processors-2026":  pexels(30238394),
    "best-instant-pots-2026":     pexels(35041655),
    "best-knife-sets-2026":       pexels(16442854),
    "best-rice-cookers-2026":     pexels(35041642),
    "best-stand-mixers-2026":     pexels(6996337),
    "best-toaster-ovens-2026":    pexels(13334793),
    # Electronics
    "best-bluetooth-speakers-2026":    pexels(9767549),
    "best-external-hard-drives-2026":  pexels(15882042),
    "best-laptops-2026":               pexels(13751210),
    "best-monitors-2026":              pexels(439803),
    "best-printers-2026":              pexels(11833899),
    "best-robot-vacuums-2026":         pexels(844874),
    "best-smart-tvs-2026":             pexels(5202917),
    "best-smartphones-2026":           pexels(215581),
    "best-smartwatches-2026":          pexels(31406903),
    "best-tablets-2026":               pexels(28706026),
    "best-webcams-2026":               pexels(7172701),
    "best-wireless-earbuds-2026":      pexels(3921827),
    "best-wireless-headphones-2026":   pexels(5269759),
    # Home & Garden
    "best-air-purifiers-2026":     pexels(2123430),
    "best-bed-pillows-2026":       pexels(3682240),
    "best-dehumidifiers-2026":     pexels(18507871),
    "best-humidifiers-2026":       pexels(18507871),
    "best-lawn-mowers-2026":       pexels(6728925),
    "best-mattresses-2026":        pexels(7598137),
    "best-pressure-washers-2026":  pexels(6873098),
    "best-robot-mops-2026":        pexels(844874),
    "best-smart-home-hubs-2026":   pexels(18721086),
    "best-vacuum-cleaners-2026":   pexels(6197053),
    # Sport & Outdoors
    "best-bikes-2026":             pexels(16897678),
    "best-camping-tents-2026":     pexels(37406166),
    "best-coolers-2026":           pexels(33206680),
    "best-dumbbells-2026":         pexels(36591369),
    "best-fitness-trackers-2026":  pexels(374755),
    "best-hiking-boots-2026":      pexels(18236151),
    "best-resistance-bands-2026":  pexels(6516206),
    "best-running-shoes-2026":     pexels(32535805),
    "best-treadmills-2026":        pexels(5411023),
    "best-yoga-mats-2026":         pexels(4325460),
    # Beauty & Personal Care
    "best-beard-trimmers-2026":         pexels(13631862),
    "best-electric-shavers-2026":       pexels(3654938),
    "best-electric-toothbrushes-2026":  pexels(29012756),
    "best-face-moisturizers-2026":      pexels(29611523),
    "best-face-serums-2026":            pexels(29745247),
    "best-hair-dryers-2026":            pexels(973406),
    "best-hair-straighteners-2026":     pexels(3738341),
    "best-sunscreens-2026":             pexels(33538444),
    # Pet Supplies
    "best-automatic-pet-feeders-2026":  pexels(20109380),
    "best-cat-litters-2026":            pexels(33254717),
    "best-cat-trees-2026":              pexels(14011147),
    "best-dog-beds-2026":               pexels(16684387),
    "best-dog-crates-2026":             pexels(28468157),
    "best-dog-foods-2026":              pexels(8434633),
    "best-dog-leashes-2026":            pexels(7877091),
    "best-pet-cameras-2026":            pexels(27435433),
}

updated = 0
skipped = 0

for folder in ['kitchen', 'electronics', 'home-garden', 'sport-outdoors', 'beauty-personal-care', 'pet-supplies']:
    folder_path = os.path.join(script_dir, 'posts', folder)
    if not os.path.exists(folder_path):
        continue
    for filename in os.listdir(folder_path):
        if not filename.endswith('.md'):
            continue
        slug = filename[:-3]
        image_url = IMAGE_MAP.get(slug)
        if not image_url:
            print(f"  [skip] No image mapping for: {slug}")
            skipped += 1
            continue
        filepath = os.path.join(folder_path, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        if 'image:' in content:
            print(f"  [skip] Already has image: {slug}")
            skipped += 1
            continue
        # Insert image: after status: line
        new_content = re.sub(
            r'(status:\s*\S+)',
            r'\1\nimage: ' + image_url,
            content,
            count=1
        )
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"  [ok] {slug}")
        updated += 1

print(f"\nDone: {updated} updated, {skipped} skipped.")
