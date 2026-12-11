from gradebench.geometry import measure_margins, warp_card
from gradebench.synthetic import build_set


def test_bench_photo_recovers_known_margins():
    specimens = build_set()
    for specimen in (specimens[0], specimens[4], specimens[7]):
        card = warp_card(specimen.worn)
        measured = measure_margins(card)
        truth = specimen.worn_margins
        for side in ("left", "right", "top", "bottom"):
            assert abs(measured[f"{side}_px"] - truth[side]) <= 6, (specimen.card_id, side, measured, truth)


def test_even_card_is_inside_the_gem_mint_split():
    specimen = build_set()[0]
    measured = measure_margins(warp_card(specimen.photo))
    assert measured["major"] < 0.60
    assert abs(measured["left_px"] - 50) <= 6
    assert abs(measured["top_px"] - 62) <= 6
