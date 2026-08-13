"""Generate a synthetic JSON dataset of task descriptions labeled with the
best-suited YOLO model family, based on the "YOLO Model Families" chart.

Usage: python generate_dataset.py [--samples-per-family 120] [--out dataset.json]
"""

import argparse
import json
import random

FAMILIES = {
    "YOLOv5": {
        "description": "The classic and most widely used YOLO family. Great balance of speed and accuracy.",
        "variants": ["v5n", "v5s", "v5m", "v5l", "v5x"],
        "use_cases": [
            "a general purpose object detector with a good balance of speed and accuracy",
            "the most widely used and battle-tested detection model",
            "a classic detector with tons of community tutorials and support",
            "a reliable baseline object detection model for my first project",
            "a well documented detector that is easy to get started with",
            "detecting common objects in images with a proven stable model",
        ],
    },
    "YOLOv6": {
        "description": "Optimized for industrial deployment. Better training stability and efficiency.",
        "variants": ["n", "s", "m", "l", "x"],
        "use_cases": [
            "an object detector optimized for industrial deployment",
            "detecting defects on a factory production line efficiently",
            "a model with better training stability for manufacturing quality control",
            "an efficient detector to deploy in an industrial inspection system",
            "a detection model for warehouse automation with stable training",
        ],
    },
    "YOLOv7": {
        "description": "High accuracy with efficient training. Designed for real-world applications.",
        "variants": ["tiny", "w6", "e6", "d6", "w6e", "e6e", "d6e"],
        "use_cases": [
            "a high accuracy detector that still trains efficiently",
            "a detection model designed for demanding real-world applications",
            "an accurate detector I can train quickly on my own data",
            "state of the art accuracy without extremely long training times",
            "a real-world surveillance detector with strong accuracy",
        ],
    },
    "YOLOv8": {
        "description": "State-of-the-art performance. Flexible for detection, segmentation, classification, and pose.",
        "variants": ["n", "s", "m", "l", "x"],
        "use_cases": [
            "one flexible model that can do detection, segmentation, classification and pose",
            "a state of the art multi-task vision model",
            "a versatile model so I can switch between detection and segmentation later",
            "a modern all-round model with the best ecosystem and tooling",
            "a flexible framework covering many vision tasks in one API",
        ],
    },
    "YOLOv9": {
        "description": "Programmable gradient information and efficient design for better performance.",
        "variants": ["t", "s", "m", "c", "e"],
        "use_cases": [
            "a detector using programmable gradient information for better performance",
            "an efficient architecture that squeezes more accuracy from fewer parameters",
            "a cutting edge detector with improved information flow during training",
            "a research-grade detector with novel gradient-based design",
        ],
    },
    "YOLOv10": {
        "description": "End-to-end training with consistent performance and lower latency.",
        "variants": ["n", "s", "m", "b", "l", "x"],
        "use_cases": [
            "an end-to-end detector with lower latency",
            "a detector without NMS post-processing for faster inference",
            "consistent detection performance with minimal latency overhead",
            "a low latency detector for real-time video streams",
        ],
    },
    "YOLO11": {
        "description": "Improved accuracy and speed. Enhanced features and training.",
        "variants": ["n", "s", "m", "l", "x"],
        "use_cases": [
            "the latest ultralytics model with improved accuracy and speed",
            "an enhanced successor to yolov8 with better training features",
            "a recent model with the best accuracy-speed trade-off available",
            "an up to date detector with enhanced feature extraction",
        ],
    },
    "YOLO26": {
        "description": "NMS-free by default with one-to-one head. Faster, simpler, and deployment-ready.",
        "variants": ["nano", "small", "medium", "large", "xlarge"],
        "use_cases": [
            "an NMS-free detector that is simple to deploy",
            "a deployment-ready model with a one-to-one prediction head",
            "the simplest possible export pipeline without NMS post-processing",
            "a faster simpler detector built for easy production deployment",
        ],
    },
    "YOLO-NAS": {
        "description": "Neural Architecture Search for better accuracy-speed trade-off. Auto-designed for your data.",
        "variants": ["s", "m", "l"],
        "use_cases": [
            "a neural architecture search model auto-designed for the best trade-off",
            "an automatically optimized architecture for my specific dataset",
            "a NAS-based detector with a superior accuracy-speed trade-off",
            "a machine-designed architecture instead of a hand-crafted one",
        ],
    },
    "YOLOX": {
        "description": "Anchor-free and decoupled head design for high performance and simplicity.",
        "variants": ["s", "m", "l", "x", "x1"],
        "use_cases": [
            "an anchor-free detector with a decoupled head",
            "a simple anchor-free design that is easy to understand and modify",
            "a high performance detector without anchor box tuning",
            "an anchor-free model for research experimentation",
        ],
    },
    "YOLO-World": {
        "description": "Open-vocabulary detection. Detect any object with text guidance.",
        "variants": ["v1", "v2"],
        "use_cases": [
            "detecting arbitrary objects described by text prompts",
            "an open vocabulary detector that finds objects without retraining",
            "zero-shot detection of custom object classes using text guidance",
            "detecting objects that were never in the training set via language prompts",
            "a prompt-based detector for open-ended categories",
        ],
    },
    "YOLO-SEG": {
        "description": "Instance segmentation with precise masks. For pixel-level understanding.",
        "variants": ["v8-seg", "v8-seg+"],
        "use_cases": [
            "instance segmentation with precise pixel-level masks",
            "outlining the exact shape of each object, not just boxes",
            "pixel-level understanding of objects in an image",
            "segmenting individual products on a shelf with masks",
            "separating overlapping objects with per-instance masks",
        ],
    },
    "YOLO-Pose": {
        "description": "Human pose estimation. Detect and locate keypoints in real-time.",
        "variants": ["v8-pose", "v8-pose+"],
        "use_cases": [
            "human pose estimation with body keypoints in real time",
            "tracking joints and skeletons for a fitness application",
            "detecting human body keypoints for sports motion analysis",
            "estimating poses of people for a dance training app",
            "real-time skeleton tracking for gesture recognition",
        ],
    },
    "YOLO-Face": {
        "description": "Face detection and recognition. Optimized for face analysis tasks.",
        "variants": ["v8-face"],
        "use_cases": [
            "detecting faces in photos for a face analysis pipeline",
            "a face detection model for an attendance system",
            "finding and cropping faces before running face recognition",
            "counting faces in crowd images accurately",
            "a detector optimized specifically for facial analysis",
        ],
    },
    "YOLO-OBB": {
        "description": "Oriented bounding box detection. Ideal for aerial and remote sensing.",
        "variants": ["v8-obb"],
        "use_cases": [
            "detecting rotated objects with oriented bounding boxes",
            "detecting ships and planes in satellite imagery",
            "aerial drone imagery analysis with rotated boxes",
            "remote sensing detection where objects appear at any angle",
            "detecting angled text or containers from a top-down view",
        ],
    },
    "YOLOv8-Lite": {
        "description": "Ultra-lightweight models for edge devices and real-time inference.",
        "variants": ["nano", "small"],
        "use_cases": [
            "an ultra-lightweight detector for an edge device",
            "running real-time detection on a raspberry pi",
            "a tiny model that fits on a microcontroller class device",
            "detection on a low-power embedded camera",
            "the smallest fastest model for mobile phone inference",
        ],
    },
}

PREFIXES = [
    "I need", "I want", "Looking for", "Help me choose", "Recommend",
    "My project requires", "We are building", "I'm searching for",
    "Suggest", "What should I use for", "Our team needs", "Please pick",
]

SUFFIXES = [
    "", " for a startup product", " on a tight deadline", " for a research paper",
    " running in the cloud", " with limited compute", " for a mobile app",
    " for a client demo", " in production", " for a hobby project",
]


def generate(samples_per_family: int, seed: int = 42):
    rng = random.Random(seed)
    records = []
    for family, info in FAMILIES.items():
        for _ in range(samples_per_family):
            use_case = rng.choice(info["use_cases"])
            text = f"{rng.choice(PREFIXES)} {use_case}{rng.choice(SUFFIXES)}"
            records.append({
                "task_description": text,
                "label": family,
                "variant_hint": rng.choice(info["variants"]),
                "family_description": info["description"],
            })
    rng.shuffle(records)
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples-per-family", type=int, default=120)
    parser.add_argument("--out", default="dataset.json")
    args = parser.parse_args()

    records = generate(args.samples_per_family)
    with open(args.out, "w") as f:
        json.dump({
            "name": "yolo-family-recommender",
            "source": "synthetic, generated from the YOLO Model Families chart",
            "num_samples": len(records),
            "labels": sorted(FAMILIES.keys()),
            "data": records,
        }, f, indent=2)
    print(f"Wrote {len(records)} samples across {len(FAMILIES)} families to {args.out}")


if __name__ == "__main__":
    main()
