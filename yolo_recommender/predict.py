"""Recommend a YOLO model family for a task description.

Usage: python predict.py "detect faces for an attendance system"
"""

import sys

import joblib


def main():
    if len(sys.argv) < 2:
        print('Usage: python predict.py "describe your task here"')
        sys.exit(1)

    model = joblib.load("model.joblib")
    text = " ".join(sys.argv[1:])
    proba = model.predict_proba([text])[0]
    ranked = sorted(zip(model.classes_, proba), key=lambda p: p[1], reverse=True)

    print(f"Task: {text}\n")
    print("Recommended YOLO family (top 3):")
    for family, p in ranked[:3]:
        print(f"  {family:14s} {p * 100:5.1f}%")


if __name__ == "__main__":
    main()
