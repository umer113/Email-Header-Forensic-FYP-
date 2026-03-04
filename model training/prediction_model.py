import torch
from transformers import DistilBertTokenizerFast, DistilBertForSequenceClassification
import os
import email
from email import policy

MODEL_PATH = r"D:\fyp-I\model training\models\combined_dataset" 
LABELS = {0: "✅ Legit", 1: "🚫 Spam"}      
# ------------------

model = DistilBertForSequenceClassification.from_pretrained(MODEL_PATH)
tokenizer = DistilBertTokenizerFast.from_pretrained(MODEL_PATH)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)
model.eval()

def read_file(file_path):
    try:
        with open(file_path, "rb") as f:
            raw = f.read()
            try:
                msg = email.message_from_bytes(raw, policy=policy.default)
                subject = msg["subject"] or ""
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            body += part.get_content()
                else:
                    body = msg.get_content()
                return f"{subject} {body}"
            except Exception:
                return raw.decode("utf-8", errors="ignore")
    except Exception as e:
        raise ValueError(f"Could not read file: {e}")

def predict(text):
    tokens = tokenizer(text, return_tensors="pt", padding=True, truncation=True, max_length=512)
    tokens = {k: v.to(device) for k, v in tokens.items()}
    with torch.no_grad():
        outputs = model(**tokens)
        pred = torch.argmax(outputs.logits, dim=1).item()
    return pred

if __name__ == "__main__":
    file_path = r"C:\Users\umer\Downloads\Sign up for our 2 newest webinars.eml"

    if not os.path.exists(file_path):
        print("❌ File does not exist.")
    else:
        try:
            text = read_file(file_path)
            prediction = predict(text)
            print(f"\n🧠 Prediction: {LABELS[prediction]}")
        except Exception as e:
            print(f"❌ Error: {e}")
