from gradebench.defects import measure_defects
from gradebench.geometry import measure_margins, warp_card
from gradebench.synthetic import build_set


def test_painted_wear_is_flagged_and_a_clean_card_is_not():
    for specimen in build_set():
        worn = measure_defects(warp_card(specimen.worn), measure_margins(warp_card(specimen.worn)))
        for corner in specimen.defects["corners"]:
            assert corner in worn["flagged_corners"], (specimen.card_id, corner, worn["corners"])
        for edge in specimen.defects["edges"]:
            assert edge in worn["flagged_edges"], (specimen.card_id, edge, worn["edges"])
        assert worn["surface_flag"] is specimen.defects["surface"], (
            specimen.card_id, worn["surface"], specimen.defects["surface"]
        )
        clean = measure_defects(warp_card(specimen.photo), measure_margins(warp_card(specimen.photo)))
        assert clean["flagged_corners"] == []
        assert clean["flagged_edges"] == []
        assert clean["surface_flag"] is False
