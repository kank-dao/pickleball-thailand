#!/usr/bin/env python3
"""
Slow, careful scrape of Pickleheads API for Thailand pickleball courts.
Combines initial fetch + retry with long delays to avoid Cloudflare.
"""

import json
import time
import sys
import urllib.parse
import urllib.request
import csv
import random

headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept': '*/*',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://www.pickleheads.com/courts/th',
}

# Small, targeted bounding boxes — one region at a time
regions = [
    ("Bangkok Central", 13.85, 13.65, 100.45, 100.65),
    ("Bangkok North", 13.95, 13.8, 100.4, 100.7),
    ("Bangkok East", 13.8, 13.6, 100.6, 100.85),
    ("Bangkok South", 13.65, 13.5, 100.4, 100.7),
    ("Samut Prakan", 13.65, 13.45, 100.55, 100.8),
    ("Nonthaburi", 13.95, 13.8, 100.45, 100.6),
    ("Chiang Mai City", 18.85, 18.72, 98.93, 99.05),
    ("Chiang Mai Wide", 19.1, 18.6, 98.75, 99.2),
    ("Phuket South", 7.9, 7.75, 98.28, 98.42),
    ("Phuket North", 8.05, 7.88, 98.3, 98.45),
    ("Pattaya", 13.0, 12.85, 100.85, 101.0),
    ("Chon Buri", 13.45, 13.1, 100.9, 101.15),
    ("Hua Hin", 12.65, 12.5, 99.92, 100.05),
    ("Hua Hin Wide", 12.8, 12.35, 99.85, 100.15),
    ("Phetchaburi", 13.15, 12.85, 99.9, 100.1),
    ("Rayong", 12.75, 12.55, 101.2, 101.65),
    ("Korat", 15.05, 14.85, 101.9, 102.2),
    ("Khon Kaen", 16.5, 16.35, 102.75, 102.9),
    ("Samui", 9.6, 9.4, 99.9, 100.15),
    ("Krabi", 8.15, 7.95, 98.85, 99.0),
    ("Udon Thani", 17.5, 17.3, 102.7, 102.9),
    ("Chiang Rai", 20.0, 19.8, 99.75, 100.0),
]

all_courts = {}

def fetch_region(name, north, south, west, east, attempt=1):
    input_data = {"0": {"north": north, "south": south, "west": west, "east": east, "filters": {"access": [], "amenities": [], "features": [], "surface": []}}}
    encoded = urllib.parse.quote(json.dumps(input_data))
    url = f"https://www.pickleheads.com/api/trpc/misc.search?batch=1&input={encoded}"
    
    req = urllib.request.Request(url)
    for k, v in headers.items():
        req.add_header(k, v)
    
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status != 200:
                return None
            data = json.loads(resp.read().decode())
            results = data[0].get('result', {}).get('data', {})
            if isinstance(results, list):
                return results
            return results.get('courts', results.get('results', []))
    except urllib.error.HTTPError as e:
        if e.code == 403 and attempt <= 2:
            wait = 15 * attempt + random.randint(5, 15)
            print(f"blocked, waiting {wait}s (retry {attempt})...", end=' ', flush=True)
            time.sleep(wait)
            return fetch_region(name, north, south, west, east, attempt + 1)
        return None
    except Exception as e:
        print(f"err: {e}", end=' ')
        return None

print("Fetching Thailand pickleball courts (slow mode)...\n")

for i, (name, north, south, west, east) in enumerate(regions):
    # Random delay 8-15 seconds between requests
    if i > 0:
        wait = random.randint(8, 15)
        print(f"  [waiting {wait}s]")
        time.sleep(wait)
    
    print(f"[{i+1}/{len(regions)}] {name}...", end=' ', flush=True)
    
    courts_list = fetch_region(name, north, south, west, east)
    
    if courts_list is None:
        print("failed")
        continue
    
    if not isinstance(courts_list, list):
        print(f"unexpected: {type(courts_list)}")
        continue
    
    new = 0
    for court in courts_list:
        slug = court.get('slug') or court.get('id') or court.get('name', '').lower().replace(' ', '-')
        if slug not in all_courts:
            all_courts[slug] = court
            new += 1
    
    print(f"found {len(courts_list)}, {new} new → total: {len(all_courts)}")

# Save raw
with open('courts_api_raw.json', 'w') as f:
    json.dump(list(all_courts.values()), f, indent=2, ensure_ascii=False)

# Print a sample to see fields
if all_courts:
    sample = list(all_courts.values())[0]
    print(f"\n--- Sample court fields ---")
    for k, v in sample.items():
        val_str = str(v)[:80] if v else 'null'
        print(f"  {k}: {val_str}")

# Normalize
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
