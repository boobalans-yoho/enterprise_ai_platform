import pandas as pd
import pytest

from docx import Document
from pypdf import PdfWriter

from app.analytics.aggregations import (
    aggregate_customer_data,
    summarize_numeric_columns,
)
from app.analytics.exploratory import generate_eda_report
from app.analytics.visualization import generate_charts
from app.nlp.sentiment import analyze_sentiment
from app.document_analyzer.parser import (
    parse_pdf,
    parse_text,
    parse_docx,
    parse_document,
)
from app.document_analyzer.analyzer import normalize_purchase_value


def test_aggregate_customer_data():
    df = pd.DataFrame({
        "customer_id": ["C1", "C1", "C2"],
        "revenue": [100, 200, 300],
    })
    result = aggregate_customer_data(df)
    assert len(result) == 2
    assert result.loc[result.customer_id == "C1", "total_revenue"].iloc[0] == 300


def test_aggregate_missing_customer_column():
    with pytest.raises(KeyError):
        aggregate_customer_data(pd.DataFrame({"revenue": [100]}))


def test_aggregate_missing_revenue_column():
    with pytest.raises(KeyError):
        aggregate_customer_data(pd.DataFrame({"customer_id": ["C1"]}))


def test_summarize_numeric_columns():
    result = summarize_numeric_columns(
        pd.DataFrame({"amount": [10, 20, 30], "name": ["A", "B", "C"]})
    )
    assert result["amount"]["sum"] == 60
    assert result["amount"]["mean"] == 20


def test_summarize_no_numeric_columns():
    assert summarize_numeric_columns(
        pd.DataFrame({"name": ["A", "B"]})
    ) == {}


def test_eda_empty_dataframe():
    result = generate_eda_report(pd.DataFrame())
    assert result["message"] == "Dataset is empty"


def test_eda_report():
    df = pd.DataFrame({
        "age": [20, 30, 30],
        "name": ["A", "B", "B"],
    })
    result = generate_eda_report(df)
    assert result["total_rows"] == 3
    assert result["total_columns"] == 2
    assert result["duplicate_rows"] == 1
    assert "age" in result["numeric_summary"]


def test_generate_charts_numeric_and_categorical(tmp_path):
    df = pd.DataFrame({
        "age": [20, 30, 40],
        "income": [1000, 2000, 3000],
        "category": ["A", "B", "A"],
    })
    files = generate_charts(df, str(tmp_path))
    assert len(files) == 5
    assert all(__import__("pathlib").Path(f).exists() for f in files)


def test_generate_charts_empty_dataframe(tmp_path):
    with pytest.raises(ValueError):
        generate_charts(pd.DataFrame(), str(tmp_path))


def test_sentiment_positive():
    result = analyze_sentiment("Great and excellent service")
    assert result["sentiment"] == "Positive"
    assert result["positive_words"] == 2
    assert result["confidence"] == 1.0


def test_sentiment_negative():
    result = analyze_sentiment("Bad and terrible service")
    assert result["sentiment"] == "Negative"


def test_sentiment_neutral():
    result = analyze_sentiment("The customer contacted support")
    assert result["sentiment"] == "Neutral"
    assert result["confidence"] == 0.0


@pytest.mark.parametrize("value", ["", "   ", None, 123])
def test_sentiment_invalid_input(value):
    with pytest.raises(ValueError):
        analyze_sentiment(value)


def test_parse_text(tmp_path):
    file = tmp_path / "sample.txt"
    file.write_text("Hello enterprise AI", encoding="utf-8")
    assert parse_text(str(file)) == "Hello enterprise AI"


def test_parse_pdf(tmp_path):
    file = tmp_path / "sample.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    with file.open("wb") as output:
        writer.write(output)
    assert "[Page 1]" in parse_pdf(str(file))


def test_parse_docx(tmp_path):
    file = tmp_path / "sample.docx"
    document = Document()
    document.add_paragraph("Enterprise AI document")
    document.add_paragraph("")
    document.add_paragraph("Second paragraph")
    document.save(file)
    result = parse_docx(str(file))
    assert "Enterprise AI document" in result
    assert "Second paragraph" in result


@pytest.mark.parametrize("suffix", [".txt", ".pdf", ".docx"])
def test_parse_document_supported_formats(tmp_path, suffix):
    file = tmp_path / f"sample{suffix}"

    if suffix == ".txt":
        file.write_text("Text document", encoding="utf-8")
    elif suffix == ".pdf":
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        with file.open("wb") as output:
            writer.write(output)
    else:
        document = Document()
        document.add_paragraph("Word document")
        document.save(file)

    assert isinstance(parse_document(str(file)), str)


def test_parse_document_unsupported_format(tmp_path):
    file = tmp_path / "sample.csv"
    file.write_text("a,b", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported"):
        parse_document(str(file))


def test_parser_missing_file(tmp_path):
    missing = str(tmp_path / "missing.txt")
    for parser in (parse_pdf, parse_text, parse_docx, parse_document):
        with pytest.raises(FileNotFoundError):
            parser(missing)


def test_normalize_purchase_value():
    result = normalize_purchase_value({
        "total_purchase_value": "INR 1,11,500"
    })
    assert result["total_purchase_value"] == 111500.0


def test_normalize_invalid_purchase_value():
    result = normalize_purchase_value({
        "total_purchase_value": "not available"
    })
    assert result["total_purchase_value"] is None


def test_normalize_numeric_purchase_value():
    data = {"total_purchase_value": 2500}
    assert normalize_purchase_value(data)["total_purchase_value"] == 2500
