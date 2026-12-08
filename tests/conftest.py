
"""Shared pytest fixtures for Enterprise AI Platform."""

import pytest


@pytest.fixture
def sample_customer():
    return {
        "customer_id": "CUST-1001",
        "name": "Test Customer",
        "department": "Electronics",
        "status": "Active",
    }


@pytest.fixture
def sample_messages():
    return [
        {
            "role": "system",
            "content": "You are a helpful assistant.",
        },
        {
            "role": "user",
            "content": "Explain enterprise AI.",
        },
    ]


@pytest.fixture
def sample_documents():
    return [
        {
            "document_id": "DOC-001",
            "content": "Customer delivery information.",
        },
        {
            "document_id": "DOC-002",
            "content": "Customer refund policy information.",
        },
    ]
