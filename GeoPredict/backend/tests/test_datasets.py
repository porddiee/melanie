import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_list_datasets_returns_seeded_psgc() -> None:
    response = client.get("/api/v1/datasets")
    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] >= 3
    names = {item["name"] for item in payload["items"]}
    assert "PSGC 18 Administrative Region Boundaries" in names


def test_preview_rejects_invalid_csv_conditions() -> None:
    # 1. Wrong file extension
    res_ext = client.post(
        "/api/v1/datasets/preview",
        files={"file": ("bad.txt", b"psgc_code,indicator_name,year,value\n", "text/plain")},
    )
    assert res_ext.status_code == 200
    assert res_ext.json()["valid"] is False
    assert res_ext.json()["errors"][0]["code"] == "INVALID_FILE_TYPE"

    # 2. Missing required columns
    res_cols = client.post(
        "/api/v1/datasets/preview",
        files={"file": ("missing.csv", b"psgc_code,year\n1300000000,2024\n", "text/csv")},
    )
    assert res_cols.status_code == 200
    assert res_cols.json()["valid"] is False
    assert res_cols.json()["errors"][0]["code"] == "MISSING_REQUIRED_COLUMNS"

    # 3. Invalid PSGC, missing value, duplicate row, bad numeric
    bad_csv = (
        "psgc_code,indicator_name,year,value,unit\n"
        "9999999999,Population,2024,1000,persons\n"
        "1300000000,Population,2024,13484462,persons\n"
        "1300000000,Population,2024,13484462,persons\n"
        "1800000000,Population,not_a_year,abc,persons\n"
    ).encode("utf-8")
    res_rows = client.post(
        "/api/v1/datasets/preview",
        files={"file": ("errors.csv", bad_csv, "text/csv")},
    )
    assert res_rows.status_code == 200
    body = res_rows.json()
    assert body["valid"] is False
    codes = {e["code"] for e in body["errors"]}
    assert "INVALID_PSGC_CODE" in codes
    assert "DUPLICATE_RECORD" in codes
    assert "INVALID_YEAR" in codes
    assert "INVALID_NUMERIC_VALUE" in codes


def test_import_rejects_invalid_dataset_with_422() -> None:
    bad_csv = b"psgc_code,indicator_name,year,value\n9999999999,Pop,2024,100\n"
    res = client.post(
        "/api/v1/datasets/import",
        files={"file": ("invalid.csv", bad_csv, "text/csv")},
        data={
            "name": "Should Fail",
            "category": "Population and Demographics",
            "source": "Test",
            "coverage": "National",
        },
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "INVALID_DATASET"


def test_full_dataset_import_retrieve_and_delete() -> None:
    unique_name = f"Test Regional Indicator {uuid.uuid4().hex[:8]}"
    valid_csv = (
        "psgc_code,indicator_name,year,value,unit\n"
        "1300000000,Regional Test Metric,2024,100.5,index\n"
        "1800000000,Regional Test Metric,2024,88.2,index\n"
    ).encode("utf-8")

    # Preview
    prev = client.post(
        "/api/v1/datasets/preview",
        files={"file": ("valid.csv", valid_csv, "text/csv")},
    )
    assert prev.status_code == 200
    assert prev.json()["valid"] is True
    assert prev.json()["valid_rows"] == 2
    assert prev.json()["detected_date_range"] == "2024"

    # Import
    imp = client.post(
        "/api/v1/datasets/import",
        files={"file": ("valid.csv", valid_csv, "text/csv")},
        data={
            "name": unique_name,
            "category": "Population and Demographics",
            "source": "Philippine Statistics Authority (PSA)",
            "source_url": "https://psa.gov.ph",
            "coverage": "NCR and NIR",
            "date_range": "2024",
            "units": "index",
            "description": "Automated pytest verification dataset",
            "is_demonstration": "true",
        },
    )
    assert imp.status_code == 201
    created = imp.json()
    dataset_id = created["id"]
    assert created["record_count"] == 2
    assert created["is_demonstration"] is True

    try:
        # Retrieve detail
        detail = client.get(f"/api/v1/datasets/{dataset_id}")
        assert detail.status_code == 200
        assert detail.json()["dataset"]["name"] == unique_name
        assert len(detail.json()["records"]) == 2
    finally:
        # Clean up
        del_res = client.delete(f"/api/v1/datasets/{dataset_id}")
        assert del_res.status_code == 204
