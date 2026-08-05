import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

# Map: slug → new excerpt
NEW_EXCERPTS = {
    # Kitchen
    "best-air-fryers-2026": "Ten top-rated air fryers, tested and ranked — from best overall to most compact. Find your perfect match at every price point.",
    "best-coffee-makers-2026": "From SCA-certified drip machines to bean-to-cup espresso makers, our breakdown of the best coffee makers saves you from buyer's remorse.",
    "best-blenders-2026": "Whether you make daily smoothies or occasional soups, our guide to the best blenders covers every use case and budget — including the case for going Vitamix.",
    "best-stand-mixers-2026": "Baking deserves better than a cheap mixer. Our picks for the best stand mixers cover weekend bakers, bread enthusiasts, and everyone in between.",
    "best-instant-pots-2026": "Replace seven appliances with one. Our guide ranks the best Instant Pots — including dual-basket models, air fryer combos, and compact options — so you can choose with confidence.",
    "best-food-processors-2026": "Stop chopping by hand. Our picks for the best food processors cover every capacity, budget, and kitchen need — from mini choppers to professional-grade machines.",
    "best-toaster-ovens-2026": "A great toaster oven can replace your microwave, air fryer, and conventional oven. Our top picks span every budget — from the $50 workhorse to the $400 Breville that does it all.",
    "best-rice-cookers-2026": "Perfect rice, every time. Our picks range from best budget models to Japan's finest fuzzy logic and induction-heating cookers.",
    "best-knife-sets-2026": "The right knife changes everything in the kitchen. Our breakdown covers German precision, Japanese sharpness, and every budget — so you can invest wisely.",
    # Electronics
    "best-laptops-2026": "The best laptop depends on what you do — work, game, or create. Our guide cuts through the noise to match you with the right machine, from MacBook Air to gaming powerhouses.",
    "best-smartphones-2026": "Choosing a phone in 2026 shouldn't be hard. Our top picks cover the best camera, best battery, and best value across iOS and Android — at every price point.",
    "best-wireless-headphones-2026": "Great headphones can transform your commute, workday, and music. Our top picks for noise cancellation, sound quality, and value — from Sony to Bose to budget alternatives.",
    "best-smart-tvs-2026": "The right TV depends on your room, your budget, and how you watch. Our picks cover every scenario — from jaw-dropping OLED to the best budget 4K sets under $400.",
    "best-tablets-2026": "iPad or Android? Big screen or compact? Our guide to the best tablets cuts through the options to match you with the right device for your use case and budget.",
    "best-bluetooth-speakers-2026": "From beachproof portables to premium home speakers, our picks cover the best Bluetooth speakers for every setting — outdoor adventures, house parties, and living rooms.",
    "best-wireless-earbuds-2026": "True wireless earbuds have never been better — or more confusing to choose from. Our top picks narrow down the best options for ANC, sports, calls, and audiophile listening.",
    "best-smartwatches-2026": "The best smartwatch depends on your phone, your fitness goals, and your wrist. Our picks cover every major platform — from Apple Watch to Garmin — and every use case.",
    "best-monitors-2026": "Whether you game, design, or just need a sharp screen for work, our guide to the best monitors covers every use case — from budget 1080p to jaw-dropping OLED ultrawide.",
    "best-webcams-2026": "Look your best on every call. Our top picks cover home offices, streamers, and every budget — including why your laptop camera is holding you back.",
    "best-external-hard-drives-2026": "Storage is one purchase you'll regret skimping on. Our picks for the best external drives cover speed, capacity, portability, and the right choice for photographers and video creators.",
    "best-robot-vacuums-2026": "Set it and forget it. Our guide to the best robot vacuums covers self-emptying flagships, pet hair specialists, and budget picks — at every price range.",
    "best-printers-2026": "Stop paying a fortune for ink cartridges. Our picks for the best printers cover EcoTank, laser, and photo printing — with a frank breakdown of the true cost per page.",
    # Home & Garden
    "best-vacuum-cleaners-2026": "The best vacuum depends on your floors, your pets, and your schedule. Our top picks cover cordless, upright, canister, and wet-dry models for every home.",
    "best-air-purifiers-2026": "Clean air is a health decision, not a luxury. Our picks for the best air purifiers cover every room size, allergy type, and budget — from $100 bedroom units to medical-grade filtration.",
    "best-humidifiers-2026": "Dry air causes more problems than most people realize. Our picks for the best humidifiers cover bedrooms, large rooms, and the features that actually matter.",
    "best-mattresses-2026": "You spend a third of your life on a mattress. Our guide cuts through the endless options to find the best mattresses for every sleep style and budget.",
    "best-bed-pillows-2026": "The wrong pillow ruins your sleep more than you'd expect. Our picks for the best bed pillows cover every sleep position, material preference, and price range.",
    "best-lawn-mowers-2026": "A great lawn starts with the right mower. Our picks cover robotic mowers, cordless electrics, and gas-powered options — for every yard size and budget.",
    "best-pressure-washers-2026": "Nothing cleans a driveway, deck, or car quite like a pressure washer. Our top picks cover electric and gas models for every cleaning task and budget.",
    "best-smart-home-hubs-2026": "A smart home should make life easier, not more complicated. Our guide to the best smart home hubs covers every ecosystem — Alexa, Google, and Apple HomeKit.",
    "best-dehumidifiers-2026": "Too much moisture leads to mold, allergens, and structural damage. Our picks for the best dehumidifiers cover every room size and humidity problem.",
    "best-robot-mops-2026": "Mopping by hand is the worst chore in the house. Our picks for the best robot mops — including self-cleaning models — will change that.",
    # Sport & Outdoors
    "best-running-shoes-2026": "The right running shoe can make every mile easier. Our picks cover road runners, trail enthusiasts, and those chasing their first 5K.",
    "best-yoga-mats-2026": "Your yoga mat is the foundation of your practice. Our picks for the best yoga mats cover thickness, grip, and materials for every style from hot yoga to restorative.",
    "best-dumbbells-2026": "A home gym starts with great dumbbells. Our picks cover adjustable sets, fixed-weight options, and the best value for building a home strength setup.",
    "best-treadmills-2026": "Rain, cold, or just preference for staying home — our picks for the best treadmills cover walkers, runners, and everyone in between.",
    "best-fitness-trackers-2026": "Fitness trackers are only useful if they give you accurate data you'll actually act on. Our picks separate the best from the overhyped.",
    "best-camping-tents-2026": "A bad tent ruins a good trip. Our guide to the best camping tents covers weekend car campers, backpackers, and families — for every season.",
    "best-hiking-boots-2026": "Your feet carry you through every mile on the trail. Our picks for the best hiking boots cover day hikes, multi-day treks, and technical terrain.",
    "best-coolers-2026": "A great cooler keeps your food cold and your drinks colder. Our picks cover hard coolers, soft-sided options, and the premium choices worth the splurge.",
    "best-bikes-2026": "Whether you're commuting, trail riding, or just rediscovering cycling, our guide to the best bikes covers every type and budget.",
    "best-resistance-bands-2026": "Resistance bands are one of the most versatile pieces of fitness equipment available. Our picks cover the best sets for strength training, mobility, and rehabilitation.",
    # Beauty & Personal Care
    "best-electric-toothbrushes-2026": "Dentists recommend electric toothbrushes for a reason. Our picks for the best models cover every budget — and explain why the cheapest Oral-B beats most expensive manual brushes.",
    "best-hair-dryers-2026": "A professional-quality hair dryer cuts drying time in half and causes far less damage. Our top picks cover salon-grade performance at every price point.",
    "best-face-serums-2026": "A great serum addresses the specific skin concerns a moisturizer can't. Our picks for the best face serums cover vitamin C, retinol, hyaluronic acid, and more.",
    "best-sunscreens-2026": "Sunscreen is the most effective anti-aging product you can buy. Our picks for the best sunscreens cover face, body, reef-safe options, and tinted formulas.",
    "best-electric-shavers-2026": "The best electric shaver delivers a close, comfortable shave without the ritual of a blade. Our top picks cover foil, rotary, and the best options for sensitive skin.",
    "best-hair-straighteners-2026": "The right flat iron protects your hair while delivering results. Our picks for the best hair straighteners cover every hair type, temperature range, and budget.",
    "best-face-moisturizers-2026": "Moisturizer is the cornerstone of any skincare routine. Our picks for the best face moisturizers cover dry, oily, and combination skin — at every budget.",
    "best-beard-trimmers-2026": "A great beard trimmer is the difference between a polished look and a rough one. Our picks cover cordless precision trimmers and full grooming kits.",
    # Pet Supplies
    "best-dog-foods-2026": "What you feed your dog matters more than most people realize. Our guide to the best dog foods covers dry, wet, and fresh options — and what veterinarians actually recommend.",
    "best-cat-litters-2026": "The best cat litter controls odor, reduces tracking, and your cat will actually use it. Our picks cover clumping, non-clumping, crystal, and natural options.",
    "best-dog-beds-2026": "Dogs sleep up to 14 hours a day — they deserve a great bed. Our picks for the best dog beds cover orthopedic support, chew resistance, and every size.",
    "best-cat-trees-2026": "A great cat tree keeps cats active, off your furniture, and genuinely entertained. Our picks cover apartments, large homes, and cats who need a serious climbing challenge.",
    "best-dog-leashes-2026": "The right leash depends on your dog, your walks, and your training goals. Our picks cover retractable, standard, hands-free, and training leashes.",
    "best-pet-cameras-2026": "See what your pet is doing when you're away — and actually interact with them. Our picks for the best pet cameras cover treat dispensers, two-way audio, and 24/7 monitoring.",
    "best-dog-crates-2026": "A crate done right gives dogs a safe, comfortable retreat. Our picks for the best dog crates cover wire, plastic, and soft-sided options for every size and situation.",
    "best-automatic-pet-feeders-2026": "Automatic feeders take the stress out of pet meal times — whether you work late or travel. Our picks cover portion control, app connectivity, and reliability.",
}

# Walk through all .md files and update excerpts
base_dir = os.path.dirname(os.path.abspath(__file__))
updated = 0
for folder in ['posts', 'pages']:
    folder_path = os.path.join(base_dir, folder)
    if not os.path.exists(folder_path):
        continue
    for root, _, files in os.walk(folder_path):
        for file in files:
            if not file.endswith('.md'):
                continue
            filepath = os.path.join(root, file)
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            # Find slug
            slug_match = re.search(r'^slug:\s*(.+)$', content, re.MULTILINE)
            if not slug_match:
                continue
            slug = slug_match.group(1).strip()
            if slug not in NEW_EXCERPTS:
                continue
            new_excerpt = NEW_EXCERPTS[slug]
            # Replace excerpt line
            new_content = re.sub(
                r'^excerpt:.*$',
                f'excerpt: {new_excerpt}',
                content,
                flags=re.MULTILINE
            )
            if new_content != content:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                print(f"  Updated: {slug}")
                updated += 1
            else:
                print(f"  No change: {slug}")

print(f"\nTotal updated: {updated}")
