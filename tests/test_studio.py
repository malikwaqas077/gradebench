import io
from pathlib import Path
from fastapi.testclient import TestClient
from gradebench.studio import app
from gradebench.inspect_card import margins
from scripts.fresh_inputs import make

client = TestClient(app)
url = "/gradebench/api/"


def submit(data, opts="{}"):
    return client.post(
        url + "inspect", files={"file": ("new.png", data)}, data={"controls": opts}
    )


def test_shapes(tmp_path):
    make(tmp_path)
    for name in ("blank", "rectangle"):
        assert submit((tmp_path / (name + ".png")).read_bytes()).status_code == 422


def test_unknown_title_and_border(tmp_path):
    make(tmp_path)
    for name in ("teal", "gray", "white", "shift"):
        res = submit((tmp_path / (name + ".png")).read_bytes()).json()
        assert abs(res["margins"]["left"] - (75 if name == "shift" else 50)) < 1
        assert "LUNAR" in res["ocr"]["title"].upper()
        assert not res["match"]["confident"]
        assert not res["match"]["name"]
        assert "surface" not in res["sub"]


def test_paired():
    for side in ["front", "back"]:
        data = client.get(url + "image/atlas-0/" + side).content
        res = submit(data, '{"back":true}' if side == "back" else "{}").json()
        assert res["margins"]
        if side == "front":
            assert res["match"]["name"] == "Solstice Ridge"
            assert len(res["match"]["candidates"]) == 3
            assert {m["kind"] for m in res["marks"]} == {"surface", "corners", "edges"}
        else:
            assert not res["sub"]


def test_invalid():
    assert submit(b"invalid").status_code == 422
    assert submit(b"invalid", '{"guide":[1,3,15,35]}').status_code == 400
    assert submit(b"invalid", '{"points":[[1,2]]}').status_code == 400


def test_no_public_log():
    assert client.get(url + "reviews").status_code == 404
    assert client.post(url + "reviews", json={}).status_code in (404, 405)


def test_margins():
    assert margins([60, 20, 40, 40])["left"] == 75
    assert margins([0, 0, 1, 3]) is None
