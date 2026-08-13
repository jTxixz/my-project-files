# YOLO Family Recommender

A small ML model that recommends the best YOLO model family (YOLOv5 … YOLO26,
YOLO-NAS, YOLOX, YOLO-World, YOLO-SEG, YOLO-Pose, YOLO-Face, YOLO-OBB,
YOLOv8-Lite) for a plain-English task description. Trained on a synthetic
JSON dataset generated from the "YOLO Model Families" chart.

## Quick start

```bash
pip install scikit-learn joblib

python generate_dataset.py          # writes dataset.json
python train.py                     # trains and saves model.joblib + metrics.json
python predict.py "track human body keypoints for a fitness app"
```

## Files

- `generate_dataset.py` — builds the synthetic labeled dataset (`dataset.json`)
- `train.py` — TF-IDF + logistic regression training, prints accuracy report
- `predict.py` — CLI to get top-3 family recommendations for any task
