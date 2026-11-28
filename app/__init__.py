import click
from flask import Flask
from dotenv import load_dotenv

from config import Config
from app.extensions import db, login_manager, mail, csrf
from app.models import User

load_dotenv()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.routes import auth, test, respondent, psychologist

    app.register_blueprint(auth.bp)
    app.register_blueprint(test.bp)
    app.register_blueprint(respondent.bp)
    app.register_blueprint(psychologist.bp)

    @app.route("/")
    def index():
        from flask import render_template
        return render_template("index.html")

    @app.template_filter("datefmt")
    def datefmt(value):
        if value is None:
            return "—"
        return value.strftime("%d.%m.%Y %H:%M")

    @app.cli.command("create-psychologist")
    @click.argument("email")
    @click.argument("password")
    def create_psychologist(email, password):
        """Создать пользователя с ролью psychologist."""
        if User.query.filter_by(email=email).first():
            click.echo(f"Пользователь {email} уже существует.")
            return
        user = User(email=email, role="psychologist")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Психолог {email} создан.")

    with app.app_context():
        db.create_all()

    return app
