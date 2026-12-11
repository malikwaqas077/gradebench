from gradebench.policy import centring_grade, off_centre, suggested_overall, wear_grade


def test_gem_mint_is_stricter_than_sixty_forty():
    assert centring_grade(0.599).grade == 10
    assert centring_grade(0.60).grade == 9


def test_published_bands():
    assert centring_grade(0.65).grade == 9
    assert centring_grade(0.70).grade == 8
    assert centring_grade(0.75).grade == 7
    assert centring_grade(0.80).grade == 6
    assert centring_grade(0.83).grade == 3
    assert centring_grade(0.90).grade == 1
    assert centring_grade(0.90).missed_weakest_bar


def test_off_centre_needs_two_grades():
    assert off_centre(7, 9, 9, 9)
    assert not off_centre(8, 9, 9, 9)
    grade, qualifier = suggested_overall(7, 9, 9, 9)
    assert (grade, qualifier) == (9, "OC")
    grade, qualifier = suggested_overall(9, 9, 8, 8)
    assert (grade, qualifier) == (8, "")


def test_wear_grades_fall_as_the_fraction_rises():
    assert wear_grade(0.0, "corner") == 10
    assert wear_grade(0.5, "corner") == 4
