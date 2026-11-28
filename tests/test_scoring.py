from app.scoring import FACTORS, answer_sign, is_mismatch, level_for, score_answers


def test_answer_sign():
    assert answer_sign(True) == "+"
    assert answer_sign(False) == "-"


def test_is_mismatch():
    assert is_mismatch(True, "+") is False
    assert is_mismatch(False, "-") is False
    assert is_mismatch(True, "-") is True
    assert is_mismatch(False, "+") is True


def test_level_boundaries():
    assert level_for(0) == "норма"
    assert level_for(50) == "норма"
    assert level_for(50.1) == "повышенная"
    assert level_for(75) == "повышенная"
    assert level_for(75.1) == "высокая"
    assert level_for(100) == "высокая"


def test_score_all_match_is_norm():
    key = {no: "-" for no in range(1, 59)}
    key[11] = key[20] = key[22] = key[24] = key[25] = key[30] = "+"
    key[35] = key[36] = key[38] = key[39] = key[41] = key[43] = key[44] = "+"
    answers = {no: (sign == "+") for no, sign in key.items()}
    result = score_answers(answers, key)
    assert result["total_mismatches"] == 0
    assert result["total_percent"] == 0.0
    assert result["total_level"] == "норма"
    assert all(f["level"] == "норма" for f in result["factors"])
    assert len(result["factors"]) == 8


def test_score_factor_percent_and_levels():
    factors = {
        1: {"name": "F1", "questions": [1, 2, 3, 4]},
    }
    key = {1: "-", 2: "-", 3: "-", 4: "-"}
    # 1 несовпадение из 4 = 25%
    answers = {1: True, 2: False, 3: False, 4: False}
    result = score_answers(answers, key, factors)
    f = result["factors"][0]
    assert f["mismatches"] == 1
    assert f["total"] == 4
    assert f["percent"] == 25.0
    assert f["level"] == "норма"
    assert result["total_mismatches"] == 1
    assert result["total_percent"] == 25.0


def test_score_boundary_50_and_75_percent():
    factors = {1: {"name": "F1", "questions": [1, 2]}}
    key = {1: "-", 2: "-"}
    # 1 из 2 = 50% -> повышенная? нет: <=50 норма
    answers = {1: True, 2: False}
    result = score_answers(answers, key, factors)
    assert result["factors"][0]["percent"] == 50.0
    assert result["factors"][0]["level"] == "норма"

    factors4 = {1: {"name": "F1", "questions": [1, 2, 3, 4]}}
    key4 = {1: "-", 2: "-", 3: "-", 4: "-"}
    answers4 = {1: True, 2: True, 3: True, 4: False}  # 3/4 = 75%
    result = score_answers(answers4, key4, factors4)
    assert result["factors"][0]["percent"] == 75.0
    assert result["factors"][0]["level"] == "повышенная"

    answers5 = {1: True, 2: True, 3: True, 4: True}  # 4/4 = 100%
    result = score_answers(answers5, key4, factors4)
    assert result["factors"][0]["level"] == "высокая"


def test_real_factors_cover_all_questions():
    all_questions = sorted({no for f in FACTORS.values() for no in f["questions"]})
    assert all_questions == list(range(1, 59))
