"""Подсчёт результатов теста школьной тревожности Филлипса.

Ответ «да» -> "+", ответ «нет» -> "-".
Несовпадение ответа с ключом считается проявлением тревожности.
"""

QUESTION_COUNT = 58

FACTORS = {
    1: {
        "name": "Общая тревожность в школе",
        "questions": [2, 4, 7, 12, 16, 21, 23, 26, 28, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58],
    },
    2: {
        "name": "Переживание социального стресса",
        "questions": [5, 10, 15, 20, 24, 30, 33, 36, 39, 42, 44],
    },
    3: {
        "name": "Фрустрация потребности в достижении успеха",
        "questions": [1, 3, 6, 11, 17, 19, 25, 29, 32, 35, 38, 41, 43],
    },
    4: {
        "name": "Страх самовыражения",
        "questions": [27, 31, 34, 37, 40, 45],
    },
    5: {
        "name": "Страх ситуации проверки знаний",
        "questions": [2, 7, 12, 16, 21, 26],
    },
    6: {
        "name": "Страх не соответствовать ожиданиям окружающих",
        "questions": [3, 8, 13, 17, 22],
    },
    7: {
        "name": "Низкая физиологическая сопротивляемость стрессу",
        "questions": [9, 14, 18, 23, 28],
    },
    8: {
        "name": "Проблемы и страхи в отношениях с учителями",
        "questions": [2, 6, 11, 32, 35, 41, 44, 47],
    },
}


def answer_sign(answer: bool) -> str:
    """True ("да") -> "+", False ("нет") -> "-"."""
    return "+" if answer else "-"


def is_mismatch(answer: bool, key_sign: str) -> bool:
    return answer_sign(answer) != key_sign


def level_for(percent: float) -> str:
    if percent > 75:
        return "высокая"
    if percent > 50:
        return "повышенная"
    return "норма"


def _count_mismatches(question_numbers, answers, key):
    mismatches = 0
    for no in question_numbers:
        expected = key.get(no, key.get(str(no)))
        if expected is None:
            continue
        if is_mismatch(answers.get(no), expected):
            mismatches += 1
    return mismatches, len(question_numbers)


def score_answers(answers: dict, key: dict, factors: dict = FACTORS) -> dict:
    """answers: {question_no: bool}, key: {question_no(str|int): "+"|"-"}.

    Возвращает {"total_mismatches", "total_percent", "total_level", "factors": [...]}.
    """
    factor_results = []
    for factor_no in sorted(factors):
        info = factors[factor_no]
        mismatches, total = _count_mismatches(info["questions"], answers, key)
        percent = round(mismatches / total * 100, 1) if total else 0.0
        factor_results.append({
            "factor_no": factor_no,
            "name": info["name"],
            "mismatches": mismatches,
            "total": total,
            "percent": percent,
            "level": level_for(percent),
        })

    all_questions = sorted({no for f in factors.values() for no in f["questions"]})
    total_mismatches, total_questions = _count_mismatches(all_questions, answers, key)
    total_percent = round(total_mismatches / total_questions * 100, 1) if total_questions else 0.0

    return {
        "total_mismatches": total_mismatches,
        "total_percent": total_percent,
        "total_level": level_for(total_percent),
        "factors": factor_results,
    }
