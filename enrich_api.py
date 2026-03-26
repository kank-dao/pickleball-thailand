#!/usr/bin/env python3
"""
Enrich courts with Pickleheads API data (contacts, coordinates, etc).
MUST run from your machine — Cloudflare blocks datacenter IPs.

RESUMABLE: saves progress to enrich_progress.json after every successful batch.
Re-run to continue where you left off.

Usage:
  python3 enrich_api.py                    # Enrich all countries
  python3 enrich_api.py --country th       # Enrich Thailand only
  python3 enrich_api.py --country us       # Enrich US only
  python3 enrich_api.py --reset            # Start over
"""

import json
import time
import urllib.parse
import urllib.request
import csv
import random
import os
import sys

WORLD_FILE = "world_courts.json"
PROGRESS_FILE = "enrich_progress.json"
ENRICHED_FILE = "world_courts_enriched.json"
CSV_FILE = "world_courts_enriched.csv"

headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept': '*/*',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://www.pickleheads.com/',
}

# Bounding boxes per country/region for API queries
# (name, country_code, north, south, west, east)
BBOX = [
    # Thailand
    ("TH: Bangkok", "th", 14.0, 13.5, 100.3, 100.9),
    ("TH: Chiang Mai", "th", 19.1, 18.5, 98.7, 99.2),
    ("TH: Phuket", "th", 8.2, 7.7, 98.2, 98.5),
    ("TH: Chon Buri/Pattaya", "th", 13.5, 12.7, 100.7, 101.3),
    ("TH: Hua Hin", "th", 12.9, 11.8, 99.7, 100.2),
    ("TH: South", "th", 10.0, 6.5, 98.0, 101.5),
    ("TH: Northeast", "th", 18.0, 14.0, 101.5, 106.0),
    ("TH: North", "th", 20.5, 17.0, 97.5, 101.5),
    ("TH: East", "th", 14.0, 12.0, 101.0, 103.0),
    # Malaysia
    ("MY: KL", "my", 3.4, 2.8, 101.4, 102.0),
    ("MY: Penang", "my", 5.6, 5.2, 100.1, 100.5),
    ("MY: Johor", "my", 2.0, 1.3, 103.0, 104.0),
    ("MY: All", "my", 7.5, 0.8, 99.5, 119.5),
    # Singapore
    ("SG", "sg", 1.48, 1.2, 103.6, 104.05),
    # Philippines
    ("PH: Manila", "ph", 14.8, 14.3, 120.8, 121.2),
    ("PH: All", "ph", 21.0, 4.5, 116.0, 127.0),
    # Vietnam
    ("VN: HCMC", "vn", 11.1, 10.6, 106.4, 107.0),
    ("VN: Hanoi", "vn", 21.2, 20.8, 105.6, 106.1),
    ("VN: All", "vn", 23.5, 8.0, 102.0, 110.0),
    # India
    ("IN: Mumbai", "in", 19.3, 18.8, 72.7, 73.1),
    ("IN: Delhi", "in", 28.9, 28.3, 76.8, 77.5),
    ("IN: Bangalore", "in", 13.2, 12.7, 77.3, 77.8),
    ("IN: All", "in", 35.0, 6.5, 68.0, 97.5),
    # Australia
    ("AU: Sydney", "au", -33.6, -34.1, 150.8, 151.4),
    ("AU: Melbourne", "au", -37.5, -38.0, 144.7, 145.3),
    ("AU: All", "au", -10.0, -44.0, 113.0, 154.0),
    # UK
    ("GB: London", "gb", 51.7, 51.3, -0.5, 0.3),
    ("GB: All", "gb", 59.0, 49.5, -8.5, 2.0),
    # US - split by major metros (API probably caps results)
    ("US: NYC", "us", 41.0, 40.4, -74.3, -73.7),
    ("US: LA", "us", 34.4, 33.7, -118.7, -117.7),
    ("US: Chicago", "us", 42.1, 41.6, -88.0, -87.4),
    ("US: Miami", "us", 26.4, 25.6, -80.5, -79.9),
    ("US: Dallas", "us", 33.2, 32.5, -97.1, -96.4),
    ("US: Phoenix", "us", 33.8, 33.2, -112.3, -111.7),
    ("US: Seattle", "us", 47.8, 47.3, -122.5, -122.0),
    # Canada
    ("CA: Toronto", "ca", 43.9, 43.5, -79.7, -79.1),
    ("CA: Vancouver", "ca", 49.4, 49.0, -123.3, -122.7),
    ("CA: All", "ca", 60.0, 42.0, -141.0, -52.0),
]

def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE) as f:
            return json.load(f)
    return {"completed_regions": [], "courts": {}}

def save_progress(progress):
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(progress, f, ensure_ascii=False)

def fetch_bbox(name, north, south, west, east, max_retries=3):
    input_data = {"0": {"north": north, "south": south, "west": west, "east": east, "filters": {"access": [], "amenities": [], "features": [], "surface": []}}}
    encoded = urllib.parse.quote(json.dumps(input_data))
    url = f"https://www.pickleheads.com/api/trpc/misc.search?batch=1&input={encoded}"
    
    for attempt in range(1, max_retries + 1):
        req = urllib.request.Request(url)
        for k, v in headers.items():
            req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode())
                results = data[0].get('result', {}).get('data', {})
                if isinstance(results, list):
                    return results
                return results.get('courts', results.get('results', []))
        except urllib.error.HTTPError as e:
            if e.code == 403:
                wait = 15 * attempt + random.randint(10, 25)
                print(f" 403, wait {wait}s (retry {attempt}/{max_retries})...", end='', flush=True)
                time.sleep(wait)
            else:
                print(f" HTTP {e.code}", end='', flush=True)
                return None
        except Exception as e:
            print(f" err: {e}", end='', flush=True)
            time.sleep(5)
    return None

def normalize_court(slug, c):
    return {
        'name': c.get('name') or c.get('title', slug),
        'slug': slug,
        'address': c.get('address') or c.get('formattedAddress'),
        'city': c.get('city') or c.get('locality'),
        'province': c.get('state') or c.get('region') or c.get('administrativeArea'),
        'country': c.get('country') or c.get('countryCode'),
        'lat': c.get('lat') or c.get('latitude'),
        'lng': c.get('lng') or c.get('longitude'),
        'num_courts': c.get('courtCount') or c.get('numberOfCourts'),
        'indoor': c.get('indoor') or c.get('isIndoor'),
        'outdoor': c.get('outdoor') or c.get('isOutdoor'),
        'surface': c.get('surface') or c.get('surfaceType'),
        'access': c.get('access') or c.get('accessType'),
        'phone': c.get('phone') or c.get('phoneNumber'),
        'email': c.get('email'),
        'website': c.get('website') or c.get('url') or c.get('externalUrl'),
        'rating': c.get('rating') or c.get('averageRating'),
        'review_count': c.get('reviewCount') or c.get('numReviews'),
        'photo_url': c.get('photoUrl') or c.get('imageUrl') or c.get('photo'),
        'description': c.get('description') or c.get('about'),
        'hours': c.get('hours') or c.get('openingHours'),
        'source': 'pickleheads_api',
        '_raw_keys': list(c.keys()),  # save field names for debugging
    }

def main():
    # Parse args
    country_filter = None
    if '--country' in sys.argv:
        idx = sys.argv.index('--country')
        if idx + 1 < len(sys.argv):
            country_filter = sys.argv[idx + 1].lower()
            print(f"Filtering to country: {country_filter}")
    
    if '--reset' in sys.argv:
        if os.path.exists(PROGRESS_FILE):
            os.remove(PROGRESS_FILE)
            print("Progress reset.")
    
    progress = load_progress()
    all_courts = progress["courts"]
    completed = set(progress["completed_regions"])
    
    # Filter bounding boxes
    boxes = BBOX
    if country_filter:
        boxes = [b for b in BBOX if b[1] == country_filter]
        if not boxes:
            print(f"No bounding boxes for country '{country_filter}'. Add them to BBOX in the script.")
            sys.exit(1)
    
    print(f"Starting with {len(all_courts)} cached courts, {len(completed)} completed regions")
    print(f"Regions to process: {len(boxes)}\n")
    
    for i, (name, cc, north, south, west, east) in enumerate(boxes):
        if name in completed:
            print(f"[{i+1}/{len(boxes)}] {name} — cached, skip")
            continue
        
        if i > 0 and name not in completed:
            wait = random.randint(10, 18)
            print(f"  [pause {wait}s]")
            time.sleep(wait)
        
        print(f"[{i+1}/{len(boxes)}] {name}...", end=' ', flush=True)
        
        result = fetch_bbox(name, north, south, west, east)
        
        if result is None:
            print(" FAILED — will retry next run")
            continue
        
        if not isinstance(result, list):
            print(f" unexpected type: {type(result)}")
            continue
        
        new = 0
        for court in result:
            slug = court.get('slug') or court.get('id') or court.get('name', '').lower().replace(' ', '-')
            if slug not in all_courts:
                all_courts[slug] = court
                new += 1
        
        completed.add(name)
        progress["completed_regions"] = list(completed)
        progress["courts"] = all_courts
        save_progress(progress)
        
        print(f"found {len(result)}, {new} new → total: {len(all_courts)}")
    
    # Print sample if we got any
    if all_courts:
        sample = list(all_courts.values())[0]
        print(f"\n--- API field names (first court) ---")
        for k in sorted(sample.keys()):
            v = sample[k]
            val = str(v)[:60] if v is not None else 'null'
            print(f"  {k}: {val}")
    
    # Normalize and export
    normalized = [normalize_court(slug, c) for slug, c in all_courts.items()]
    
    with open(ENRICHED_FILE, 'w') as f:
        json.dump(normalized, f, indent=2, ensure_ascii=False)
    
    with open(CSV_FILE, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Name', 'Address', 'City', 'Province', 'Country', 'Lat', 'Lng', 'Courts', 'Indoor', 'Outdoor', 'Surface', 'Access', 'Phone', 'Email', 'Website', 'Rating', 'Reviews', 'Photo URL', 'Description'])
        for c in normalized:
            w.writerow([c['name'], c['address'], c['city'], c['province'], c['country'], c['lat'], c['lng'], c['num_courts'], c['indoor'], c['outdoor'], c['surface'], c['access'], c['phone'], c['email'], c['website'], c['rating'], c['review_count'], c['photo_url'], (c.get('description') or '')[:200]])
    
    print(f"\n{'='*50}")
    print(f"Total enriched courts: {len(all_courts)}")
    print(f"Completed regions: {len(completed)}/{len(boxes)}")
    print(f"Failed regions: {len(boxes) - len(completed)} (re-run to retry)")
    print(f"\nSaved: {ENRICHED_FILE}, {CSV_FILE}")
    print(f"Progress: {PROGRESS_FILE} (delete to start over)")

if __name__ == '__main__':
    main()
