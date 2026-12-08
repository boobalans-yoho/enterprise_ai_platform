# Transformer Architecture – DistilBERT

## 1. Introduction

DistilBERT is a lightweight transformer-based language model
designed for natural language understanding tasks.

In this project, DistilBERT is used for customer support
ticket classification.

## 2. Model Architecture

DistilBERT uses a Transformer Encoder architecture.

Main components:

- Tokenizer
- Token Embeddings
- Positional Embeddings
- Multi-Head Self-Attention
- Feed Forward Neural Network
- Classification Layer

## 3. Attention Mechanism

Self-attention helps the model understand relationships
between words in a sentence.

For example:

"The customer received a damaged product."

The model uses contextual relationships between words
to understand the complaint.

Scaled Dot-Product Attention:

Attention(Q, K, V) = softmax(QK^T / sqrt(d_k))V

Where:

- Q = Query
- K = Key
- V = Value
- d_k = Key dimension

## 4. Tokenization

DistilBERT uses WordPiece tokenization.

The input text is converted into tokens and numerical
token IDs before being passed to the model.

Maximum sequence length configured in this project: 256 tokens.

Longer inputs are truncated.

## 5. Fine-Tuning

The pretrained DistilBERT model can be fine-tuned
using labeled customer support tickets.

Classification categories:

- Shipping
- Billing
- Product
- Refund

The classification layer is configured for four labels.

## 6. Advantages

- Smaller than the original BERT model.
- Faster inference.
- Lower computational requirements.
- Understands contextual meaning better than simple
  keyword-based approaches.

## 7. Limitations

- Requires sufficient labeled training data.
- May misclassify ambiguous customer complaints.
- Model downloads require internet access.
- Longer input text may lose information due to truncation.
- Predictions require evaluation on real customer data.

## 8. Hallucination and Reliability

DistilBERT is a classification model, not a generative
language model.

It does not generate free-form answers like an LLM.
However, it can still produce incorrect classifications.

Confidence scores should not be treated as guaranteed
probabilities of correctness.

## 9. Conclusion

DistilBERT provides a contextual NLP approach for
customer support ticket classification.

It complements the TF-IDF and Logistic Regression
baseline and the PyTorch neural network implemented
in this project.