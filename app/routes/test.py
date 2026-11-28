import math
from datetime import datetime

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_mail import Message

from app.decorators import role_required
from app.extensions import db, mail
from app.models import Answer, Attempt, FactorResult
from app.scoring import FACTORS, level_for, score_answers
from app.test_data import load_factors, load_key, load_questions

bp = Blueprint("test", __name__, url_prefix="/test")

PAGE_SIZE = 10


def _get_respondent():
    r = current_user.respondent
    if r is None:
        flash("Сначала заполните профиль респондента.", "error")
        return None
    if not r.consent or not r.full_name:
        flash("Заполните профиль и дайте согласие на обработку данных.", "error")
        return None
    return r


def _get_attempt(attempt_id):
    attempt = Attempt.query.get_or_404(attempt_id)
    r = _get_respondent()
    if r is None:
        return None, None
    if attempt.respondent_id != r.id:
        abort(403)
    if attempt.finished_at is not None:
        return attempt, "finished"
    return attempt, None


@bp.route("/", methods=["GET", "POST"])
@role_required("respondent")
def index():
    r = _get_respondent()
    if r is None:
        return redirect(url_for("auth.profile"))

    if request.method == "POST":
        active = (
            Attempt.query.filter_by(respondent_id=r.id, finished_at=None)
            .order_by(Attempt.started_at.desc())
            .first()
        )
        if active:
            return redirect(url_for("test.run", attempt_id=active.id))
        attempt = Attempt(respondent_id=r.id)
        db.session.add(attempt)
        db.session.commit()
        flash("Тест начат. Отвечайте на все вопросы.")
        return redirect(url_for("test.run", attempt_id=attempt.id))

    questions = load_questions()
    return render_template("test/index.html", questions=questions, question_count=len(questions))


@bp.route("/run/<int:attempt_id>", methods=["GET", "POST"])
@role_required("respondent")
def run(attempt_id):
    attempt, status = _get_attempt(attempt_id)
    if attempt is None:
        return redirect(url_for("auth.profile"))
    if status == "finished":
        return redirect(url_for("test.result", attempt_id=attempt.id))

    questions = load_questions()
    total_pages = math.ceil(len(questions) / PAGE_SIZE)
    page = request.args.get("page", 1, type=int)
    page = max(1, min(page, total_pages))

    saved = {a.question_no: a.answer for a in Answer.query.filter_by(attempt_id=attempt.id)}
    page_questions = questions[(page - 1) * PAGE_SIZE : page * PAGE_SIZE]

    if request.method == "POST":
        missing = [q["no"] for q in page_questions if request.form.get(f"q_{q['no']}") not in ("yes", "no")]
        if missing:
            flash("Ответьте на все вопросы на этой странице.", "error")
            return redirect(url_for("test.run", attempt_id=attempt.id, page=page))

        for q in page_questions:
            value = request.form.get(f"q_{q['no']}") == "yes"
            existing = Answer.query.filter_by(attempt_id=attempt.id, question_no=q["no"]).first()
            if existing:
                existing.answer = value
            else:
                db.session.add(Answer(attempt_id=attempt.id, question_no=q["no"], answer=value))
        db.session.commit()

        answered = Answer.query.filter_by(attempt_id=attempt.id).count()
        if page < total_pages:
            return redirect(url_for("test.run", attempt_id=attempt.id, page=page + 1))
        return redirect(url_for("test.finish", attempt_id=attempt.id))

    answered = len(saved)
    return render_template(
        "test/run.html",
        attempt=attempt,
        questions=page_questions,
        page=page,
        total_pages=total_pages,
        question_count=len(questions),
        answered=answered,
        saved=saved,
    )


@bp.route("/finish/<int:attempt_id>", methods=["GET", "POST"])
@role_required("respondent")
def finish(attempt_id):
    attempt, status = _get_attempt(attempt_id)
    if attempt is None:
        return redirect(url_for("auth.profile"))
    if status == "finished":
        return redirect(url_for("test.result", attempt_id=attempt.id))

    questions = load_questions()
    answers_rows = Answer.query.filter_by(attempt_id=attempt.id).all()
    answers = {a.question_no: a.answer for a in answers_rows}

    if len(answers) < len(questions):
        flash("Не все вопросы отвечены. Вернитесь к тесту.", "error")
        first_unanswered = next(
            (i // PAGE_SIZE + 1 for i, q in enumerate(questions) if q["no"] not in answers), 1
        )
        return redirect(url_for("test.run", attempt_id=attempt.id, page=first_unanswered))

    if request.method == "POST":
        result = score_answers(answers, load_key())

        FactorResult.query.filter_by(attempt_id=attempt.id).delete()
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
        attempt.finished_at = datetime.utcnow()
        attempt.total_mismatches = result["total_mismatches"]
        attempt.total_percent = result["total_percent"]
        db.session.commit()
        flash("Тест завершён. Результаты сохранены.")
        return redirect(url_for("test.result", attempt_id=attempt.id))

    return render_template(
        "test/finish.html",
        attempt=attempt,
        answered=len(answers),
        question_count=len(questions),
    )


@bp.route("/<int:attempt_id>/result")
@login_required
def result(attempt_id):
    attempt = Attempt.query.get_or_404(attempt_id)
    is_owner = current_user.respondent and attempt.respondent_id == current_user.respondent.id
    is_psychologist = current_user.role == "psychologist"
    if not (is_owner or is_psychologist):
        abort(403)
    if attempt.finished_at is None:
        abort(400)

    factors = sorted(attempt.factor_results.all(), key=lambda f: f.factor_no)
    descriptions = load_factors()
    for f in factors:
        info = descriptions.get(str(f.factor_no), {})
        f.name = info.get("name") or FACTORS.get(f.factor_no, {}).get("name", f"Фактор {f.factor_no}")
        f.description = info.get("description", "")
    return render_template(
        "test/result.html",
        attempt=attempt,
        factors=factors,
        total_level=level_for(attempt.total_percent or 0),
    )


@bp.route("/<int:attempt_id>/email", methods=["POST"])
@login_required
def send_result(attempt_id):
    attempt = Attempt.query.get_or_404(attempt_id)
    if not (current_user.respondent and attempt.respondent_id == current_user.respondent.id):
        abort(403)
    if attempt.finished_at is None:
        abort(400)

    factors = sorted(attempt.factor_results.all(), key=lambda f: f.factor_no)
    descriptions = load_factors()
    lines = [
        f"Респондент: {attempt.respondent.full_name or '—'} ({attempt.respondent.user.email})",
        f"Дата завершения: {attempt.finished_at.strftime('%d.%m.%Y %H:%M')}",
        f"Всего несовпадений: {attempt.total_mismatches} ({attempt.total_percent}%)",
        "",
        "Результаты по факторам:",
    ]
    for f in factors:
        name = descriptions.get(str(f.factor_no), {}).get(
            "name", FACTORS.get(f.factor_no, {}).get("name", f"Фактор {f.factor_no}")
        )
        lines.append(f"- {f.factor_no}. {name}: {f.mismatches}/{f.total} ({f.percent}%), {f.level}")
    body = "\n".join(lines)

    msg = Message(
        subject=f"Результат теста Филлипса №{attempt.id}",
        recipients=[current_user.email],
        body=body,
    )
    try:
        mail.send(msg)
        flash("Результат отправлен на вашу почту.")
    except Exception as e:
        current_app.logger.warning("SMTP недоступен (%s), письмо выведено в консоль.", e)
        print(f"\n=== Письмо (SMTP недоступен) ===\nТема: {msg.subject}\nКому: {', '.join(msg.recipients)}\n\n{body}\n===\n")
        flash("SMTP не настроен — письмо выведено в консоль сервера.", "error")
    return redirect(url_for("test.result", attempt_id=attempt.id))
