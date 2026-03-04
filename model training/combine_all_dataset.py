import pandas as pd
import os

dataset_folder = "dataset"
csv_files = [f for f in os.listdir(dataset_folder) if f.endswith(".csv") and not f.startswith("_temp_")]

all_data = []

for file in csv_files:
    df = pd.read_csv(os.path.join(dataset_folder, file))
    if 'Label' in df.columns:
        df.rename(columns={'Label': 'label'}, inplace=True)

    if 'text' not in df.columns:
        parts = []
        for col in ['sender', 'subject', 'body']:
            if col in df.columns:
                parts.append(df[col].fillna(''))
        df["text"] = [" ".join(str(p) for p in row) for row in zip(*parts)]

    df = df.dropna(subset=["text", "label"])
    df["label"] = df["label"].astype(int)
    all_data.append(df[["text", "label"]])

combined_df = pd.concat(all_data, ignore_index=True)
combined_df.to_csv("combined_dataset.csv", index=False)
