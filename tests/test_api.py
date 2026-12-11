import os

from fastapi.testclient import TestClient

os.environ["GRADEBENCH_REVIEWS"] = "/tmp/gradebench-test-reviews.sqlite"
if os.path.exists("/tmp/gradebench-test-reviews.sqlite"):
    os.remove("/tmp/gradebench-test-reviews.sqlite")

from gradebench.api import app  # noqa: E402

client = TestClient(app)


def test_health():
    body = client.get("/gradebench/api/health").json()
    assert body["status"] == "ok"
    assert body["name"] == "gradebench"


def test_quiet_lantern_is_off_centre_and_can_be_saved():
    listed = client.get("/gradebench/api/samples").json()["samples"]
    assert any(row["id"] == "card-04-worn" and row["featured"] for row in listed)
    photo = client.get("/gradebench/api/media/card-04-worn.jpg")
    assert photo.status_code == 200
    assert photo.headers["content-type"] == "image/jpeg"
    report = client.post("/gradebench/api/grade/card-04-worn").json()
    assert report["match"]["card_id"] == "card-04"
    assert report["qualifier"] == "OC"
    assert report["subgrades"]["centring"] <= 6
    assert report["ocr"]["agrees_with_match"]
    saved = client.post(
        "/gradebench/api/reviews",
        json={
            "sample_id": "card-04-worn",
            "name": report["match"]["name"],
            "corners": report["subgrades"]["corners"],
            "edges": report["subgrades"]["edges"],
            "surface": report["subgrades"]["surface"],
            "centring": report["subgrades"]["centring"],
            "note": "Centring only. Leave the rest.",
            "suggestion": {"grade": report["suggested_grade"], "qualifier": report["qualifier"]},
        },
    ).json()
    assert saved["qualifier"] == "OC"
    label = client.get(f"/gradebench/api/reviews/{saved['id']}/label.svg")
    assert label.status_code == 200
    assert b"Not an Ace certification" in label.content
    assert b"Quiet Lantern" in label.content
