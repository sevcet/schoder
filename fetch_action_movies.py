import os
import json
import requests
import time

API_KEY = os.environ.get("e35d7c6d923368eb473f6ed8c97658c5")
BASE_URL = "https://api.themoviedb.org/3"
LANGUAGE = "sr"          # srpski – žanrovi i opisi na ćirilici
GENRE_ACTION = 28        # ID za akcioni žanr
TARGET_COUNT = 100
OUTPUT_FILE = "action_movies.json"

def get_genre_map():
    """Vraća mapu genre_id -> naziv žanra na srpskom."""
    r = requests.get(f"{BASE_URL}/genre/movie/list",
                     params={"api_key": API_KEY, "language": LANGUAGE})
    r.raise_for_status()
    return {g["id"]: g["name"] for g in r.json().get("genres", [])}

def fetch_movies():
    movies, page, genre_map = [], 1, get_genre_map()

    while len(movies) < TARGET_COUNT:
        params = {
            "api_key": API_KEY,
            "with_genres": GENRE_ACTION,
            "sort_by": "popularity.desc",
            "page": page,
            "language": LANGUAGE,
        }
        r = requests.get(f"{BASE_URL}/discover/movie", params=params)
        r.raise_for_status()
        data = r.json()
        results = data.get("results", [])
        if not results:
            break
        remaining = TARGET_COUNT - len(movies)
        movies.extend(results[:remaining])
        if page >= data.get("total_pages", 0):
            break
        page += 1
        time.sleep(0.25)  # fini prema API-ju

    return movies, genre_map

def build_json(movies, genre_map):
    items = []
    for m in movies:
        release = (m.get("release_date") or "")[:4]
        year = int(release) if release.isdigit() else None
        poster = m.get("poster_path")
        genres = [genre_map.get(gid, "") for gid in m.get("genre_ids", [])]
        genres = [g for g in genres if g]

        items.append({
            "id": str(m["id"]),
            "title": m.get("title") or m.get("original_title") or "",
            "year": year,
            "genre": ", ".join(genres),
            "description": m.get("overview") or "Nema opisa.",
            "imageUrl": f"https://image.tmdb.org/t/p/original{poster}" if poster else "",
            "embedUrl": f"https://vidsrc.to/embed/movie/{m['id']}",
            "type": "embed"
        })
    return items

if __name__ == "__main__":
    if not API_KEY:
        raise SystemExit("TMDB_API_KEY nije postavljen.")

    raw, genres = fetch_movies()
    payload = {
        "version": 1,
        "name": "MyVideoBox Katalog",
        "description": "Automatski generisan katalog – Akcioni filmovi",
        "items": build_json(raw, genres),
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"Sačuvano {len(payload['items'])} filmova u {OUTPUT_FILE}")