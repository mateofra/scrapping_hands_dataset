from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import cv2
import mediapipe as mp


IMAGE_EXTENSIONS = ("*.jpg", "*.jpeg", "*.png", "*.webp")


def iter_images(input_dir: Path):
    for pattern in IMAGE_EXTENSIONS:
        yield from input_dir.glob(pattern)


def filtrar_manos(
    input_dir: Path,
    output_dir: Path,
    min_detection_confidence: float = 0.6,
    max_num_hands: int = 2,
) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)

    mp_hands = mp.solutions.hands
    hands = mp_hands.Hands(
        static_image_mode=True,
        max_num_hands=max_num_hands,
        min_detection_confidence=min_detection_confidence,
    )

    anotaciones = {}
    descartadas = 0
    total_leidas = 0

    for img_path in iter_images(input_dir):
        total_leidas += 1
        img = cv2.imread(str(img_path))
        if img is None:
            continue

        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb)

        if not result.multi_hand_landmarks:
            descartadas += 1
            continue

        landmarks_por_mano = []
        for hand_landmarks in result.multi_hand_landmarks:
            puntos = [[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark]
            landmarks_por_mano.append(puntos)

        anotaciones[img_path.stem] = {
            "num_manos": len(landmarks_por_mano),
            "landmarks": landmarks_por_mano,
        }

        shutil.copy(img_path, output_dir / img_path.name)

    with open(output_dir / "annotations.json", "w", encoding="utf-8") as f:
        json.dump(anotaciones, f, ensure_ascii=False)

    print(f"Input: {input_dir}")
    print(f"Output: {output_dir}")
    print(f"Imágenes leídas: {total_leidas}")
    print(f"Imágenes válidas: {len(anotaciones)}")
    print(f"Descartadas (sin mano): {descartadas}")

    total_procesadas = len(anotaciones) + descartadas
    tasa = (len(anotaciones) / total_procesadas * 100) if total_procesadas else 0.0
    print(f"Tasa de éxito: {tasa:.1f}%")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Filtrado de imágenes con MediaPipe")
    parser.add_argument(
        "--input-dir",
        required=True,
        type=Path,
        help="Directorio de entrada con imágenes",
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        type=Path,
        help="Directorio de salida para imágenes válidas y annotations.json",
    )
    parser.add_argument(
        "--min-detection-confidence",
        type=float,
        default=0.6,
        help="Umbral de confianza de detección",
    )
    parser.add_argument(
        "--max-num-hands",
        type=int,
        default=2,
        help="Número máximo de manos por imagen",
    )
    args = parser.parse_args()

    if not args.input_dir.exists():
        print(f"No existe el directorio de entrada: {args.input_dir}")
        return 1

    return filtrar_manos(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        min_detection_confidence=args.min_detection_confidence,
        max_num_hands=args.max_num_hands,
    )


if __name__ == "__main__":
    raise SystemExit(main())