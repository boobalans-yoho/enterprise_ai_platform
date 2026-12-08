import importlib
from unittest.mock import MagicMock

import pytest

embeddings = importlib.import_module("app.rag.embeddings")


@pytest.fixture(autouse=True)
def reset_embedding_singleton(monkeypatch):
    monkeypatch.setattr(embeddings, "_embedding_instance", None)


def test_initialization_uses_custom_model(monkeypatch):
    mock_model = MagicMock()
    constructor = MagicMock(return_value=mock_model)
    monkeypatch.setattr(embeddings, "SentenceTransformer", constructor)

    instance = embeddings.EmbeddingModel("custom-model")

    assert instance.model_name == "custom-model"
    assert instance.model is mock_model
    constructor.assert_called_once_with("custom-model")


def test_initialization_uses_default_model(monkeypatch):
    monkeypatch.setattr(
        embeddings.settings, "EMBEDDING_MODEL", "default-model"
    )
    constructor = MagicMock()
    monkeypatch.setattr(embeddings, "SentenceTransformer", constructor)

    instance = embeddings.EmbeddingModel()

    assert instance.model_name == "default-model"
    constructor.assert_called_once_with("default-model")


def test_initialization_with_empty_model_name_uses_default(monkeypatch):
    monkeypatch.setattr(
        embeddings.settings, "EMBEDDING_MODEL", "default-model"
    )
    monkeypatch.setattr(
        embeddings, "SentenceTransformer", MagicMock()
    )

    instance = embeddings.EmbeddingModel("")

    assert instance.model_name == "default-model"


def test_encode_texts_success(monkeypatch):
    expected = ["vector1", "vector2"]
    mock_model = MagicMock()
    mock_model.encode.return_value = expected
    monkeypatch.setattr(embeddings, "SentenceTransformer", MagicMock(
        return_value=mock_model
    ))

    instance = embeddings.EmbeddingModel("test-model")
    result = instance.encode_texts(["hello", "world"])

    assert result == expected
    mock_model.encode.assert_called_once_with(
        ["hello", "world"],
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )


@pytest.mark.parametrize("texts", [[], None])
def test_encode_texts_rejects_empty_input(texts, monkeypatch):
    monkeypatch.setattr(
        embeddings, "SentenceTransformer", MagicMock()
    )
    instance = embeddings.EmbeddingModel("test-model")

    with pytest.raises(ValueError, match="Text list cannot be empty"):
        instance.encode_texts(texts)


def test_encode_query_success(monkeypatch):
    expected = ["query-vector"]
    mock_model = MagicMock()
    mock_model.encode.return_value = expected
    monkeypatch.setattr(
        embeddings, "SentenceTransformer", MagicMock(
            return_value=mock_model
        )
    )

    instance = embeddings.EmbeddingModel("test-model")
    result = instance.encode_query("hello world")

    assert result == expected
    mock_model.encode.assert_called_once_with(
        "hello world",
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )


@pytest.mark.parametrize("query", ["", "   ", None])
def test_encode_query_rejects_empty_query(query, monkeypatch):
    monkeypatch.setattr(
        embeddings, "SentenceTransformer", MagicMock()
    )
    instance = embeddings.EmbeddingModel("test-model")

    with pytest.raises(ValueError, match="Query cannot be empty"):
        instance.encode_query(query)


def test_get_embedding_model_creates_instance_once(monkeypatch):
    mock_instance = MagicMock()
    constructor = MagicMock(return_value=mock_instance)
    monkeypatch.setattr(embeddings, "EmbeddingModel", constructor)

    first = embeddings.get_embedding_model()
    second = embeddings.get_embedding_model()

    assert first is mock_instance
    assert second is mock_instance
    constructor.assert_called_once_with()


def test_get_embedding_model_recreates_after_reset(monkeypatch):
    first_instance = MagicMock()
    second_instance = MagicMock()
    constructor = MagicMock(
        side_effect=[first_instance, second_instance]
    )
    monkeypatch.setattr(embeddings, "EmbeddingModel", constructor)

    first = embeddings.get_embedding_model()
    monkeypatch.setattr(embeddings, "_embedding_instance", None)
    second = embeddings.get_embedding_model()

    assert first is first_instance
    assert second is second_instance
    assert constructor.call_count == 2


def test_generate_embeddings(monkeypatch):
    expected = ["vector1", "vector2"]
    mock_instance = MagicMock()
    mock_instance.encode_texts.return_value = expected
    monkeypatch.setattr(
        embeddings, "get_embedding_model",
        lambda: mock_instance
    )

    result = embeddings.generate_embeddings(["hello", "world"])

    assert result == expected
    mock_instance.encode_texts.assert_called_once_with(
        ["hello", "world"]
    )
