from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField, FileRequired
from wtforms import StringField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional

AUDIO_EXTENSIONS = ["mp3", "mp4", "m4a", "wav", "webm", "mpga", "mpeg", "ogg"]


class TranscriptForm(FlaskForm):
    title = StringField("Title", validators=[Optional(), Length(max=512)])
    transcript = TextAreaField(
        "Transcript", validators=[DataRequired(), Length(min=20)]
    )


class AudioForm(FlaskForm):
    title = StringField("Title", validators=[Optional(), Length(max=512)])
    audio = FileField(
        "Audio file",
        validators=[
            FileRequired(),
            FileAllowed(AUDIO_EXTENSIONS, "Audio files only."),
        ],
    )


class AskForm(FlaskForm):
    question = StringField("Question", validators=[DataRequired(), Length(max=500)])
