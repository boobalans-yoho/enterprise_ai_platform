import torch
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification
)


class TicketTransformer:

    def __init__(
        self,
        model_name="distilbert-base-uncased",
        num_labels=4
    ):
        self.model_name = model_name
        self.num_labels = num_labels
        self.tokenizer = None
        self.model = None

    def load_model(self):
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name
        )

        self.model = AutoModelForSequenceClassification.from_pretrained(
            self.model_name,
            num_labels=self.num_labels
        )

        return self.model

    def predict(self, text: str) -> dict:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Input text cannot be empty")

        if self.model is None or self.tokenizer is None:
            raise RuntimeError("Load the transformer model first")

        self.model.eval()

        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            padding=True,
            max_length=256
        )

        with torch.no_grad():
            outputs = self.model(**inputs)
            probabilities = torch.softmax(
                outputs.logits,
                dim=1
            )

        predicted_class = int(
            torch.argmax(probabilities, dim=1).item()
        )

        confidence = float(
            probabilities[0, predicted_class].item()
        )

        return {
            "predicted_class": predicted_class,
            "confidence": round(confidence, 4)
        }

    def save_model(self, output_dir="models/ticket_transformer"):
        if self.model is None or self.tokenizer is None:
            raise RuntimeError("No model available to save")

        self.model.save_pretrained(output_dir)
        self.tokenizer.save_pretrained(output_dir)

        return output_dir