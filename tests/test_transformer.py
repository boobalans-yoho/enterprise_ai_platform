from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
import torch

from app.nlp.transformer import TicketTransformer


def make_fake_model():
    model = Mock()
    model.eval = Mock()
    model.return_value = SimpleNamespace(
        logits=torch.tensor([[1.0, 3.0, 0.5, -1.0]])
    )
    return model


def make_fake_tokenizer():
    tokenizer = Mock(return_value={
        "input_ids": torch.tensor([[101, 200, 102]]),
        "attention_mask": torch.tensor([[1, 1, 1]]),
    })
    tokenizer.save_pretrained = Mock()
    return tokenizer


def test_initialization_defaults():
    transformer = TicketTransformer()

    assert transformer.model_name == "distilbert-base-uncased"
    assert transformer.num_labels == 4
    assert transformer.tokenizer is None
    assert transformer.model is None


def test_initialization_custom_values():
    transformer = TicketTransformer(
        model_name="custom-model",
        num_labels=3,
    )

    assert transformer.model_name == "custom-model"
    assert transformer.num_labels == 3


def test_load_model():
    transformer = TicketTransformer("test-model", 2)
    fake_tokenizer = make_fake_tokenizer()
    fake_model = make_fake_model()

    with patch(
        "app.nlp.transformer.AutoTokenizer.from_pretrained",
        return_value=fake_tokenizer,
    ) as tokenizer_loader:
        with patch(
            "app.nlp.transformer.AutoModelForSequenceClassification.from_pretrained",
            return_value=fake_model,
        ) as model_loader:
            result = transformer.load_model()

    assert result is fake_model
    assert transformer.tokenizer is fake_tokenizer
    assert transformer.model is fake_model
    tokenizer_loader.assert_called_once_with("test-model")
    model_loader.assert_called_once_with("test-model", num_labels=2)


@pytest.mark.parametrize("text", ["", " ", "\n\t", None, 123])
def test_predict_invalid_text(text):
    transformer = TicketTransformer()

    with pytest.raises(ValueError, match="Input text cannot be empty"):
        transformer.predict(text)


def test_predict_without_loaded_model():
    transformer = TicketTransformer()

    with pytest.raises(RuntimeError, match="Load the transformer model first"):
        transformer.predict("payment failed")


def test_predict_without_tokenizer():
    transformer = TicketTransformer()
    transformer.model = make_fake_model()

    with pytest.raises(RuntimeError, match="Load the transformer model first"):
        transformer.predict("payment failed")


def test_predict_without_model():
    transformer = TicketTransformer()
    transformer.tokenizer = make_fake_tokenizer()

    with pytest.raises(RuntimeError, match="Load the transformer model first"):
        transformer.predict("payment failed")


def test_predict_success():
    transformer = TicketTransformer()
    transformer.model = make_fake_model()
    transformer.tokenizer = make_fake_tokenizer()

    result = transformer.predict("payment failed")

    assert result["predicted_class"] == 1
    assert 0 <= result["confidence"] <= 1
    assert len(str(result["confidence"]).split(".")[-1]) <= 4
    transformer.model.eval.assert_called_once()
    transformer.tokenizer.assert_called_once_with(
        "payment failed",
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=256,
    )


def test_predict_returns_expected_class_and_confidence():
    transformer = TicketTransformer()
    transformer.model = make_fake_model()
    transformer.tokenizer = make_fake_tokenizer()

    result = transformer.predict("cannot login")

    expected = torch.softmax(torch.tensor([[1.0, 3.0, 0.5, -1.0]]), dim=1)
    assert result["predicted_class"] == int(expected.argmax(dim=1).item())
    assert result["confidence"] == round(
        float(expected[0, 1].item()), 4
    )


def test_predict_uses_no_grad():
    transformer = TicketTransformer()
    transformer.model = make_fake_model()
    transformer.tokenizer = make_fake_tokenizer()

    with patch("app.nlp.transformer.torch.no_grad") as no_grad:
        no_grad.return_value.__enter__ = Mock()
        no_grad.return_value.__exit__ = Mock(return_value=False)
        transformer.predict("test ticket")

    no_grad.assert_called_once()


def test_save_model_without_loaded_model():
    transformer = TicketTransformer()

    with pytest.raises(RuntimeError, match="No model available to save"):
        transformer.save_model()


def test_save_model_without_tokenizer():
    transformer = TicketTransformer()
    transformer.model = make_fake_model()

    with pytest.raises(RuntimeError, match="No model available to save"):
        transformer.save_model()


def test_save_model_success(tmp_path):
    transformer = TicketTransformer()
    transformer.model = make_fake_model()
    transformer.tokenizer = make_fake_tokenizer()

    output_dir = str(tmp_path / "saved_model")

    with patch.object(transformer.model, "save_pretrained") as save_model:
        result = transformer.save_model(output_dir)

    assert result == output_dir
    save_model.assert_called_once_with(output_dir)
    transformer.tokenizer.save_pretrained.assert_called_once_with(output_dir)


def test_save_model_default_directory():
    transformer = TicketTransformer()
    transformer.model = make_fake_model()
    transformer.tokenizer = make_fake_tokenizer()

    with patch.object(transformer.model, "save_pretrained"):
        result = transformer.save_model()

    assert result == "models/ticket_transformer"
    transformer.tokenizer.save_pretrained.assert_called_once_with(
        "models/ticket_transformer"
    )
