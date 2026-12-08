import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader


class TicketDataset(Dataset):
    def __init__(self, features, labels):
        self.features = torch.tensor(
            features, dtype=torch.float32
        )
        self.labels = torch.tensor(
            labels, dtype=torch.long
        )

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, index):
        return self.features[index], self.labels[index]


class TicketNeuralNetwork(nn.Module):
    def __init__(self, input_size, num_classes):
        super().__init__()

        self.network = nn.Sequential(
            nn.Linear(input_size, 64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, num_classes)
        )

    def forward(self, x):
        return self.network(x)


def train_neural_network(
    features,
    labels,
    epochs=20,
    batch_size=8,
    learning_rate=0.001,
    checkpoint_path="models/checkpoints/ticket_model.pth"
):
    import os

    dataset = TicketDataset(features, labels)

    loader = DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=True
    )

    model = TicketNeuralNetwork(
        input_size=dataset.features.shape[1],
        num_classes=len(set(labels))
    )

    criterion = nn.CrossEntropyLoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=learning_rate
    )

    for epoch in range(epochs):
        model.train()
        total_loss = 0.0

        for batch_features, batch_labels in loader:
            optimizer.zero_grad()

            outputs = model(batch_features)
            loss = criterion(outputs, batch_labels)

            loss.backward()
            optimizer.step()

            total_loss += loss.item()

    os.makedirs(os.path.dirname(checkpoint_path), exist_ok=True)

    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "input_size": dataset.features.shape[1],
            "num_classes": len(set(labels))
        },
        checkpoint_path
    )

    return {
        "model": model,
        "final_loss": total_loss / len(loader),
        "checkpoint": checkpoint_path
    }