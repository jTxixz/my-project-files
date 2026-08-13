"""Train a text classifier that recommends the best YOLO model family
for a given task description.

Usage: python train.py [--dataset dataset.json] [--model-out model.joblib]
"""

import argparse
import json

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="dataset.json")
    parser.add_argument("--model-out", default="model.joblib")
    parser.add_argument("--test-size", type=float, default=0.2)
    args = parser.parse_args()

    with open(args.dataset) as f:
        dataset = json.load(f)

    texts = [r["task_description"] for r in dataset["data"]]
    labels = [r["label"] for r in dataset["data"]]

    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=args.test_size, random_state=42, stratify=labels
    )

    model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=2000, C=5.0)),
    ])
    model.fit(x_train, y_train)

    preds = model.predict(x_test)
    accuracy = accuracy_score(y_test, preds)
    print(f"Test accuracy: {accuracy:.4f}\n")
    print(classification_report(y_test, preds))

    joblib.dump(model, args.model_out)
    print(f"Saved trained model to {args.model_out}")

    with open("metrics.json", "w") as f:
        json.dump({
            "test_accuracy": accuracy,
            "train_samples": len(x_train),
            "test_samples": len(x_test),
            "labels": sorted(set(labels)),
        }, f, indent=2)
    print("Saved metrics to metrics.json")


if __name__ == "__main__":
    main()
