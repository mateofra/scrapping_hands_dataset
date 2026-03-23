from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = ROOT_DIR / "scr"

SCRIPT_PATHS = {
    "open-images": SCRIPTS_DIR / "open_images_scrapping.py",
    "unsplash": SCRIPTS_DIR / "unsplash_scrapping.py",
    "wikimedia": SCRIPTS_DIR / "wikimedia_scrapping.py",
    "filtering": SCRIPTS_DIR / "filtering.py",
}

SCRIPT_ARGS = {
    "open-images": ["--split", "validation", "--max-samples", "50"],
    "unsplash": [],
    "wikimedia": [
        "--max-per-term",
        "50",
        "--limit",
        "20",
        "--sleep",
        "0.1",
        "--max-downloads",
        "30",
        "--max-consecutive-rate-limit",
        "8",
    ],
}

FILTER_TASKS = [
    (ROOT_DIR / "open_images_hands" / "images", ROOT_DIR / "open_images_hands_filtered"),
    (ROOT_DIR / "stock_hands" / "images", ROOT_DIR / "stock_hands_filtered"),
    (ROOT_DIR / "wikimedia_hands" / "images", ROOT_DIR / "wikimedia_hands_filtered"),
]


def run_script(script_name: str) -> None:
    """Ejecuta un script de la carpeta scr/ y falla si retorna error."""
    script_path = SCRIPT_PATHS[script_name]
    if not script_path.exists():
        raise FileNotFoundError(f"No se encontró el script: {script_path}")

    print(f"\n>>> Ejecutando {script_name}: {script_path}")
    subprocess.run(
        [sys.executable, str(script_path), *SCRIPT_ARGS.get(script_name, [])],
        check=True,
        cwd=ROOT_DIR,
    )


def run_filtering(input_dir: Path, output_dir: Path) -> None:
    script_path = SCRIPT_PATHS["filtering"]
    if not script_path.exists():
        raise FileNotFoundError(f"No se encontró el script: {script_path}")

    if not input_dir.exists():
        print(f"\n>>> Saltando filtrado; no existe: {input_dir}")
        return

    print(f"\n>>> Ejecutando filtering para {input_dir}")
    subprocess.run(
        [
            sys.executable,
            str(script_path),
            "--input-dir",
            str(input_dir),
            "--output-dir",
            str(output_dir),
        ],
        check=True,
        cwd=ROOT_DIR,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pipeline de dataset: scrapers + filtrado de imágenes de manos"
    )
    parser.add_argument(
        "--only",
        choices=["open-images", "unsplash", "wikimedia", "filtering", "all"],
        default="all",
        help="Ejecutar solo una etapa o todo el pipeline (por defecto: all)",
    )
    args = parser.parse_args()

    try:
        if args.only == "all":
            run_script("open-images")
            run_script("unsplash")
            run_script("wikimedia")
            for input_dir, output_dir in FILTER_TASKS:
                run_filtering(input_dir=input_dir, output_dir=output_dir)
        elif args.only == "filtering":
            for input_dir, output_dir in FILTER_TASKS:
                run_filtering(input_dir=input_dir, output_dir=output_dir)
        else:
            run_script(args.only)
        print("\nPipeline finalizado correctamente.")
    except subprocess.CalledProcessError as exc:
        print(f"\nError al ejecutar el script (código {exc.returncode}).")
        raise SystemExit(exc.returncode) from exc
    except FileNotFoundError as exc:
        print(f"\n{exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
