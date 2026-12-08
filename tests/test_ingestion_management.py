import json

import pandas as pd
import pytest
import requests

from app.ingestion import cleaner, enrichment, loaders, merger


# ============================================================
# CLEANER TESTS
# ============================================================

def test_clean_dataframe_empty():
    df = pd.DataFrame()
    result = cleaner.clean_dataframe(df)

    assert result.empty


def test_clean_dataframe_standardizes_column_names():
    df = pd.DataFrame({
        " Customer Name ": ["John"],
        "Total Sales": [100]
    })

    result = cleaner.clean_dataframe(df)

    assert list(result.columns) == [
        "customer_name",
        "total_sales"
    ]


def test_clean_dataframe_removes_extra_spaces():
    df = pd.DataFrame({
        "name": ["  John  ", " Alice "]
    })

    result = cleaner.clean_dataframe(df)

    assert result["name"].tolist() == ["John", "Alice"]


def test_clean_dataframe_preserves_non_string_values():
    df = pd.DataFrame({
        "value": ["  text  ", 100, None]
    })

    result = cleaner.clean_dataframe(df)

    assert result.loc[0, "value"] == "text"
    assert result.loc[1, "value"] == 100


def test_clean_dataframe_replaces_empty_strings():
    df = pd.DataFrame({
        "name": ["John", "   ", "Alice"]
    })

    result = cleaner.clean_dataframe(df)

    assert pd.isna(result.loc[1, "name"])


def test_clean_dataframe_removes_duplicates():
    df = pd.DataFrame({
        "id": [1, 1, 2],
        "name": ["John", "John", "Alice"]
    })

    result = cleaner.clean_dataframe(df)

    assert len(result) == 2


def test_clean_dataframe_resets_index():
    df = pd.DataFrame({
        "name": ["John", "John", "Alice"]
    })

    result = cleaner.clean_dataframe(df)

    assert result.index.tolist() == [0, 1]


def test_clean_missing_values_preserve():
    df = pd.DataFrame({
        "name": ["John", None]
    })

    result = cleaner.clean_missing_values(df, "preserve")

    assert pd.isna(result.loc[1, "name"])


def test_clean_missing_values_drop():
    df = pd.DataFrame({
        "name": ["John", None, "Alice"]
    })

    result = cleaner.clean_missing_values(df, "drop")

    assert len(result) == 2
    assert result.isna().sum().sum() == 0


def test_clean_missing_values_fill_numeric_and_text():
    df = pd.DataFrame({
        "age": [20, None, 40],
        "name": ["John", None, "Alice"]
    })

    result = cleaner.clean_missing_values(df, "fill")

    assert result.loc[1, "age"] == 30
    assert result.loc[1, "name"] == "Unknown"


def test_clean_missing_values_fill_all_missing_numeric():
    df = pd.DataFrame({
        "age": [None, None],
    })

    result = cleaner.clean_missing_values(df, "fill")

    assert result["age"].isna().all()


def test_clean_missing_values_invalid_strategy():
    df = pd.DataFrame({"name": ["John"]})

    with pytest.raises(ValueError):
        cleaner.clean_missing_values(df, "invalid")


# ============================================================
# ENRICHMENT / EXTERNAL API TESTS
# ============================================================

class FakeResponse:
    def __init__(self, data=None, status_code=200, json_error=None):
        self.data = data or {}
        self.status_code = status_code
        self.json_error = json_error

    def raise_for_status(self):
        return None

    def json(self):
        if self.json_error:
            raise self.json_error
        return self.data


def test_fetch_external_data_success(monkeypatch):
    monkeypatch.setattr(
        enrichment.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(
            {"message": "success"}
        )
    )

    result = enrichment.fetch_external_data(
        "https://example.com",
        params={"page": 1}
    )

    assert result["success"] is True
    assert result["status_code"] == 200
    assert result["data"]["message"] == "success"


def test_fetch_external_data_timeout(monkeypatch):
    def raise_timeout(*args, **kwargs):
        raise requests.Timeout("Request timed out")

    monkeypatch.setattr(
        enrichment.requests,
        "get",
        raise_timeout
    )

    result = enrichment.fetch_external_data("https://example.com")

    assert result["success"] is False
    assert result["error"] == "External API request timed out"


def test_fetch_external_data_http_error(monkeypatch):
    response = FakeResponse(status_code=404)
    error = requests.HTTPError("404 Not Found", response=response)

    def raise_http_error(*args, **kwargs):
        raise error

    monkeypatch.setattr(
        enrichment.requests,
        "get",
        raise_http_error
    )

    result = enrichment.fetch_external_data("https://example.com")

    assert result["success"] is False
    assert result["status_code"] == 404


def test_fetch_external_data_http_error_without_response(monkeypatch):
    def raise_http_error(*args, **kwargs):
        raise requests.HTTPError("Server error")

    monkeypatch.setattr(
        enrichment.requests,
        "get",
        raise_http_error
    )

    result = enrichment.fetch_external_data("https://example.com")

    assert result["success"] is False
    assert result["status_code"] is None


def test_fetch_external_data_connection_error(monkeypatch):
    def raise_connection_error(*args, **kwargs):
        raise requests.ConnectionError("Connection failed")

    monkeypatch.setattr(
        enrichment.requests,
        "get",
        raise_connection_error
    )

    result = enrichment.fetch_external_data("https://example.com")

    assert result["success"] is False
    assert "Connection failed" in result["error"]


def test_fetch_external_data_invalid_json(monkeypatch):
    monkeypatch.setattr(
        enrichment.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(
            json_error=ValueError("Invalid JSON")
        )
    )

    result = enrichment.fetch_external_data("https://example.com")

    assert result["success"] is False
    assert result["error"] == "External API returned invalid JSON"


# ============================================================
# LOADER TESTS
# ============================================================

def test_load_csv(tmp_path):
    file_path = tmp_path / "data.csv"
    file_path.write_text("name,age\nJohn,25\n", encoding="utf-8")

    result = loaders.load_csv(str(file_path))

    assert result.loc[0, "name"] == "John"
    assert result.loc[0, "age"] == 25


def test_load_excel(monkeypatch):
    expected = pd.DataFrame({"name": ["John"]})

    monkeypatch.setattr(
        loaders.pd,
        "read_excel",
        lambda path: expected
    )

    result = loaders.load_excel("sample.xlsx")

    assert result.equals(expected)


def test_load_json(tmp_path):
    file_path = tmp_path / "data.json"
    file_path.write_text(
        json.dumps([{"name": "John", "age": 25}]),
        encoding="utf-8"
    )

    result = loaders.load_json(str(file_path))

    assert result.loc[0, "name"] == "John"


def test_load_pdf(monkeypatch):
    class FakePage:
        def extract_text(self):
            return "PDF page content"

    class FakeReader:
        def __init__(self, path):
            self.pages = [FakePage(), FakePage()]

    monkeypatch.setattr(loaders, "PdfReader", FakeReader)

    result = loaders.load_pdf("sample.pdf")

    assert "[Page 1]" in result
    assert "[Page 2]" in result
    assert result.count("PDF page content") == 2


def test_load_pdf_empty_page(monkeypatch):
    class FakePage:
        def extract_text(self):
            return None

    class FakeReader:
        def __init__(self, path):
            self.pages = [FakePage()]

    monkeypatch.setattr(loaders, "PdfReader", FakeReader)

    result = loaders.load_pdf("sample.pdf")

    assert result == "[Page 1]\n"


def test_load_text(tmp_path):
    file_path = tmp_path / "sample.txt"
    file_path.write_text("Hello world", encoding="utf-8")

    result = loaders.load_text(str(file_path))

    assert result == "Hello world"


def test_load_file_csv(tmp_path):
    file_path = tmp_path / "data.csv"
    file_path.write_text("name\nJohn\n", encoding="utf-8")

    result = loaders.load_file(str(file_path))

    assert result.loc[0, "name"] == "John"


def test_load_file_excel_dispatch(monkeypatch, tmp_path):
    file_path = tmp_path / "data.xlsx"
    file_path.touch()

    expected = pd.DataFrame({"name": ["John"]})

    monkeypatch.setattr(
        loaders,
        "load_excel",
        lambda path: expected
    )

    result = loaders.load_file(str(file_path))

    assert result.equals(expected)


def test_load_file_xls_dispatch(monkeypatch, tmp_path):
    file_path = tmp_path / "data.xls"
    file_path.touch()

    expected = pd.DataFrame({"name": ["John"]})

    monkeypatch.setattr(
        loaders,
        "load_excel",
        lambda path: expected
    )

    result = loaders.load_file(str(file_path))

    assert result.equals(expected)


def test_load_file_json(tmp_path):
    file_path = tmp_path / "data.json"
    file_path.write_text('[{"name": "John"}]', encoding="utf-8")

    result = loaders.load_file(str(file_path))

    assert result.loc[0, "name"] == "John"


def test_load_file_pdf_dispatch(monkeypatch, tmp_path):
    file_path = tmp_path / "data.pdf"
    file_path.touch()

    monkeypatch.setattr(
        loaders,
        "load_pdf",
        lambda path: "PDF content"
    )

    assert loaders.load_file(str(file_path)) == "PDF content"


def test_load_file_text(tmp_path):
    file_path = tmp_path / "data.txt"
    file_path.write_text("Text content", encoding="utf-8")

    assert loaders.load_file(str(file_path)) == "Text content"


def test_load_file_missing(tmp_path):
    file_path = tmp_path / "missing.txt"

    with pytest.raises(FileNotFoundError):
        loaders.load_file(str(file_path))


def test_load_file_unsupported_extension(tmp_path):
    file_path = tmp_path / "data.docx"
    file_path.touch()

    with pytest.raises(ValueError, match="Unsupported file format"):
        loaders.load_file(str(file_path))


# ============================================================
# MERGER TESTS
# ============================================================

@pytest.fixture
def customer_data():
    return pd.DataFrame({
        "customer_id": [1, 2, 3],
        "name": ["John", "Alice", "Bob"]
    })


@pytest.fixture
def sales_data():
    return pd.DataFrame({
        "customer_id": [1, 2, 4],
        "sales": [100, 200, 300]
    })


def test_merge_inner(customer_data, sales_data):
    result = merger.merge_dataframes(
        customer_data,
        sales_data,
        join_type="inner"
    )

    assert len(result) == 2
    assert set(result["_merge"]) == {"both"}


def test_merge_left(customer_data, sales_data):
    result = merger.merge_dataframes(
        customer_data,
        sales_data,
        join_type="left"
    )

    assert len(result) == 3
    assert "left_only" in result["_merge"].values


def test_merge_outer(customer_data, sales_data):
    result = merger.merge_dataframes(
        customer_data,
        sales_data,
        join_type="outer"
    )

    assert len(result) == 4
    assert "left_only" in result["_merge"].values
    assert "right_only" in result["_merge"].values


def test_merge_invalid_join_type(customer_data, sales_data):
    with pytest.raises(ValueError, match="join_type must be"):
        merger.merge_dataframes(
            customer_data,
            sales_data,
            join_type="right"
        )


def test_merge_missing_customer_key(sales_data):
    customers = pd.DataFrame({"id": [1, 2]})

    with pytest.raises(KeyError, match="customer_id missing"):
        merger.merge_dataframes(customers, sales_data)


def test_merge_missing_sales_key(customer_data):
    sales = pd.DataFrame({"id": [1, 2]})

    with pytest.raises(KeyError, match="customer_id missing"):
        merger.merge_dataframes(customer_data, sales)


def test_merge_custom_join_key():
    customers = pd.DataFrame({
        "id": [1, 2],
        "name": ["John", "Alice"]
    })

    sales = pd.DataFrame({
        "id": [1, 2],
        "amount": [100, 200]
    })

    result = merger.merge_dataframes(
        customers,
        sales,
        join_key="id"
    )

    assert len(result) == 2


def test_merge_all(customer_data, sales_data):
    result = merger.merge_all(customer_data, sales_data)

    assert set(result.keys()) == {"inner", "left", "outer"}
    assert len(result["inner"]) == 2
    assert len(result["left"]) == 3
    assert len(result["outer"]) == 4
def test_clean_missing_values_fill_all_missing_numeric():
    df = pd.DataFrame({
        "age": pd.Series([None, None], dtype="float64"),
    })

    result = cleaner.clean_missing_values(df, "fill")

    assert result["age"].isna().all()
