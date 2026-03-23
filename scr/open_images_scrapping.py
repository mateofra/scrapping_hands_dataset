from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import fiftyone.zoo as foz
import cv2
import mediapipe as mp


def main() -> int:
    parser = argparse.ArgumentParser(description="Descarga y anota manos desde Open Images")
    parser.add_argument("--split", default="train", choices=["train", "validation", "test"])
    parser.add_argument("--max-samples", type=int, default=200)
    parser.add_argument("--output-dir", type=Path, default=Path("open_images_hands"))
    parser.add_argument("--dataset-name", default="open_images_hands")
    args = parser.parse_args()

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        dataset = foz.load_zoo_dataset(
            "open-images-v7",
            split=args.split,
            label_types=["detections"],
            classes=["Human hand"],
            max_samples=args.max_samples,
            dataset_name=args.dataset_name,
        )
    except Exception as exc:
        print(f"Error cargando Open Images con FiftyOne: {exc}")
        return 1

    print(f"Downloaded: {len(dataset)} images with Human hand label")

    (output_dir / "images").mkdir(exist_ok=True)
    (output_dir / "annotations").mkdir(exist_ok=True)

    annotations = {}
    for sample in dataset:
        img_id = Path(sample.filepath).stem
        dest = output_dir / "images" / f"{img_id}.jpg"
        shutil.copy(sample.filepath, dest)

        boxes = []
        if sample.detections:
            for det in sample.detections.detections:
                if det.label == "Human hand":
                    boxes.append(
                        {
                            "bbox": list(det.bounding_box),
                            "label": det.label,
                            "confidence": det.confidence or 1.0,
                        }
                    )

        annotations[img_id] = {
            "license": "CC-BY 4.0",
            "source": "Open Images V7",
            "num_hands": len(boxes),
            "detections": boxes,
        }

    with open(output_dir / "annotations" / "open_images_hands.json", "w", encoding="utf-8") as f:
        json.dump(annotations, f, indent=2)

    print(f"Exported {len(annotations)} annotated images")

    mp_hands = mp.solutions.hands
    hands_detector = mp_hands.Hands(
        static_image_mode=True,
        max_num_hands=2,
        min_detection_confidence=0.5,
    )

    landmarks_data = {}
    filtered_out = 0

    for img_path in (output_dir / "images").glob("*.jpg"):
        img = cv2.imread(str(img_path))
        if img is None:
            continue

        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        result = hands_detector.process(rgb)

        if not result.multi_hand_landmarks:
            filtered_out += 1
            continue

        landmarks_data[img_path.stem] = {
            "num_hands": len(result.multi_hand_landmarks),
            "landmarks": [
                [[lm.x, lm.y, lm.z] for lm in hand.landmark] for hand in result.multi_hand_landmarks
            ],
        }

    with open(output_dir / "annotations" / "landmarks.json", "w", encoding="utf-8") as f:
        json.dump(landmarks_data, f, indent=2)

    print(f"Images with landmarks: {len(landmarks_data)}")
    print(f"Filtered out (no hand detected): {filtered_out}")
    total = len(landmarks_data) + filtered_out
    success = (len(landmarks_data) / total * 100) if total else 0.0
    print(f"Success rate: {success:.1f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())