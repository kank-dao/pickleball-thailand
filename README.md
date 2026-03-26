# Pickleball Thailand 🏓🇹🇭

Directory of all pickleball courts in Thailand. Scraped from Pickleheads, enriched with Google Places data.

## Data

- **`courts.json`** — 44 courts with name, province, region, Pickleheads URL
- Source: [pickleheads.com](https://www.pickleheads.com) sitemap (March 2026)

### Coverage
| Region | Courts |
|--------|--------|
| Central (Bangkok area) | 17 |
| Northern (Chiang Mai) | 6 |
| Eastern (Chon Buri, Rayong) | 6 |
| Western (Hua Hin) | 6 |
| Southern (Phuket, Samui) | 6 |
| Northeastern | 2 |

## Enrichment Scripts

### 1. From Pickleheads (run from your machine — Cloudflare blocks servers)
```bash
pip install requests beautifulsoup4
python3 enrich_from_pickleheads.py
```
Scrapes each court page for: address, coordinates, court count, indoor/outdoor, photos.

### 2. From Google Places (needs API key)
```bash
GOOGLE_MAPS_API_KEY=your_key python3 enrich_from_google.py
```
Adds: lat/lng, Google rating, review count, photos, formatted address.

## Schema

```json
{
  "name": "Sports Life Hua Hin",
  "slug": "sports-life-hua-hin",
  "province": "Prachuap Khiri Khan",
  "area": "Thap Tai",
  "region": "Western",
  "url": "https://www.pickleheads.com/courts/th/...",
  "source": "pickleheads",
  "address": null,
  "lat": null,
  "lng": null,
  "num_courts": null,
  "indoor": null,
  "phone": null,
  "website": null,
  "rating": null,
  "photo_url": null
}
```
