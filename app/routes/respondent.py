from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.decorators import role_required
from app.models import Attempt

bp = Blueprint("respondent", __name__, url_prefix="/my")


@bp.route("/results")
@role_required("respondent")
def dashboard():
    if current_user.respondent is None:
        return redirect(url_for("auth.profile"))
    attempts = (
        Attempt.query.filter_by(respondent_id=current_user.respondent.id)
        .order_by(Attempt.started_at.desc())
        .all()
    )
    return render_template("respondent/dashboard.html", attempts=attempts)
