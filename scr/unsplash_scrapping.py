from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import requests


def has_real_key(value: str) -> bool:
    return bool(value and "YOUR_" not in value)

# ── Unsplash ──────────────────────────────────────────────
def download_unsplash(session: requests.Session, output_dir: Path, key: str, query="hand", max_images=500, sleep_seconds=1.2):
    downloaded = 0
    page = 1

    while downloaded < max_images:
        try:
            r = session.get(
                "https://api.unsplash.com/search/photos",
                headers={"Authorization": f"Client-ID {key}"},
                params={"query": query, "per_page": 30, "page": page},
                timeout=20,
            )
            if r.status_code == 401:
                print("Unsplash: API key inválida o ausente. Se omite esta fuente.")
                break
            r.raise_for_status()
            results = r.json().get("results", [])
        except (requests.RequestException, ValueError) as exc:
            print(f"Unsplash: error consultando API: {exc}")
            break

        if not results:
            break

        for photo in results:
            url = photo["urls"]["regular"]   # 1080px, free tier
            img_id = photo["id"]

            try:
                img_resp = session.get(url, timeout=20)
                img_resp.raise_for_status()
                img_path = output_dir / "images" / f"unsplash_{img_id}.jpg"
                with open(img_path, "wb") as f:
                    f.write(img_resp.content)

                # Attribution required by Unsplash license
                meta = {
                    "id": img_id,
                    "source": "unsplash",
                    "license": "Unsplash License (commercial use allowed)",
                    "photographer": photo["user"]["name"],
                    "profile": photo["user"]["links"]["html"],
                    "url": photo["links"]["html"]
                }
                with open(output_dir / "metadata" / f"unsplash_{img_id}.json", "w", encoding="utf-8") as f:
                    json.dump(meta, f, indent=2)

                downloaded += 1
                print(f"[Unsplash {downloaded}] {img_id}")

            except Exception as e:
                print(f"Error: {e}")

            time.sleep(sleep_seconds)

        page += 1

    return downloaded

# ── Pexels ────────────────────────────────────────────────
def download_pexels(session: requests.Session, output_dir: Path, key: str, query="hand", max_images=500, sleep_seconds=0.5):
    downloaded = 0
    page = 1

    while downloaded < max_images:
        try:
            r = session.get(
                "https://api.pexels.com/v1/search",
                headers={"Authorization": key},
                params={"query": query, "per_page": 40, "page": page},
                timeout=20,
            )
            if r.status_code in (401, 403):
                print("Pexels: API key inválida o ausente. Se omite esta fuente.")
                break
            r.raise_for_status()
            photos = r.json().get("photos", [])
        except (requests.RequestException, ValueError) as exc:
            print(f"Pexels: error consultando API: {exc}")
            break

        if not photos:
            break

        for photo in photos:
            url = photo["src"]["large"]   # ~1280px
            img_id = photo["id"]

            try:
                img_resp = session.get(url, timeout=20)
                img_resp.raise_for_status()
                img_path = output_dir / "images" / f"pexels_{img_id}.jpg"
                with open(img_path, "wb") as f:
                    f.write(img_resp.content)

                meta = {
                    "id": img_id,
                    "source": "pexels",
                    "license": "Pexels License (commercial use allowed)",
                    "photographer": photo["photographer"],
                    "url": photo["url"]
                }
                with open(output_dir / "metadata" / f"pexels_{img_id}.json", "w", encoding="utf-8") as f:
                    json.dump(meta, f, indent=2)

                downloaded += 1
                print(f"[Pexels {downloaded}] {img_id}")

            except Exception as e:
                print(f"Error: {e}")

            time.sleep(sleep_seconds)

        page += 1

    return downloaded

def main() -> int:
    parser = argparse.ArgumentParser(description="Scraper de Unsplash y Pexels para imágenes de manos")
    parser.add_argument("--max-images", type=int, default=200, help="Máximo de imágenes por query y proveedor")
    parser.add_argument("--sleep-between-queries", type=float, default=5.0, help="Espera entre queries")
    parser.add_argument("--output-dir", type=Path, default=Path("stock_hands"), help="Directorio de salida")
    args = parser.parse_args()

    unsplash_key = os.getenv("UNSPLASH_ACCESS_KEY", "YOUR_UNSPLASH_ACCESS_KEY")
    pexels_key = os.getenv("PEXELS_API_KEY", "YOUR_PEXELS_API_KEY")

    output_dir = args.output_dir
    (output_dir / "images").mkdir(parents=True, exist_ok=True)
    (output_dir / "metadata").mkdir(parents=True, exist_ok=True)

    search_queries = ["hand", "human hand", "hand gesture", "fingers", "palm hand"]
    session = requests.Session()

    for query in search_queries:
        if has_real_key(unsplash_key):
            print(f"\n=== Unsplash: '{query}' ===")
            download_unsplash(session, output_dir, unsplash_key, query=query, max_images=args.max_images)
        else:
            print("Unsplash: define UNSPLASH_ACCESS_KEY para habilitar esta fuente.")

        if has_real_key(pexels_key):
            print(f"\n=== Pexels: '{query}' ===")
            download_pexels(session, output_dir, pexels_key, query=query, max_images=args.max_images)
        else:
            print("Pexels: define PEXELS_API_KEY para habilitar esta fuente.")

        if has_real_key(unsplash_key) or has_real_key(pexels_key):
            time.sleep(args.sleep_between_queries)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())