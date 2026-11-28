"""Заполнение БД тестовыми данными: 10 респондентов со случайными ответами.

Запуск: python seed.py  (из корня проекта, venv активирован)
"""

import random
from datetime import datetime, timedelta

from app import create_app
from app.extensions import db
from app.models import Answer, Attempt, FactorResult, Respondent, User
from app.scoring import score_answers
from app.test_data import load_key, load_questions

random.seed(42)

NAMES = [
    ("Смирнова Анна", "5А", 11, "female"),
    ("Кузнецов Дмитрий", "5А", 11, "male"),
    ("Попова Мария", "6Б", 12, "female"),
    ("Волков Игорь", "6Б", 12, "male"),
    ("Соколова Елена", "7А", 13, "female"),
    ("Морозов Павел", "7А", 13, "male"),
    ("Васильева Ольга", "8Б", 14, "female"),
    ("Новиков Сергей", "8Б", 14, "male"),
    ("Фёдорова Наталья", "9В", 15, "female"),
    ("Захаров Алексей", "9В", 15, "male"),
]

PASSWORD = "password123"


def main():
    app = create_app()
    with app.app_context():
        questions = load_questions()
        key = load_key()

        for i, (name, klass, age, gender) in enumerate(NAMES, start=1):
            email = f"respondent{i}@example.com"
            if User.query.filter_by(email=email).first():
                print(f"пропуск {email} (уже есть)")
                continue

            user = User(email=email, role="respondent")
            user.set_password(PASSWORD)
            db.session.add(user)
            db.session.flush()

            respondent = Respondent(
                user_id=user.id,
                full_name=name,
                school_class=klass,
                age=age,
                gender=gender,
                consent=True,
            )
            db.session.add(respondent)
            db.session.flush()

            answers = {q["no"]: random.random() < 0.5 for q in questions}
            attempt = Attempt(
                respondent_id=respondent.id,
                started_at=datetime.utcnow() - timedelta(days=random.randint(0, 30)),
            )
            db.session.add(attempt)
            db.session.flush()

            for q in questions:
                db.session.add(
                    Answer(attempt_id=attempt.id, question_no=q["no"], answer=answers[q["no"]])
                )

            result = score_answers(answers, key)
            for f in result["factors"]:
                db.session.add(
                    FactorResult(
                        attempt_id=attempt.id,
                        factor_no=f["factor_no"],
                        mismatches=f["mismatches"],
                        total=f["total"],
                        percent=f["percent"],
                        level=f["level"],
                    )
                )
            attempt.finished_at = attempt.started_at + timedelta(minutes=20)
            attempt.total_mismatches = result["total_mismatches"]
            attempt.total_percent = result["total_percent"]

            db.session.commit()
            print(f"создан {email} ({name}, {klass}) — {result['total_percent']}%")

        print("Готово. Пароль всех респондентов:", PASSWORD)


if __name__ == "__main__":
    main()
