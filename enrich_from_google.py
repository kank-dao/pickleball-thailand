#!/usr/bin/env python3
"""
Enrich courts.json with Google Places data (coordinates, ratings, photos).
Requires GOOGLE_MAPS_API_KEY env var.

Usage:
  GOOGLE_MAPS_API_KEY=your_key python3 enrich_from_google.py
"""

import json
import os
import sys
import time
import urllib.request
import urllib.parse

API_KEY = os.environ.get('GOOGLE_MAPS_API_KEY')
if not API_KEY:
    print("Set GOOGLE_MAPS_API_KEY environment variable")
    sys.exit(1)

with open('courts.json') as f:
    courts = json.load(f)

def google_find_place(query, location_bias=None):
    """Find a place using Google Places API."""
    params = {
        'input': query,
        'inputtype': 'textquery',
        'fields': 'place_id,name,formatted_address,geometry,rating,user_ratings_total,photos,types',
        'key': API_KEY,
    }
    if location_bias:
        params['locationbias'] = f'circle:50000@{location_bias}'
    
    url = f"https://maps.googleapis.com/maps/api/place/findplacefromtext/json?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode())

def get_photo_url(photo_reference, max_width=800):
    return f"https://maps.googleapis.com/maps/api/place/photo?maxwidth={max_width}&photo_reference={photo_reference}&key={API_KEY}"

enriched = 0
for i, court in enumerate(courts):
    if court.get('lat') and court.get('rating'):
        print(f"[{i+1}] {court['name']} — already enriched, skip")
        continue
    
    query = f"{court['name']} pickleball {court['province']} Thailand"
    print(f"[{i+1}/{len(courts)}] Searching: {query}...", end=' ', flush=True)
    
    try:
        result = google_find_place(query)
        candidates = result.get('candidates', [])
        
        if not candidates:
            # Try simpler query
            query = f"{court['name']} {court['province']} Thailand"
            result = google_find_place(query)
            candidates = result.get('candidates', [])
        
        if candidates:
            place = candidates[0]
            geo = place.get('geometry', {}).get('location', {})
            court['lat'] = court['lat'] or geo.get('lat')
            court['lng'] = court['lng'] or geo.get('lng')
            court['address'] = court['address'] or place.get('formatted_address')
            court['rating'] = court['rating'] or place.get('rating')
            court['google_place_id'] = place.get('place_id')
            court['google_name'] = place.get('name')
            court['review_count'] = place.get('user_ratings_total')
            
            photos = place.get('photos', [])
            if photos and not court['photo_url']:
                court['photo_url'] = get_photo_url(photos[0]['photo_reference'])
            
            enriched += 1
            print(f"✓ ({place.get('name')})")
        else:
            print("no results")
    
    except Exception as e:
        print(f"Error: {e}")
    
    time.sleep(0.3)

with open('courts.json', 'w') as f:
    json.dump(courts, f, indent=2, ensure_ascii=False)

print(f"\nDone! Enriched {enriched}/{len(courts)} courts from Google Places.")
