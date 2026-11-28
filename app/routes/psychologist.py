import csv
import io
from datetime import datetime

from flask import Blueprint, Response, abort, render_template, request, url_for
from app.decorators import role_required
from app.extensions import db
from app.models import Attempt, Respondent
from app.scoring import FACTORS, level_for
from app.test_data import load_factors, load_questions

bp = Blueprint("psychologist", __name__, url_prefix="/psy")


def _base_query():
    return (
        Attempt.query.filter(Attempt.finished_at.isnot(None))
        .join(Respondent, Attempt.respondent_id == Respondent.id)
    )


def _parse_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return None


@bp.route("/")
@role_required("psychologist")
def dashboard():
    q = request.args.get("q", "").strip()
    klass = request.args.get("class", "")
    date_from = _parse_date(request.args.get("date_from"))
    date_to = _parse_date(request.args.get("date_to"))
    sort = request.args.get("sort", "date")
    order = request.args.get("order", "desc")

    query = _base_query()
    if q:
        query = query.filter(Respondent.full_name.ilike(f"%{q}%"))
    if klass:
        query = query.filter(Respondent.school_class == klass)
    if date_from:
        query = query.filter(Attempt.finished_at >= date_from)
    if date_to:
        query = query.filter(Attempt.finished_at < date_to.replace(hour=23, minute=59, second=59))

    sort_columns = {
        "name": Respondent.full_name,
        "date": Attempt.finished_at,
        "percent": Attempt.total_percent,
    }
    column = sort_columns.get(sort, Attempt.finished_at)
    query = query.order_by(column.asc() if order == "asc" else column.desc())

    attempts = query.all()
    for a in attempts:
        a.level = level_for(a.total_percent or 0)

    classes = [
        row[0]
        for row in db.session.query(Respondent.school_class)
        .filter(Respondent.school_class.isnot(None), Respondent.school_class != "")
        .distinct()
        .order_by(Respondent.school_class)
        .all()
    ]

    return render_template(
        "psychologist/dashboard.html",
        attempts=attempts,
        classes=classes,
        filters={"q": q, "class": klass, "date_from": request.args.get("date_from", ""),
                 "date_to": request.args.get("date_to", ""), "sort": sort, "order": order},
    )


def _latest_attempts_by_respondent(respondent_ids=None):
    """Последняя завершённая попытка для каждого респондента."""
    query = _base_query()
    if respondent_ids is not None:
        query = query.filter(Attempt.respondent_id.in_(respondent_ids))
    attempts = query.order_by(Attempt.respondent_id, Attempt.finished_at.desc()).all()
    latest = {}
    for a in attempts:
        latest.setdefault(a.respondent_id, a)
    return latest


def _factor_percents(attempt):
    return {f.factor_no: f.percent for f in attempt.factor_results.all()}


@bp.route("/respondent/<int:rid>")
@role_required("psychologist")
def respondent_card(rid):
    respondent = Respondent.query.get_or_404(rid)
    attempts = (
        Attempt.query.filter_by(respondent_id=rid).filter(Attempt.finished_at.isnot(None))
        .order_by(Attempt.finished_at.desc())
        .all()
    )
    for a in attempts:
        a.level = level_for(a.total_percent or 0)
    latest = attempts[0] if attempts else None

    factors = []
    answers_rows = []
    if latest:
        descriptions = load_factors()
        factors = sorted(latest.factor_results.all(), key=lambda f: f.factor_no)
        for f in factors:
            info = descriptions.get(str(f.factor_no), {})
            f.name = info.get("name") or FACTORS.get(f.factor_no, {}).get("name", f"Фактор {f.factor_no}")
            f.description = info.get("description", "")
        texts = {q["no"]: q["text"] for q in load_questions()}
        answers_rows = sorted(latest.answers.all(), key=lambda a: a.question_no)
        for a in answers_rows:
            a.text = texts.get(a.question_no, f"Вопрос {a.question_no}")
            a.answer_label = "Да" if a.answer else "Нет"

    return render_template(
        "psychologist/respondent.html",
        respondent=respondent,
        attempts=attempts,
        latest=latest,
        factors=factors,
        answers=answers_rows,
        total_level=level_for(latest.total_percent or 0) if latest else None,
    )


@bp.route("/class-summary")
@role_required("psychologist")
def class_summary():
    klass = request.args.get("class", "").strip()
    if not klass:
        abort(400)
    rows, counts = _class_summary_data(klass)
    return render_template(
        "psychologist/class_summary.html",
        klass=klass,
        rows=rows,
        counts=counts,
        factor_names={no: info["name"] for no, info in FACTORS.items()},
    )


def _class_summary_data(klass):
    respondents = Respondent.query.filter_by(school_class=klass).all()
    latest = _latest_attempts_by_respondent([r.id for r in respondents])
    rows = []
    counts = {no: 0 for no in FACTORS}
    for r in sorted(respondents, key=lambda x: x.full_name or ""):
        attempt = latest.get(r.id)
        if attempt is None:
            continue
        percents = _factor_percents(attempt)
        row = {"respondent": r, "attempt": attempt, "percents": percents,
               "level": level_for(attempt.total_percent or 0)}
        rows.append(row)
        for no, pct in percents.items():
            if pct > 50:
                counts[no] = counts.get(no, 0) + 1
    return rows, counts


@bp.route("/class-summary/export")
@role_required("psychologist")
def class_summary_export():
    klass = request.args.get("class", "").strip()
    fmt = request.args.get("format", "csv")
    if not klass or fmt not in ("csv", "xlsx"):
        abort(400)

    rows, counts = _class_summary_data(klass)
    factor_names = {no: info["name"] for no, info in FACTORS.items()}
    headers = ["ФИО", "Класс"] + [factor_names[no] for no in sorted(FACTORS)] + ["Всего %", "Уровень"]

    data = []
    for row in rows:
        r = row["respondent"]
        data.append(
            [r.full_name or "", r.school_class or ""]
            + [row["percents"].get(no, "") for no in sorted(FACTORS)]
            + [row["attempt"].total_percent, row["level"]]
        )
    data.append([])
    data.append(["Учеников с превышением (>50%) по фактору"] + [""] * (len(headers) - len(FACTORS) - 1)
                + [counts.get(no, 0) for no in sorted(FACTORS)])

    safe_class = "".join(c if c.isalnum() else "_" for c in klass)
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(headers)
        writer.writerows(data)
        return Response(
            "\ufeff" + buf.getvalue(),
            mimetype="text/csv; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=class_{safe_class}.csv"},
        )

    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = f"Класс {klass}"[:31]
    ws.append(headers)
    for row in data:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return Response(
        buf.getvalue(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=class_{safe_class}.xlsx"},
    )


@bp.route("/respondent/<int:rid>/compare")
@role_required("psychologist")
def compare(rid):
    respondent = Respondent.query.get_or_404(rid)
    attempts = (
        Attempt.query.filter_by(respondent_id=rid).filter(Attempt.finished_at.isnot(None))
        .order_by(Attempt.finished_at.desc())
        .all()
    )
    ids = request.args.get("attempts", "")
    selected_ids = [int(x) for x in ids.split(",") if x.isdigit()][:2] or [a.id for a in attempts[:2]]
    selected = [a for a in attempts if a.id in selected_ids]
    if len(selected) < 2:
        abort(400)

    factor_ids = sorted(FACTORS)
    table = []
    for no in factor_ids:
        cells = []
        for a in selected:
            fr = next((f for f in a.factor_results if f.factor_no == no), None)
            cells.append(fr.percent if fr else None)
        table.append({"no": no, "name": FACTORS[no]["name"], "cells": cells})

    totals = [
        {"attempt": a, "level": level_for(a.total_percent or 0),
         "delta": (selected[1].total_percent - selected[0].total_percent)
         if len(selected) == 2 and a is selected[1] else None}
        for a in selected
    ]

    return render_template(
        "psychologist/compare.html",
        respondent=respondent,
        attempts=attempts,
        selected=selected,
        table=table,
        totals=totals,
    )
