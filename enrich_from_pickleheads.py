#!/usr/bin/env python3
"""
Enrich courts.json by scraping individual Pickleheads pages.
Run this from YOUR machine (not server) to bypass Cloudflare.

Usage:
  python3 enrich_from_pickleheads.py

Requires: pip install requests beautifulsoup4
"""

import json
import time
import re
import sys

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("Install deps: pip install requests beautifulsoup4")
    sys.exit(1)

with open('courts.json') as f:
    courts = json.load(f)

headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
}

enriched = 0
for i, court in enumerate(courts):
    url = court['url']
    print(f"[{i+1}/{len(courts)}] {court['name']}...", end=' ', flush=True)
    
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        if resp.status_code != 200:
            print(f"HTTP {resp.status_code}")
            time.sleep(2)
            continue
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        # Try to extract structured data (JSON-LD)
        for script in soup.find_all('script', type='application/ld+json'):
            try:
                data = json.loads(script.string)
                if isinstance(data, list):
                    data = data[0]
                if data.get('@type') in ('SportsActivityLocation', 'Place', 'LocalBusiness'):
                    addr = data.get('address', {})
                    court['address'] = addr.get('streetAddress', court['address'])
                    geo = data.get('geo', {})
                    if geo:
                        court['lat'] = float(geo.get('latitude', 0)) or court['lat']
                        court['lng'] = float(geo.get('longitude', 0)) or court['lng']
                    court['phone'] = data.get('telephone', court['phone'])
                    court['website'] = data.get('url', court['website'])
                    if data.get('aggregateRating'):
                        court['rating'] = float(data['aggregateRating'].get('ratingValue', 0)) or court['rating']
                    img = data.get('image')
                    if img:
                        court['photo_url'] = img if isinstance(img, str) else (img[0] if isinstance(img, list) else court['photo_url'])
            except (json.JSONDecodeError, ValueError, TypeError):
                pass
        
        # Try meta tags
        og_img = soup.find('meta', property='og:image')
        if og_img and not court['photo_url']:
            court['photo_url'] = og_img.get('content')
        
        # Try to find court count from page text
        text = soup.get_text()
        court_match = re.search(r'(\d+)\s*(?:pickleball\s+)?courts?', text, re.IGNORECASE)
        if court_match and not court['num_courts']:
            court['num_courts'] = int(court_match.group(1))
        
        # Indoor/outdoor
        if re.search(r'\bindoor\b', text, re.IGNORECASE):
            court['indoor'] = True
        elif re.search(r'\boutdoor\b', text, re.IGNORECASE):
            court['indoor'] = False
        
        enriched += 1
        print("✓")
        
    except Exception as e:
        print(f"Error: {e}")
    
    time.sleep(1.5)  # Be respectful

with open('courts.json', 'w') as f:
    json.dump(courts, f, indent=2, ensure_ascii=False)

print(f"\nDone! Enriched {enriched}/{len(courts)} courts.")
