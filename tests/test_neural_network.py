import torch
import pytest

from app.nlp.neural_network import (
    TicketDataset,
    TicketNeuralNetwork,
    train_neural_network,
)


@pytest.fixture
def sample_data():
    features = [
        [0.1, 0.2, 0.3],
        [0.2, 0.1, 0.4],
        [0.8, 0.7, 0.6],
        [0.9, 0.6, 0.7],
        [0.3, 0.4, 0.2],
        [0.7, 0.8, 0.9],
        [0.4, 0.2, 0.1],
        [0.6, 0.9, 0.8],
    ]
    labels = [0, 0, 1, 1, 0, 1, 0, 1]
    return features, labels


def test_ticket_dataset_initialization(sample_data):
    features, labels = sample_data
    dataset = TicketDataset(features, labels)

    assert dataset.features.dtype == torch.float32
    assert dataset.labels.dtype == torch.long
    assert dataset.features.shape == (8, 3)
    assert dataset.labels.shape == (8,)


def test_ticket_dataset_length(sample_data):
    features, labels = sample_data
    dataset = TicketDataset(features, labels)

    assert len(dataset) == 8


def test_ticket_dataset_getitem(sample_data):
    features, labels = sample_data
    dataset = TicketDataset(features, labels)

    feature, label = dataset[0]

    assert torch.equal(feature, torch.tensor(features[0], dtype=torch.float32))
    assert label.item() == labels[0]


def test_ticket_dataset_last_item(sample_data):
    features, labels = sample_data
    dataset = TicketDataset(features, labels)

    feature, label = dataset[len(dataset) - 1]

    assert feature.shape == (3,)
    assert label.item() == 1


def test_neural_network_initialization():
    model = TicketNeuralNetwork(input_size=3, num_classes=2)

    assert isinstance(model, torch.nn.Module)
    assert isinstance(model.network, torch.nn.Sequential)


def test_neural_network_forward_shape():
    model = TicketNeuralNetwork(input_size=3, num_classes=2)
    inputs = torch.randn(5, 3)

    outputs = model(inputs)

    assert outputs.shape == (5, 2)


def test_neural_network_forward_single_sample():
    model = TicketNeuralNetwork(input_size=3, num_classes=2)
    outputs = model(torch.randn(1, 3))

    assert outputs.shape == (1, 2)


def test_neural_network_forward_three_classes():
    model = TicketNeuralNetwork(input_size=4, num_classes=3)
    outputs = model(torch.randn(6, 4))

    assert outputs.shape == (6, 3)


def test_training_creates_checkpoint(tmp_path, sample_data):
    features, labels = sample_data
    checkpoint = tmp_path / "ticket_model.pth"

    result = train_neural_network(
        features,
        labels,
        epochs=2,
        batch_size=4,
        checkpoint_path=str(checkpoint),
    )

    assert checkpoint.exists()
    assert isinstance(result["model"], TicketNeuralNetwork)
    assert result["checkpoint"] == str(checkpoint)
    assert isinstance(result["final_loss"], float)
    assert result["final_loss"] >= 0


def test_training_checkpoint_contents(tmp_path, sample_data):
    features, labels = sample_data
    checkpoint = tmp_path / "model.pth"

    train_neural_network(
        features,
        labels,
        epochs=1,
        batch_size=4,
        checkpoint_path=str(checkpoint),
    )

    saved = torch.load(
        checkpoint,
        map_location="cpu",
        weights_only=True,
    )

    assert "model_state_dict" in saved
    assert saved["input_size"] == 3
    assert saved["num_classes"] == 2


def test_training_custom_batch_size(tmp_path, sample_data):
    features, labels = sample_data

    result = train_neural_network(
        features,
        labels,
        epochs=1,
        batch_size=2,
        learning_rate=0.01,
        checkpoint_path=str(tmp_path / "custom" / "model.pth"),
    )

    assert result["model"] is not None
    assert (tmp_path / "custom" / "model.pth").exists()


def test_training_single_epoch(tmp_path, sample_data):
    features, labels = sample_data

    result = train_neural_network(
        features,
        labels,
        epochs=1,
        checkpoint_path=str(tmp_path / "single.pth"),
    )

    assert result["final_loss"] > 0


def test_model_output_is_differentiable():
    model = TicketNeuralNetwork(input_size=3, num_classes=2)
    inputs = torch.randn(4, 3, requires_grad=True)

    outputs = model(inputs)
    loss = outputs.sum()
    loss.backward()

    assert inputs.grad is not None
    assert model.network[0].weight.grad is not None
