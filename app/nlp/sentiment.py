import re


POSITIVE_WORDS = {
    "good", "great", "excellent", "happy", "love",
    "amazing", "helpful", "satisfied", "fast",
    "perfect", "wonderful", "awesome", "polite"
}

NEGATIVE_WORDS = {
    "bad", "poor", "terrible", "angry", "hate",
    "broken", "late", "delay", "delayed", "worst",
    "damaged", "failed", "problem", "issue",
    "disappointed", "unhappy"
}


def analyze_sentiment(text: str) -> dict:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text cannot be empty")

    words = re.findall(r"\b[\w']+\b", text.lower())

    positive_count = sum(word in POSITIVE_WORDS for word in words)
    negative_count = sum(word in NEGATIVE_WORDS for word in words)

    if positive_count > negative_count:
        sentiment = "Positive"
    elif negative_count > positive_count:
        sentiment = "Negative"
    else:
        sentiment = "Neutral"

    total = positive_count + negative_count

    confidence = (
        max(positive_count, negative_count) / total
        if total else 0.0
    )

    return {
        "text": text,
        "sentiment": sentiment,
        "positive_words": positive_count,
        "negative_words": negative_count,
        "confidence": round(confidence, 4)
    }