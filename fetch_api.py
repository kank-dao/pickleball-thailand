#!/usr/bin/env python3
"""
Fetch all Thailand pickleball courts from Pickleheads search API.
Run from YOUR machine (not server) to bypass Cloudflare.

Usage:
  pip install requests
  python3 fetch_api.py

The API returns rich data: name, address, coordinates, court count,
indoor/outdoor, surface, amenities, photos, contact info.
"""

import json
import time
import sys
import urllib.parse

try:
    import requests
except ImportError:
    print("Install: pip install requests")
    sys.exit(1)

headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept': '*/*',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://www.pickleheads.com/courts/th',
    'Origin': 'https://www.pickleheads.com',
}

# Split Thailand into regional bounding boxes to avoid hitting result limits
regions = [
    # (name, north, south, west, east)
    ("Bangkok & Central", 14.3, 13.4, 100.0, 101.0),
    ("Bangkok East & Samut Prakan", 13.8, 13.4, 100.5, 101.2),
    ("Nonthaburi & North BKK", 14.2, 13.8, 100.3, 100.8),
    ("Chiang Mai", 19.2, 18.5, 98.7, 99.3),
    ("Phuket", 8.2, 7.7, 98.2, 98.5),
    ("Chon Buri & Pattaya", 13.5, 12.7, 100.7, 101.3),
    ("Hua Hin & Prachuap", 12.9, 11.8, 99.7, 100.2),
    ("Phetchaburi", 13.3, 12.8, 99.8, 100.2),
    ("Rayong", 12.9, 12.5, 101.0, 101.8),
    ("Surat Thani & Samui", 9.8, 9.3, 99.8, 100.3),
    ("Nakhon Ratchasima (Korat)", 15.0, 14.3, 100.8, 102.2),
    ("Khon Kaen", 16.6, 16.2, 102.6, 103.0),
    ("Southern Thailand misc", 9.5, 6.5, 98.0, 101.5),
    ("Northern Thailand misc", 20.5, 17.0, 97.5, 104.0),
    ("Northeastern Thailand misc", 18.0, 14.5, 101.5, 106.0),
    ("Full Thailand sweep", 20.5, 5.5, 97.5, 106.0),
]

all_courts = {}  # keyed by slug to dedup

for name, north, south, west, east in regions:
    input_data = {
        "0": {
            "north": north,
            "south": south,
            "west": west,
            "east": east,
            "filters": {
                "access": [],
                "amenities": [],
                "features": [],
                "surface": []
            }
        }
    }
    
    encoded = urllib.parse.quote(json.dumps(input_data))
    url = f"https://www.pickleheads.com/api/trpc/misc.search?batch=1&input={encoded}"
    
    print(f"Searching: {name}...", end=' ', flush=True)
    
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        if resp.status_code != 200:
            print(f"HTTP {resp.status_code}")
            if resp.status_code == 403:
                print("  → Cloudflare blocked. Make sure you're running this from your machine, not a server.")
                if len(all_courts) == 0:
                    print("\nTip: Try opening this URL in your browser first to pass Cloudflare challenge,")
                    print("then run the script again: https://www.pickleheads.com/courts/th")
                    sys.exit(1)
            continue
        
        data = resp.json()
        
        # API returns: [{ "result": { "data": { ... courts ... } } }]
        results = data[0].get('result', {}).get('data', {})
        courts_list = results if isinstance(results, list) else results.get('courts', results.get('results', []))
        
        if not isinstance(courts_list, list):
            # Try to find the array in the response
            print(f"Unexpected format, dumping keys: {list(results.keys()) if isinstance(results, dict) else type(results)}")
            # Save raw response for debugging
            with open(f'debug_{name.replace(" ", "_")}.json', 'w') as f:
                json.dump(data, f, indent=2)
            continue
        
        new = 0
        for court in courts_list:
            slug = court.get('slug') or court.get('id') or court.get('name', '').lower().replace(' ', '-')
            if slug not in all_courts:
                all_courts[slug] = court
                new += 1
        
        print(f"found {len(courts_list)}, {new} new (total: {len(all_courts)})")
        
    except requests.exceptions.JSONDecodeError:
        print("Not JSON (probably Cloudflare HTML)")
    except Exception as e:
        print(f"Error: {e}")
    
    time.sleep(1)

# Save raw API data
with open('courts_api_raw.json', 'w') as f:
    json.dump(list(all_courts.values()), f, indent=2, ensure_ascii=False)

print(f"\n{'='*50}")
print(f"Total unique courts found: {len(all_courts)}")
print(f"Raw API data saved to: courts_api_raw.json")

# Now normalize into our schema
normalized = []
for slug, c in all_courts.items():
    court = {
        'name': c.get('name') or c.get('title', slug),
        'slug': slug,
        'address': c.get('address') or c.get('formattedAddress') or c.get('streetAddress'),
        'city': c.get('city') or c.get('locality'),
        'province': c.get('state') or c.get('region') or c.get('administrativeArea'),
        'country': 'Thailand',
        'lat': c.get('lat') or c.get('latitude'),
        'lng': c.get('lng') or c.get('longitude'),
        'num_courts': c.get('courtCount') or c.get('numberOfCourts') or c.get('numCourts'),
        'indoor': c.get('indoor') or c.get('isIndoor'),
        'outdoor': c.get('outdoor') or c.get('isOutdoor'),
        'surface': c.get('surface') or c.get('surfaceType'),
        'access': c.get('access') or c.get('accessType'),
        'amenities': c.get('amenities', []),
        'phone': c.get('phone') or c.get('phoneNumber'),
        'email': c.get('email'),
        'website': c.get('website') or c.get('url') or c.get('externalUrl'),
        'rating': c.get('rating') or c.get('averageRating'),
        'review_count': c.get('reviewCount') or c.get('numReviews'),
        'photo_url': c.get('photoUrl') or c.get('imageUrl') or c.get('photo') or c.get('image'),
        'pickleheads_url': f"https://www.pickleheads.com/courts/th/{slug}" if not slug.startswith('http') else slug,
        'description': c.get('description') or c.get('about'),
        'hours': c.get('hours') or c.get('openingHours'),
        'source': 'pickleheads_api',
    }
    normalized.append(court)

with open('courts_enriched.json', 'w') as f:
    json.dump(normalized, f, indent=2, ensure_ascii=False)

# Also CSV
import csv
with open('courts_enriched.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Name', 'Address', 'City', 'Province', 'Lat', 'Lng', 'Courts', 'Indoor', 'Outdoor', 'Surface', 'Access', 'Phone', 'Email', 'Website', 'Rating', 'Reviews', 'Photo URL', 'Pickleheads URL', 'Description'])
    for c in normalized:
        w.writerow([
            c['name'], c['address'], c['city'], c['province'],
            c['lat'], c['lng'], c['num_courts'], c['indoor'], c['outdoor'],
            c['surface'], c['access'], c['phone'], c['email'], c['website'],
            c['rating'], c['review_count'], c['photo_url'], c['pickleheads_url'],
            (c['description'] or '')[:200]
        ])

print(f"Normalized data saved to: courts_enriched.json")
print(f"CSV saved to: courts_enriched.csv")
print(f"\nFields extracted: name, address, coordinates, court count, indoor/outdoor,")
print(f"surface type, access, amenities, phone, email, website, rating, reviews, photos, hours")
