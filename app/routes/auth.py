from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.forms import LoginForm, RegisterForm, RespondentProfileForm
from app.models import Respondent, User

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash("Пользователь с таким email уже зарегистрирован.", "error")
            return render_template("auth/register.html", form=form)

        user = User(email=form.email.data, role="respondent")
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()

        respondent = Respondent(
            user_id=user.id,
            full_name=form.full_name.data.strip(),
            school_class=form.school_class.data or None,
            age=form.age.data,
            gender=form.gender.data or None,
            consent=bool(form.consent.data),
        )
        db.session.add(respondent)
        db.session.commit()
        flash("Регистрация успешна. Войдите в аккаунт.")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user is None or not user.check_password(form.password.data):
            flash("Неверный email или пароль.", "error")
            return render_template("auth/login.html", form=form)
        login_user(user)
        next_page = request.args.get("next")
        return redirect(next_page or url_for("index"))
    return render_template("auth/login.html", form=form)


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Вы вышли из аккаунта.")
    return redirect(url_for("index"))


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    respondent = current_user.respondent
    if respondent is None:
        flash("Профиль респондента не найден.", "error")
        return redirect(url_for("index"))
    form = RespondentProfileForm(obj=respondent)
    if form.validate_on_submit():
        form.populate_obj(respondent)
        db.session.commit()
        flash("Профиль обновлён.")
        return redirect(url_for("respondent.dashboard"))
    return render_template("auth/profile.html", form=form)
