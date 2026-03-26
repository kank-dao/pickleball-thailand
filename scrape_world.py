#!/usr/bin/env python3
"""
Scrape ALL pickleball courts worldwide from Pickleheads sitemap.
The sitemap XML is NOT Cloudflare-protected — works from any server.

Resumable: saves progress after each chunk. Re-run to continue.
"""

import json
import urllib.request
import re
import os
import time
import csv
import sys

SITEMAP_URL = "https://www.pickleheads.com/sitemap.xml?section=courts"
RAW_FILE = "world_courts_urls.json"
PARSED_FILE = "world_courts.json"
CSV_FILE = "world_courts.csv"
CHUNK_SIZE = 500_000  # bytes per read

# Country code to name mapping
COUNTRY_NAMES = {
    'us': 'United States', 'ca': 'Canada', 'gb': 'United Kingdom', 'au': 'Australia',
    'th': 'Thailand', 'mx': 'Mexico', 'in': 'India', 'my': 'Malaysia', 'sg': 'Singapore',
    'ph': 'Philippines', 'id': 'Indonesia', 'vn': 'Vietnam', 'kr': 'South Korea',
    'jp': 'Japan', 'tw': 'Taiwan', 'hk': 'Hong Kong', 'cn': 'China',
    'de': 'Germany', 'fr': 'France', 'es': 'Spain', 'it': 'Italy', 'pt': 'Portugal',
    'nl': 'Netherlands', 'be': 'Belgium', 'ch': 'Switzerland', 'at': 'Austria',
    'se': 'Sweden', 'no': 'Norway', 'dk': 'Denmark', 'fi': 'Finland',
    'ie': 'Ireland', 'pl': 'Poland', 'cz': 'Czech Republic', 'hr': 'Croatia',
    'gr': 'Greece', 'ro': 'Romania', 'hu': 'Hungary', 'bg': 'Bulgaria',
    'br': 'Brazil', 'ar': 'Argentina', 'cl': 'Chile', 'co': 'Colombia',
    'pe': 'Peru', 'ec': 'Ecuador', 'cr': 'Costa Rica', 'pa': 'Panama',
    'do': 'Dominican Republic', 'jm': 'Jamaica', 'tt': 'Trinidad and Tobago',
    'ky': 'Cayman Islands', 'bb': 'Barbados', 'bs': 'Bahamas',
    'za': 'South Africa', 'ke': 'Kenya', 'ng': 'Nigeria', 'gh': 'Ghana',
    'eg': 'Egypt', 'ma': 'Morocco', 'tn': 'Tunisia',
    'ae': 'UAE', 'sa': 'Saudi Arabia', 'qa': 'Qatar', 'bh': 'Bahrain',
    'il': 'Israel', 'tr': 'Turkey', 'cy': 'Cyprus', 'ge': 'Georgia',
    'nz': 'New Zealand', 'fj': 'Fiji',
    'ni': 'Nicaragua', 'gt': 'Guatemala', 'hn': 'Honduras', 'sv': 'El Salvador',
    'bz': 'Belize', 'uy': 'Uruguay', 'py': 'Paraguay', 'bo': 'Bolivia',
    'np': 'Nepal', 'lk': 'Sri Lanka', 'bd': 'Bangladesh', 'pk': 'Pakistan',
}

def slug_to_name(slug):
    if not slug:
        return ''
    # Remove common prefixes
    for prefix in ['chang-wat-', 'tambon-', 'muang-', 'amphoe-', 'khwaeng-', 'khet-']:
        slug = slug.replace(prefix, '')
    return slug.replace('-', ' ').title()

def download_sitemap():
    """Download the full courts sitemap. Can be large (10MB+)."""
    print("Downloading courts sitemap...", flush=True)
    
    req = urllib.request.Request(SITEMAP_URL)
    req.add_header('User-Agent', 'Mozilla/5.0')
    
    with urllib.request.urlopen(req, timeout=120) as resp:
        total = int(resp.headers.get('content-length', 0))
        data = b''
        while True:
            chunk = resp.read(CHUNK_SIZE)
            if not chunk:
                break
            data += chunk
            mb = len(data) / 1024 / 1024
            if total:
                pct = len(data) / total * 100
                print(f"\r  Downloaded {mb:.1f}MB ({pct:.0f}%)", end='', flush=True)
            else:
                print(f"\r  Downloaded {mb:.1f}MB", end='', flush=True)
    
    print(f"\n  Total: {len(data) / 1024 / 1024:.1f}MB")
    return data.decode('utf-8')

def parse_urls(xml_text):
    """Extract all court URLs from sitemap XML."""
    urls = re.findall(r'<loc>(https://www\.pickleheads\.com/courts/[^<]+)</loc>', xml_text)
    print(f"  Found {len(urls)} court URLs")
    return urls

def parse_court_url(url):
    """Parse a court URL into structured data."""
    # Format: /courts/{country}/{province}/{area}/{slug}
    path = url.replace('https://www.pickleheads.com/courts/', '')
    parts = path.split('/')
    
    if len(parts) < 2:
        return None
    
    country_code = parts[0]
    province_slug = parts[1] if len(parts) > 1 else ''
    area_slug = parts[2] if len(parts) > 2 else ''
    court_slug = parts[3] if len(parts) > 3 else parts[-1]
    
    # Handle edge cases
    if not court_slug or court_slug == country_code:
        court_slug = parts[-1]
    
    return {
        'name': slug_to_name(court_slug),
        'slug': court_slug,
        'country_code': country_code,
        'country': COUNTRY_NAMES.get(country_code, country_code.upper()),
        'province': slug_to_name(province_slug),
        'area': slug_to_name(area_slug) if area_slug and area_slug != 'thailand' and area_slug != country_code else '',
        'url': url,
        'source': 'pickleheads_sitemap',
    }

def main():
    # Check for resume
    if os.path.exists(RAW_FILE):
        with open(RAW_FILE) as f:
            urls = json.load(f)
        print(f"Resuming with {len(urls)} cached URLs")
    else:
        xml = download_sitemap()
        urls = parse_urls(xml)
        with open(RAW_FILE, 'w') as f:
            json.dump(urls, f)
        print(f"Saved {len(urls)} URLs to {RAW_FILE}")
    
    # Parse all URLs
    print(f"\nParsing {len(urls)} court URLs...")
    courts = []
    errors = 0
    for url in urls:
        parsed = parse_court_url(url)
        if parsed:
            courts.append(parsed)
        else:
            errors += 1
    
    print(f"  Parsed: {len(courts)} courts, {errors} errors")
    
    # Stats
    by_country = {}
    for c in courts:
        by_country[c['country']] = by_country.get(c['country'], 0) + 1
    
    print(f"\n{'='*50}")
    print(f"TOTAL: {len(courts)} pickleball courts worldwide")
    print(f"{'='*50}")
    print(f"\nTop 20 countries:")
    for country, count in sorted(by_country.items(), key=lambda x: -x[1])[:20]:
        print(f"  {country}: {count:,}")
    
    remaining = sum(v for k, v in sorted(by_country.items(), key=lambda x: -x[1])[20:])
    remaining_countries = len(by_country) - 20
    if remaining > 0:
        print(f"  ... and {remaining:,} more across {remaining_countries} countries")
    
    # Thailand detail
    th_courts = [c for c in courts if c['country_code'] == 'th']
    if th_courts:
        print(f"\n--- Thailand: {len(th_courts)} courts ---")
        th_provinces = {}
        for c in th_courts:
            th_provinces[c['province']] = th_provinces.get(c['province'], 0) + 1
        for prov, count in sorted(th_provinces.items(), key=lambda x: -x[1]):
            print(f"  {prov}: {count}")
    
    # Save
    with open(PARSED_FILE, 'w') as f:
        json.dump(courts, f, indent=2, ensure_ascii=False)
    
    with open(CSV_FILE, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Name', 'Country', 'Country Code', 'Province', 'Area', 'Slug', 'Pickleheads URL'])
        for c in courts:
            w.writerow([c['name'], c['country'], c['country_code'], c['province'], c['area'], c['slug'], c['url']])
    
    print(f"\nSaved:")
    print(f"  {PARSED_FILE} ({len(courts)} courts)")
    print(f"  {CSV_FILE}")
    print(f"  {RAW_FILE} (raw URLs for resume)")

if __name__ == '__main__':
    main()
