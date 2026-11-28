from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, IntegerField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange


class RegisterForm(FlaskForm):
    full_name = StringField("ФИО", validators=[
        DataRequired(message="Укажите ФИО"),
        Length(max=200, message="ФИО слишком длинное"),
    ])
    school_class = StringField("Класс", validators=[
        Length(max=20, message="Слишком длинное значение"),
    ])
    age = IntegerField("Возраст", validators=[
        NumberRange(min=6, max=99, message="Возраст должен быть от 6 до 99"),
    ])
    gender = SelectField("Пол", choices=[("", "—"), ("male", "Мужской"), ("female", "Женский")])
    email = StringField("Email", validators=[
        DataRequired(message="Укажите email"),
        Email(message="Некорректный email"),
    ])
    password = PasswordField("Пароль", validators=[
        DataRequired(message="Укажите пароль"),
        Length(min=6, message="Пароль должен быть не короче 6 символов"),
    ])
    password2 = PasswordField("Повторите пароль", validators=[
        DataRequired(message="Повторите пароль"),
        EqualTo("password", message="Пароли не совпадают"),
    ])
    consent = BooleanField("Согласие на обработку персональных данных", validators=[
        DataRequired(message="Необходимо дать согласие на обработку данных"),
    ])


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[
        DataRequired(message="Укажите email"),
        Email(message="Некорректный email"),
    ])
    password = PasswordField("Пароль", validators=[
        DataRequired(message="Укажите пароль"),
    ])


class RespondentProfileForm(FlaskForm):
    full_name = StringField("ФИО", validators=[
        DataRequired(message="Укажите ФИО"),
        Length(max=200, message="ФИО слишком длинное"),
    ])
    school_class = StringField("Класс", validators=[
        Length(max=20, message="Слишком длинное значение"),
    ])
    age = IntegerField("Возраст", validators=[
        NumberRange(min=6, max=99, message="Возраст должен быть от 6 до 99"),
    ])
    gender = SelectField("Пол", choices=[("", "—"), ("male", "Мужской"), ("female", "Женский")])
