from gradebench.geometry import warp_card
from gradebench.identify import Catalogue, Entry
from gradebench.pipeline import grade_image
from gradebench.synthetic import build_set


def _catalogue():
    specimens = build_set()
    entries = [
        Entry(specimen.card_id, specimen.name, specimen.clean, {})
        for specimen in specimens
    ]
    return specimens, Catalogue(entries)


def test_worn_photos_match_the_right_card():
    specimens, catalogue = _catalogue()
    for specimen in specimens:
        found = catalogue.match(warp_card(specimen.worn))
        assert found["confident"], found
        assert found["card_id"] == specimen.card_id


def test_title_ocr_agrees_on_a_holdout_card():
    specimens, catalogue = _catalogue()
    report = grade_image(specimens[12].photo, catalogue, "card-12-clean")
    assert report["match"]["card_id"] == "card-12"
    assert report["ocr"]["agrees_with_match"]
    assert report["subgrades"]["centring"] == 10
