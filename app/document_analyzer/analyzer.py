
import json
import re
import requests

from app.config import settings
from app.document_analyzer.prompts import DOCUMENT_ANALYSIS_PROMPT
from app.document_analyzer.schemas import DocumentAnalysis


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


def normalize_purchase_value(data: dict) -> dict:
    """
    Convert currency strings such as 'INR 1,11,500'
    into numeric values such as 111500.0.
    """

    value = data.get("total_purchase_value")

    if isinstance(value, str):
        cleaned_value = re.sub(r"[^\d.\-]", "", value)

        if cleaned_value:
            data["total_purchase_value"] = float(cleaned_value)
        else:
            data["total_purchase_value"] = None

    return data


def analyze_document(document_text: str) -> DocumentAnalysis:
    """
    Analyze customer documents using OpenRouter
    and validate the structured AI response.
    """

    if not document_text or not document_text.strip():
        raise ValueError("Document text cannot be empty.")

    if not settings.OPENROUTER_API_KEY:
        raise RuntimeError(
            "OPENROUTER_API_KEY is missing. Check your .env file."
        )

    prompt = DOCUMENT_ANALYSIS_PROMPT.replace(
        "{document_text}",
        document_text[:20000]
    )

    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": settings.OPENROUTER_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an accurate enterprise document analyzer. "
                    "Return valid JSON only. Never invent missing details."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        "temperature": 0.1,
    }

    try:
        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=90,
        )

        response.raise_for_status()

        result = response.json()
        content = result["choices"][0]["message"]["content"]

        if not content:
            raise RuntimeError("The AI returned an empty response.")

        content = content.strip()

        # Remove Markdown JSON code fences.
        content = re.sub(r"^```(?:json)?\s*", "", content)
        content = re.sub(r"\s*```$", "", content)

        parsed_data = json.loads(content)

        # Normalize currency before Pydantic validation.
        parsed_data = normalize_purchase_value(parsed_data)

        # Validate the AI-generated structured response.
        validated_result = DocumentAnalysis.model_validate(parsed_data)

        return validated_result

    except requests.exceptions.Timeout as exc:
        raise RuntimeError(
            "OpenRouter request timed out. Try again."
        ) from exc

    except requests.exceptions.HTTPError as exc:
        status_code = (
            exc.response.status_code
            if exc.response is not None
            else "Unknown"
        )
        raise RuntimeError(
            f"OpenRouter API returned HTTP {status_code}."
        ) from exc

    except (KeyError, IndexError, json.JSONDecodeError) as exc:
        raise RuntimeError(
            "The AI returned an invalid response or JSON."
        ) from exc

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            "Unable to connect to OpenRouter."
        ) from exc
