from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_psgc_validation_passes() -> None:
    response = client.get("/api/v1/geo/validate")
    assert response.status_code == 200
    report = response.json()
    assert report["valid"] is True
    assert report["region_count"] == 18
    assert report["province_count"] == 82
    assert report["duplicate_psgc_count"] == 0
    assert report["missing_parent_count"] == 0
    assert report["invalid_name_count"] == 0
    assert report["missing_geometry_count"] == 0
    assert report["hierarchy_error_count"] == 0


def test_get_regions_returns_18_with_nir() -> None:
    response = client.get("/api/v1/geo/regions")
    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 18
    codes = {item["psgc_code"] for item in payload["items"]}
    assert "1300000000" in codes  # NCR
    assert "1800000000" in codes  # Negros Island Region (NIR)
    assert "1900000000" in codes  # BARMM


def test_get_provinces_filtered_by_region() -> None:
    # Region I (0100000000) has 4 provinces
    response = client.get("/api/v1/geo/provinces", params={"region_code": "0100000000"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 4
    assert all(item["region_psgc_code"] == "0100000000" for item in payload["items"])


def test_get_municipalities_filtered_by_province() -> None:
    # Ilocos Norte (0102800000)
    response = client.get(
        "/api/v1/geo/municipalities",
        params={"province_code": "0102800000"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] > 0
    assert all(item["province_psgc_code"] == "0102800000" for item in payload["items"])


def test_get_region_boundaries_geojson() -> None:
    response = client.get("/api/v1/geo/boundaries", params={"level": "region"})
    assert response.status_code == 200
    gj = response.json()
    assert gj["type"] == "FeatureCollection"
    assert len(gj["features"]) == 18
    assert all(f["properties"]["psgc_code"] for f in gj["features"])
