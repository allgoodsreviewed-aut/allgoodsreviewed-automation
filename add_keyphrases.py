import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

script_dir = os.path.dirname(os.path.abspath(__file__))

KEYPHRASES = {
    # Kitchen
    "best-air-fryers-2026": "best air fryers 2026",
    "best-blenders-2026": "best blenders 2026",
    "best-coffee-makers-2026": "best coffee makers 2026",
    "best-food-processors-2026": "best food processors 2026",
    "best-instant-pots-2026": "best instant pots 2026",
    "best-knife-sets-2026": "best knife sets 2026",
    "best-rice-cookers-2026": "best rice cookers 2026",
    "best-stand-mixers-2026": "best stand mixers 2026",
    "best-toaster-ovens-2026": "best toaster ovens 2026",
    "best-air-fryers-under-100": "best air fryers under 100",
    "ninja-vs-cosori-air-fryers": "ninja vs cosori air fryer",
    "best-coffee-makers-for-beginners": "best coffee makers for beginners",
    "best-air-fryers-for-beginners": "best air fryers for beginners",
    # Electronics
    "best-bluetooth-speakers-2026": "best bluetooth speakers 2026",
    "best-external-hard-drives-2026": "best external hard drives 2026",
    "best-laptops-2026": "best laptops 2026",
    "best-monitors-2026": "best monitors 2026",
    "best-printers-2026": "best printers 2026",
    "best-robot-vacuums-2026": "best robot vacuums 2026",
    "best-smart-tvs-2026": "best smart TVs 2026",
    "best-smartphones-2026": "best smartphones 2026",
    "best-smartwatches-2026": "best smartwatches 2026",
    "best-tablets-2026": "best tablets 2026",
    "best-webcams-2026": "best webcams 2026",
    "best-wireless-earbuds-2026": "best wireless earbuds 2026",
    "best-wireless-headphones-2026": "best wireless headphones 2026",
    "best-laptops-under-500": "best laptops under 500",
    "best-laptops-for-beginners": "best laptops for beginners",
    # Home & Garden
    "best-air-purifiers-2026": "best air purifiers 2026",
    "best-bed-pillows-2026": "best bed pillows 2026",
    "best-dehumidifiers-2026": "best dehumidifiers 2026",
    "best-humidifiers-2026": "best humidifiers 2026",
    "best-lawn-mowers-2026": "best lawn mowers 2026",
    "best-mattresses-2026": "best mattresses 2026",
    "best-pressure-washers-2026": "best pressure washers 2026",
    "best-robot-mops-2026": "best robot mops 2026",
    "best-smart-home-hubs-2026": "best smart home hubs 2026",
    "best-vacuum-cleaners-2026": "best vacuum cleaners 2026",
    "best-robot-vacuums-under-200": "best robot vacuums under 200",
    "roomba-vs-eufy": "roomba vs eufy",
    # Sport & Outdoors
    "best-bikes-2026": "best bikes 2026",
    "best-camping-tents-2026": "best camping tents 2026",
    "best-coolers-2026": "best coolers 2026",
    "best-dumbbells-2026": "best dumbbells 2026",
    "best-fitness-trackers-2026": "best fitness trackers 2026",
    "best-hiking-boots-2026": "best hiking boots 2026",
    "best-resistance-bands-2026": "best resistance bands 2026",
    "best-running-shoes-2026": "best running shoes 2026",
    "best-treadmills-2026": "best treadmills 2026",
    "best-yoga-mats-2026": "best yoga mats 2026",
    "best-running-shoes-under-100": "best running shoes under 100",
    "best-running-shoes-for-beginners": "best running shoes for beginners",
    "best-yoga-mats-for-beginners": "best yoga mats for beginners",
    # Beauty & Personal Care
    "best-beard-trimmers-2026": "best beard trimmers 2026",
    "best-electric-shavers-2026": "best electric shavers 2026",
    "best-electric-toothbrushes-2026": "best electric toothbrushes 2026",
    "best-face-moisturizers-2026": "best face moisturizers 2026",
    "best-face-serums-2026": "best face serums 2026",
    "best-hair-dryers-2026": "best hair dryers 2026",
    "best-hair-straighteners-2026": "best hair straighteners 2026",
    "best-sunscreens-2026": "best sunscreens 2026",
    "best-electric-toothbrushes-under-50": "best electric toothbrushes under 50",
    "oral-b-vs-sonicare": "oral-b vs sonicare",
    # Pet Supplies
    "best-automatic-pet-feeders-2026": "best automatic pet feeders 2026",
    "best-cat-litters-2026": "best cat litters 2026",
    "best-cat-trees-2026": "best cat trees 2026",
    "best-dog-beds-2026": "best dog beds 2026",
    "best-dog-crates-2026": "best dog crates 2026",
    "best-dog-foods-2026": "best dog foods 2026",
    "best-dog-leashes-2026": "best dog leashes 2026",
    "best-pet-cameras-2026": "best pet cameras 2026",
    "best-dog-beds-under-75": "best dog beds under 75",
    "best-dog-harnesses-for-beginners": "best dog harnesses for beginners",
}


def get_slug(content):
    match = re.search(r'^slug:\s*(.+)$', content, re.MULTILINE)
    return match.group(1).strip() if match else None


def already_has_keyphrase(content):
    return bool(re.search(r'^keyphrase:', content, re.MULTILINE))


def add_keyphrase(content, keyphrase):
    # Insert after the 'slug:' line
    return re.sub(
        r'(^slug:\s*.+$)',
        r'\1\nkeyphrase: ' + keyphrase,
        content,
        count=1,
        flags=re.MULTILINE
    )


def main():
    updated = 0
    skipped = 0
    not_found = 0

    for folder in ['posts']:
        folder_path = os.path.join(script_dir, folder)
        for root, _, files in os.walk(folder_path):
            for file in files:
                if not file.endswith('.md'):
                    continue
                filepath = os.path.join(root, file)
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()

                if already_has_keyphrase(content):
                    skipped += 1
                    continue

                slug = get_slug(content)
                keyphrase = KEYPHRASES.get(slug)

                if not keyphrase:
                    print(f"  [no keyphrase] {slug}")
                    not_found += 1
                    continue

                new_content = add_keyphrase(content, keyphrase)
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                print(f"  [ok] {slug} → \"{keyphrase}\"")
                updated += 1

    print(f"\nDone: {updated} updated, {skipped} already had keyphrase, {not_found} no match.")


if __name__ == '__main__':
    main()
