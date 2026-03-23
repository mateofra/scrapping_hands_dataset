from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import requests


BASE_URL = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "dataset-hands-scraper/1.0 (local script)"


def search_images(session: requests.Session, search_term: str, limit: int = 50, offset: int = 0):
    """Consulta Wikimedia Commons y devuelve JSON o un dict vacío si falla."""
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {search_term}",
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "gsroffset": offset,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size",
        "iiurlwidth": 512,
    }
    try:
        response = session.get(BASE_URL, params=params, timeout=20)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.JSONDecodeError:
        print("Advertencia: respuesta no JSON de Wikimedia; se omite esta página.")
        return {}
    except requests.RequestException as exc:
        print(f"Advertencia: error de red/HTTP consultando Wikimedia: {exc}")
        return {}


def get_license(extmetadata):
    """Extrae licencia y autor desde extmetadata."""
    license_name = extmetadata.get("LicenseShortName", {}).get("value", "unknown")
    artist = extmetadata.get("Artist", {}).get("value", "unknown")
    return license_name, artist


def is_commercial_license(license_name):
    """Solo acepta CC0, CC BY, CC BY-SA y Public Domain."""
    allowed = ["CC0", "CC BY", "CC BY-SA", "Public Domain"]
    return any(lic.lower() in license_name.lower() for lic in allowed)


def main() -> int:
    parser = argparse.ArgumentParser(description="Descarga imágenes de manos desde Wikimedia Commons")
    parser.add_argument("--max-per-term", type=int, default=500, help="Máximo por término de búsqueda")
    parser.add_argument("--limit", type=int, default=50, help="Tamaño de página de la API")
    parser.add_argument("--sleep", type=float, default=0.2, help="Espera entre descargas")
    parser.add_argument("--max-downloads", type=int, default=200, help="Máximo total de imágenes a guardar")
    parser.add_argument(
        "--max-consecutive-rate-limit",
        type=int,
        default=20,
        help="Cortar proceso tras esta racha de errores 429",
    )
    parser.add_argument("--output-dir", type=Path, default=Path("wikimedia_hands"), help="Carpeta de salida")
    args = parser.parse_args()

    output_dir = args.output_dir
    (output_dir / "images").mkdir(parents=True, exist_ok=True)
    (output_dir / "metadata").mkdir(parents=True, exist_ok=True)

    search_terms = ["human hand", "hand gesture", "mano humana", "hand palm"]
    downloaded = 0
    consecutive_rate_limit = 0

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    for term in search_terms:
        if downloaded >= args.max_downloads:
            break

        print(f"\n=== Wikimedia: '{term}' ===")
        for offset in range(0, args.max_per_term, args.limit):
            if downloaded >= args.max_downloads:
                break

            data = search_images(session, term, limit=args.limit, offset=offset)
            pages = data.get("query", {}).get("pages", {})

            if not pages:
                break

            for page in pages.values():
                if downloaded >= args.max_downloads:
                    break

                imageinfo = page.get("imageinfo", [{}])[0]
                url = imageinfo.get("thumburl") or imageinfo.get("url")
                extmeta = imageinfo.get("extmetadata", {})

                if not url:
                    continue

                license_name, artist = get_license(extmeta)
                if not is_commercial_license(license_name):
                    continue

                img_name = f"wiki_{downloaded:05d}.jpg"
                try:
                    img_resp = session.get(url, timeout=20)
                    img_resp.raise_for_status()

                    with open(output_dir / "images" / img_name, "wb") as f:
                        f.write(img_resp.content)

                    meta = {
                        "file": img_name,
                        "source": page.get("title"),
                        "license": license_name,
                        "artist": artist,
                        "url": imageinfo.get("url"),
                    }
                    with open(output_dir / "metadata" / f"{img_name}.json", "w", encoding="utf-8") as f:
                        json.dump(meta, f, ensure_ascii=False, indent=2)

                    downloaded += 1
                    consecutive_rate_limit = 0
                    print(f"[{downloaded}] {img_name} - {license_name}")
                except requests.RequestException as exc:
                    print(f"Advertencia: error descargando imagen: {exc}")
                    if "429" in str(exc):
                        consecutive_rate_limit += 1
                        if consecutive_rate_limit >= args.max_consecutive_rate_limit:
                            print("Demasiados 429 consecutivos; se detiene Wikimedia para evitar bloqueo.")
                            print(f"\nTotal downloaded: {downloaded}")
                            return 0

                time.sleep(args.sleep)

    print(f"\nTotal downloaded: {downloaded}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())