#!/usr/bin/env python3
"""
Retry failed regions with longer delays.
Run after fetch_api.py to fill in the gaps.

Usage: python3 fetch_retry.py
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

# Load existing data
try:
    with open('courts_api_raw.json') as f:
        existing = json.load(f)
    all_courts = {(c.get('slug') or c.get('id') or c.get('name','').lower().replace(' ','-')): c for c in existing}
    print(f"Loaded {len(all_courts)} existing courts")
except FileNotFoundError:
    all_courts = {}
    print("No existing data, starting fresh")

headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept': '*/*',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://www.pickleheads.com/courts/th',
}

# The regions that failed — retry with smaller boxes and longer waits
regions = [
    ("Samut Prakan", 13.7, 13.45, 100.5, 100.85),
    ("Chon Buri", 13.5, 12.8, 100.8, 101.2),
    ("Pattaya", 13.0, 12.7, 100.8, 101.0),
    ("Chiang Mai City", 18.85, 18.7, 98.9, 99.05),
    ("Chiang Mai Wide", 19.0, 18.5, 98.8, 99.2),
    ("Phetchaburi", 13.2, 12.9, 99.85, 100.15),
    ("Rayong", 12.8, 12.5, 101.0, 101.7),
    ("Korat", 15.0, 14.4, 101.5, 102.5),
    ("Isaan East", 16.5, 14.5, 102.5, 105.5),
    ("Southern - Krabi Surat", 9.5, 7.5, 98.5, 100.5),
    ("East coast", 13.0, 12.3, 101.0, 102.5),
]

session = requests.Session()

# First, visit the main page to get cookies
print("Getting Cloudflare cookies...")
try:
    r = session.get("https://www.pickleheads.com/courts/th", headers=headers, timeout=10)
    print(f"  Page status: {r.status_code}")
    # Copy any cf cookies
    for cookie in session.cookies:
        print(f"  Cookie: {cookie.name}")
except:
    print("  Could not get cookies, continuing anyway")

print(f"\nRetrying {len(regions)} regions with 5s delays...\n")

for name, north, south, west, east in regions:
    input_data = {
        "0": {
            "north": north, "south": south, "west": west, "east": east,
            "filters": {"access": [], "amenities": [], "features": [], "surface": []}
        }
    }
    
    encoded = urllib.parse.quote(json.dumps(input_data))
    url = f"https://www.pickleheads.com/api/trpc/misc.search?batch=1&input={encoded}"
    
    print(f"  {name}...", end=' ', flush=True)
    
    try:
        resp = session.get(url, headers=headers, timeout=15)
        if resp.status_code == 403:
            print("blocked — waiting 10s...")
            time.sleep(10)
            resp = session.get(url, headers=headers, timeout=15)
        
        if resp.status_code != 200:
            print(f"HTTP {resp.status_code}")
            time.sleep(5)
            continue
        
        data = resp.json()
        results = data[0].get('result', {}).get('data', {})
        courts_list = results if isinstance(results, list) else results.get('courts', results.get('results', []))
        
        if not isinstance(courts_list, list):
            print(f"unexpected format")
            continue
        
        new = 0
        for court in courts_list:
            slug = court.get('slug') or court.get('id') or court.get('name', '').lower().replace(' ', '-')
            if slug not in all_courts:
                all_courts[slug] = court
                new += 1
        
        print(f"found {len(courts_list)}, {new} new (total: {len(all_courts)})")
        
    except requests.exceptions.JSONDecodeError:
        print("Cloudflare HTML response")
    except Exception as e:
        print(f"Error: {e}")
    
    time.sleep(5)  # Longer delay between requests

# Save
courts_list = list(all_courts.values())
with open('courts_api_raw.json', 'w') as f:
    json.dump(courts_list, f, indent=2, ensure_ascii=False)

# Normalize
import csv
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
        'phone': c.get('phone') or c.get('phoneNumber'),
        'email': c.get('email'),
        'website': c.get('website') or c.get('url') or c.get('externalUrl'),
        'rating': c.get('rating') or c.get('averageRating'),
        'review_count': c.get('reviewCount') or c.get('numReviews'),
        'photo_url': c.get('photoUrl') or c.get('imageUrl') or c.get('photo') or c.get('image'),
        'description': c.get('description') or c.get('about'),
        'hours': c.get('hours') or c.get('openingHours'),
    }
    normalized.append(court)

with open('courts_enriched.json', 'w') as f:
    json.dump(normalized, f, indent=2, ensure_ascii=False)

with open('courts_enriched.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Name', 'Address', 'City', 'Province', 'Lat', 'Lng', 'Courts', 'Indoor', 'Outdoor', 'Surface', 'Access', 'Phone', 'Email', 'Website', 'Rating', 'Reviews', 'Photo URL', 'Description'])
    for c in normalized:
        w.writerow([c['name'], c['address'], c['city'], c['province'], c['lat'], c['lng'], c['num_courts'], c['indoor'], c['outdoor'], c['surface'], c['access'], c['phone'], c['email'], c['website'], c['rating'], c['review_count'], c['photo_url'], (c['description'] or '')[:200]])

print(f"\n{'='*50}")
print(f"Total: {len(all_courts)} courts")
print(f"Saved: courts_api_raw.json, courts_enriched.json, courts_enriched.csv")
