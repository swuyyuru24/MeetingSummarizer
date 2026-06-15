import os
import uuid

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from sqlalchemy import or_, select
from werkzeug.utils import secure_filename

from app.config import settings
from app.database import session_scope
from app.forms import AskForm, AudioForm, TranscriptForm
from app.models import ActionItem, Meeting
from app.services.agent import answer_question
from app.tasks import enqueue

bp = Blueprint("main", __name__)

ACTIVE_STATUSES = {"queued", "transcribing", "extracting"}


@bp.route("/")
def index():
    return redirect(url_for("main.notebook"))


@bp.route("/notebook")
def notebook():
    """The Fireflies-style notebook: every meeting, newest first."""
    with session_scope() as db:
        meetings = db.scalars(
            select(Meeting).order_by(Meeting.created_at.desc())
        ).all()
        return render_template("notebook.html", meetings=meetings)


@bp.route("/upload", methods=["GET", "POST"])
def upload():
    transcript_form = TranscriptForm(prefix="t")
    audio_form = AudioForm(prefix="a")

    if request.method == "POST":
        which = request.form.get("form_type")

        if which == "transcript" and transcript_form.validate_on_submit():
            meeting_id = _create_meeting(
                title=transcript_form.title.data,
                raw_transcript=transcript_form.transcript.data,
            )
            enqueue(meeting_id)
            flash("Transcript uploaded — generating notes…", "success")
            return redirect(url_for("main.meeting_detail", meeting_id=meeting_id))

        if which == "audio" and audio_form.validate_on_submit():
            audio_path = _save_audio(audio_form.audio.data)
            meeting_id = _create_meeting(title=audio_form.title.data)
            enqueue(meeting_id, audio_path)
            flash("Audio uploaded — transcribing and generating notes…", "success")
            return redirect(url_for("main.meeting_detail", meeting_id=meeting_id))

    return render_template(
        "upload.html", transcript_form=transcript_form, audio_form=audio_form
    )


@bp.route("/meetings/<int:meeting_id>")
def meeting_detail(meeting_id: int):
    ask_form = AskForm()
    with session_scope() as db:
        meeting = db.get(Meeting, meeting_id)
        if meeting is None:
            flash("Meeting not found.", "error")
            return redirect(url_for("main.notebook"))
        is_active = meeting.status in ACTIVE_STATUSES
        return render_template(
            "meeting_detail.html",
            meeting=meeting,
            is_active=is_active,
            ask_form=ask_form,
            answer=None,
            question=None,
        )


@bp.route("/meetings/<int:meeting_id>/ask", methods=["POST"])
def ask(meeting_id: int):
    """AskFred-style Q&A over a single meeting's transcript."""
    ask_form = AskForm()
    with session_scope() as db:
        meeting = db.get(Meeting, meeting_id)
        if meeting is None:
            flash("Meeting not found.", "error")
            return redirect(url_for("main.notebook"))

        answer = None
        question = None
        if ask_form.validate_on_submit():
            question = ask_form.question.data
            try:
                answer = answer_question(
                    meeting.raw_transcript, meeting.summary, question
                )
            except Exception as exc:  # noqa: BLE001
                flash(f"Couldn't answer that: {exc}", "error")

        return render_template(
            "meeting_detail.html",
            meeting=meeting,
            is_active=meeting.status in ACTIVE_STATUSES,
            ask_form=ask_form,
            answer=answer,
            question=question,
        )


@bp.route("/meetings/<int:meeting_id>/delete", methods=["POST"])
def delete_meeting(meeting_id: int):
    with session_scope() as db:
        meeting = db.get(Meeting, meeting_id)
        if meeting is not None:
            db.delete(meeting)
            flash("Meeting deleted.", "success")
    return redirect(url_for("main.notebook"))


@bp.route("/action-items/<int:item_id>/toggle", methods=["POST"])
def toggle_action_item(item_id: int):
    with session_scope() as db:
        item = db.get(ActionItem, item_id)
        if item is None:
            flash("Action item not found.", "error")
            return redirect(url_for("main.notebook"))
        item.status = "done" if item.status != "done" else "pending"
        meeting_id = item.meeting_id
    return redirect(url_for("main.meeting_detail", meeting_id=meeting_id))


@bp.route("/search")
def search():
    q = (request.args.get("q") or "").strip()
    results = []
    if q:
        like = f"%{q}%"
        with session_scope() as db:
            results = db.scalars(
                select(Meeting)
                .where(
                    or_(
                        Meeting.title.ilike(like),
                        Meeting.summary.ilike(like),
                        Meeting.raw_transcript.ilike(like),
                    )
                )
                .order_by(Meeting.created_at.desc())
            ).all()
            return render_template("search.html", q=q, results=results)
    return render_template("search.html", q=q, results=results)


# --- helpers ---------------------------------------------------------------


def _create_meeting(title: str | None, raw_transcript: str | None = None) -> int:
    with session_scope() as db:
        meeting = Meeting(
            title=(title or "").strip() or "Untitled meeting",
            raw_transcript=raw_transcript,
            status="queued",
        )
        db.add(meeting)
        db.flush()
        return meeting.id


def _save_audio(file_storage) -> str:
    os.makedirs(settings.upload_dir, exist_ok=True)
    original = secure_filename(file_storage.filename or "audio")
    ext = original.rsplit(".", 1)[-1] if "." in original else "bin"
    path = os.path.join(settings.upload_dir, f"{uuid.uuid4().hex}.{ext}")
    file_storage.save(path)
    return path
