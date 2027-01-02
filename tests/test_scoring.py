from core.scoring import load_config, score_segment

# a road without any problem
GOOD = {"obstacle_distance": "aucun", "obstacle_type": "aucun", "glissiere": "absente",
        "accotement": "revetu", "separation": "tpc_ou_barriere", "marquage": "visible",
        "intersection": "aucune", "courbe": "non", "trottoir": "present",
        "passage_pieton": "oui", "pietons": "non", "limite": 50, "v85": None}


def score(**changes):
    return score_segment({**GOOD, **changes}, load_config())


def test_good_road_has_five_stars():
    assert (score()["score"], score()["etoiles"]) == (100, 5)


def test_close_obstacle_lowers_the_score():
    assert score(obstacle_distance="moins_5m", obstacle_type="arbre")["score"] == 75


def test_no_separation_at_high_speed_caps_the_stars():
    result = score(separation="aucune", limite=90)
    assert result["plafonne"] and result["etoiles"] == 2