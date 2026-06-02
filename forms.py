# forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Length, EqualTo, ValidationError
from models_orm import User

class SignupForm(FlaskForm):
    username = StringField('ユーザー名', 
                          validators=[DataRequired(), Length(min=3, max=80)])
    password = PasswordField('パスワード', 
                            validators=[DataRequired(), Length(min=6)])
    password_confirm = PasswordField('パスワード（確認）', 
                                    validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('登録')
    
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('このユーザー名は既に使用されています。')

class LoginForm(FlaskForm):
    username = StringField('ユーザー名', 
                          validators=[DataRequired()])
    password = PasswordField('パスワード', 
                            validators=[DataRequired()])
    submit = SubmitField('ログイン')
