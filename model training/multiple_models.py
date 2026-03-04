import os
import pandas as pd
from datasets import load_dataset
import torch

print("CUDA Available:", torch.cuda.is_available())
if torch.cuda.is_available():
    print("Using GPU:", torch.cuda.get_device_name(0))

from transformers import (
    DistilBertTokenizerFast,
    DistilBertForSequenceClassification,
    Trainer,
    TrainingArguments,
    logging as hf_logging
)

hf_logging.set_verbosity_error()

dataset_folder = "dataset"
csv_files = [f for f in os.listdir(dataset_folder) if f.endswith(".csv") and not f.startswith("_temp_")]

tokenizer = DistilBertTokenizerFast.from_pretrained("distilbert-base-uncased")

def tokenize(example):
    return tokenizer(example["text"], padding="max_length", truncation=True, max_length=512)

for file in csv_files:
    dataset_path = os.path.join(dataset_folder, file)
    dataset_name = os.path.splitext(file)[0]

    print(f"\n📥 Training on: {dataset_name}")

    try:
        df = pd.read_csv(dataset_path)

        if 'Label' in df.columns:
            df.rename(columns={"Label": "label"}, inplace=True)

        if "text" not in df.columns:
            parts = []
            for col in ["sender", "subject", "body"]:
                if col in df.columns:
                    parts.append(df[col].fillna(""))

            if not parts:
                raise ValueError("No columns available to build 'text' from.")

            df["text"] = [" ".join(str(p) for p in row) for row in zip(*parts)]

        df = df.dropna(subset=["text", "label"])
        df["label"] = df["label"].astype(int)

        temp_path = f"{dataset_folder}/_temp_{dataset_name}.csv"
        df[["text", "label"]].to_csv(temp_path, index=False)

        dataset = load_dataset("csv", data_files=temp_path)["train"]
        dataset = dataset.train_test_split(test_size=0.2, seed=42)
        tokenized = dataset.map(tokenize, batched=True)
        tokenized = tokenized.remove_columns(["text"]).rename_column("label", "labels")
        tokenized.set_format("torch")

        model = DistilBertForSequenceClassification.from_pretrained("distilbert-base-uncased", num_labels=2)

        training_args = TrainingArguments(
            output_dir=f"./models/{dataset_name}",
            save_strategy="epoch",
            num_train_epochs=3,
            per_device_train_batch_size=16,
            per_device_eval_batch_size=16,
            logging_dir=f"./logs/{dataset_name}",
            logging_steps=10,
            fp16=torch.cuda.is_available()
        )

        trainer = Trainer(
            model=model,
            args=training_args,
            train_dataset=tokenized["train"],
            eval_dataset=tokenized["test"],
            tokenizer=tokenizer
        )

        trainer.train()
        print(f"✅ Finished training on: {dataset_name}")

        model.save_pretrained(f"./models/{dataset_name}")
        tokenizer.save_pretrained(f"./models/{dataset_name}")

        os.remove(temp_path)

    except Exception as e:
        print(f"❌ Error training on {dataset_name}: {e}")
