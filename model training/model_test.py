import os
import torch
import pandas as pd
from transformers import (
    DistilBertTokenizerFast,
    DistilBertForSequenceClassification,
    Trainer
)
from datasets import Dataset
from sklearn.metrics import accuracy_score, f1_score

# Paths
model_dir = r"D:\fyp-I\model training\models\combined_dataset"
csv_path = r"D:\fyp-I\model training\combined_dataset.csv"

# Load model and tokenizer
model = DistilBertForSequenceClassification.from_pretrained(model_dir, local_files_only=True)
tokenizer = DistilBertTokenizerFast.from_pretrained(model_dir, local_files_only=True)

df = pd.read_csv(csv_path)

if "text" not in df.columns:
    parts = []
    for col in ["sender", "subject", "body"]:
        if col in df.columns:
            parts.append(df[col].fillna(""))
    df["text"] = [" ".join(str(p) for p in row) for row in zip(*parts)]

df = df.dropna(subset=["text", "label"])
df["label"] = df["label"].astype(int)

dataset = Dataset.from_pandas(df)

dataset = dataset.train_test_split(test_size=0.2, seed=42)
test_dataset = dataset["test"]

def tokenize(example):
    return tokenizer(example["text"], padding="max_length", truncation=True, max_length=512)

test_dataset = test_dataset.map(tokenize, batched=True)
test_dataset = test_dataset.remove_columns(["text"]).rename_column("label", "labels")
test_dataset.set_format("torch")

def compute_metrics(pred):
    labels = pred.label_ids
    preds = pred.predictions.argmax(-1)
    return {
        "accuracy": accuracy_score(labels, preds),
        "f1": f1_score(labels, preds)
    }

trainer = Trainer(
    model=model,
    tokenizer=tokenizer,
    compute_metrics=compute_metrics
)

results = trainer.evaluate(eval_dataset=test_dataset)
print("📊 Evaluation Results:", results)
