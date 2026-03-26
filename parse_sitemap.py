#!/usr/bin/env python3
"""Parse Pickleheads sitemap URLs into structured court data for Thailand."""

import json
import re

urls = """https://www.pickleheads.com/courts/th/chang-wat-chiang-mai/tambon-don-kaeo/imperial-chiang-mai-resort-and-sports-club
https://www.pickleheads.com/courts/th/chang-wat-chiang-mai/tambon-fa-ham/padel55-and-pickleball-court-chiangmai
https://www.pickleheads.com/courts/th/chang-wat-chiang-mai/tambon-nong-kwai/world-club-sport-complex
https://www.pickleheads.com/courts/th/chang-wat-chiang-mai/tambon-pa-daet/bokbok-pickleball-and-cafe
https://www.pickleheads.com/courts/th/chang-wat-chiang-mai/tambon-talat-khwan/back-yard-court-in-doi-saket
https://www.pickleheads.com/courts/th/chang-wat-chon-buri/muang-pattaya/pattaya-badminton-and-tennis-inter-club
https://www.pickleheads.com/courts/th/chang-wat-chon-buri/muang-pattaya/pr-pickleball-pattaya-thailand
https://www.pickleheads.com/courts/th/chang-wat-chon-buri/tambon-saen-suk/tessabarn-saensuk
https://www.pickleheads.com/courts/th/chang-wat-nakhon-ratchasima/tambon-mu-si/kirimaya
https://www.pickleheads.com/courts/th/chang-wat-nonthaburi/tambon-bang-krang/trend-t-society
https://www.pickleheads.com/courts/th/chang-wat-phetchaburi/tambon-bang-kao/sofitel-hua-hin
https://www.pickleheads.com/courts/th/chang-wat-phuket//pickleball-phuket
https://www.pickleheads.com/courts/th/chang-wat-phuket/tambon-karon/pullman-phuket-karon-beach-resort
https://www.pickleheads.com/courts/th/chang-wat-phuket/tambon-kathu/coconut-tennis-academy
https://www.pickleheads.com/courts/th/chang-wat-phuket/tambon-kathu/pickleball-phuket-club
https://www.pickleheads.com/courts/th/chang-wat-phuket/tambon-rawai/shark-bites-pool-bar-and-pickleball
https://www.pickleheads.com/courts/th/chang-wat-prachuap-khiri-khan/tambon-hua-hin/arena-hua-hin
https://www.pickleheads.com/courts/th/chang-wat-prachuap-khiri-khan/tambon-nong-kae/the-tank-gym-huahin
https://www.pickleheads.com/courts/th/chang-wat-prachuap-khiri-khan/tambon-pak-nam-pran/blue-lotus-hua-hin
https://www.pickleheads.com/courts/th/chang-wat-rayong/tambon-ban-chang/labs-pickleball-sports-club
https://www.pickleheads.com/courts/th/chang-wat-samut-prakan/tambon-bang-kaeo/smash
https://www.pickleheads.com/courts/th/chang-wat-samut-prakan/tambon-bang-kaeo/the-primary-pickleball-club
https://www.pickleheads.com/courts/th/chang-wat-samut-prakan/tambon-sam-rong-nua/s9-pickleball-club
https://www.pickleheads.com/courts/th/chang-wat-surat-thani/thailand/padel-samui
https://www.pickleheads.com/courts/th/chiang-mai/thailand/chiang-mai-pickleball-club
https://www.pickleheads.com/courts/th/chon-buri/thailand/greta-resort-and-sport-club
https://www.pickleheads.com/courts/th/chon-buri/thailand/pickleball-phanatnikhom-thailand
https://www.pickleheads.com/courts/th/khon-kaen/thailand/khon-kaen-pickleball
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/asoke-sports-club
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/beat-discovery
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/benchakitti-park-pickleball-complex
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/club-46-pickleball-courts
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/panya-sport-complex
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/playbox-pickleball
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/rsc-ratchaphruek-sports-club
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/sakolpan-sport-club
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/santisuk-english-school
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/shot-selections-beach-cafe
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/siangpure-pickleball-club
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/sirisuk-sports-and-social-club
https://www.pickleheads.com/courts/th/krung-thep-maha-nakhon/thailand/sp-pickleball-club
https://www.pickleheads.com/courts/th/prachuap-khiri-khan/hin-lek-fai/t-rex-sport-club
https://www.pickleheads.com/courts/th/prachuap-khiri-khan/thap-tai/sports-life-hua-hin
https://www.pickleheads.com/courts/th/thailand/thailand/thanyapura-sports-and-health-resort""".strip().split('\n')

# Province name mapping
province_map = {
    'chang-wat-chiang-mai': 'Chiang Mai',
    'chiang-mai': 'Chiang Mai',
    'chang-wat-chon-buri': 'Chon Buri',
    'chon-buri': 'Chon Buri',
    'chang-wat-nakhon-ratchasima': 'Nakhon Ratchasima',
    'chang-wat-nonthaburi': 'Nonthaburi',
    'chang-wat-phetchaburi': 'Phetchaburi',
    'chang-wat-phuket': 'Phuket',
    'chang-wat-prachuap-khiri-khan': 'Prachuap Khiri Khan',
    'prachuap-khiri-khan': 'Prachuap Khiri Khan',
    'chang-wat-rayong': 'Rayong',
    'chang-wat-samut-prakan': 'Samut Prakan',
    'chang-wat-surat-thani': 'Surat Thani',
    'khon-kaen': 'Khon Kaen',
    'krung-thep-maha-nakhon': 'Bangkok',
    'thailand': 'Thailand',
}

# Region mapping
region_map = {
    'Chiang Mai': 'Northern',
    'Bangkok': 'Central',
    'Nonthaburi': 'Central',
    'Samut Prakan': 'Central',
    'Chon Buri': 'Eastern',
    'Rayong': 'Eastern',
    'Nakhon Ratchasima': 'Northeastern',
    'Khon Kaen': 'Northeastern',
    'Phuket': 'Southern',
    'Surat Thani': 'Southern',
    'Prachuap Khiri Khan': 'Western',
    'Phetchaburi': 'Western',
    'Thailand': 'Unknown',
}

def slug_to_name(slug):
    """Convert URL slug to proper name."""
    return slug.replace('-', ' ').title()

courts = []
for url in urls:
    parts = url.replace('https://www.pickleheads.com/courts/th/', '').split('/')
    province_slug = parts[0]
    area_slug = parts[1] if len(parts) > 1 else ''
    court_slug = parts[2] if len(parts) > 2 else parts[-1]
    
    province = province_map.get(province_slug, slug_to_name(province_slug))
    area = slug_to_name(area_slug.replace('tambon-', '').replace('muang-', '')) if area_slug and area_slug != 'thailand' else ''
    name = slug_to_name(court_slug)
    region = region_map.get(province, 'Unknown')
    
    courts.append({
        'name': name,
        'slug': court_slug,
        'province': province,
        'area': area,
        'region': region,
        'url': url,
        'source': 'pickleheads',
        # Fields to be enriched later
        'address': None,
        'lat': None,
        'lng': None,
        'num_courts': None,
        'indoor': None,
        'phone': None,
        'website': None,
        'rating': None,
        'photo_url': None,
    })

# Stats
by_province = {}
by_region = {}
for c in courts:
    by_province[c['province']] = by_province.get(c['province'], 0) + 1
    by_region[c['region']] = by_region.get(c['region'], 0) + 1

print(f"Total courts: {len(courts)}")
print(f"\nBy region:")
for r, count in sorted(by_region.items(), key=lambda x: -x[1]):
    print(f"  {r}: {count}")
print(f"\nBy province:")
for p, count in sorted(by_province.items(), key=lambda x: -x[1]):
    print(f"  {p}: {count}")

# Save
with open('/data/workspace/pickleball-thailand/courts.json', 'w') as f:
    json.dump(courts, f, indent=2, ensure_ascii=False)

print(f"\nSaved to courts.json")
