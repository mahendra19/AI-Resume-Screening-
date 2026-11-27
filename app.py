# -*- coding: utf-8 -*-
"""
app.py
AI Resume Screening & Job Recommendation System
Flask + SQLite auth + session-based login + per-user analysis history.

Run with:
    python app.py

Then open http://127.0.0.1:5000 in your browser.
"""

import json
import os
import tempfile

from flask import (
    Flask, jsonify, redirect, render_template,
    request, url_for,
)
from flask_login import (
    LoginManager, current_user, login_required,
    login_user, logout_user
)

from models import db, User, Analysis
from pipeline import load_dataset, build_skill_vocabulary, _file_hash
from embeddings import build_job_embeddings, get_model
from analysis import parse_resume, match_jobs
from accuracy import evaluate_accuracy
from resume_reader import read_pdf
from sample_resumes import SAMPLE_RESUMES, DEFAULT_SAMPLE_ID

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH  = os.path.join(BASE_DIR, "data", "resume_data_for_ranking.csv")
CACHE_DIR = os.path.join(BASE_DIR, "cache")
DB_PATH   = os.path.join(BASE_DIR, "resumeai.db")

app = Flask(__name__, template_folder="templates", static_folder="static", static_url_path="/static")
app.config["SECRET_KEY"] = os.environ.get("RESUMEAI_SECRET", "resumeai-dev-secret-change-in-prod")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + DB_PATH
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = "auth_page"
login_manager.login_message = ""


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


with app.app_context():
    db.create_all()

print("=" * 60)
print("AI Resume Screening & Job Recommendation System")
print("=" * 60)

print("\n[1/4] Loading dataset...")
DF = load_dataset(CSV_PATH, cache_dir=CACHE_DIR)
print("    -> %d usable resume/job records" % len(DF))

print("\n[2/4] Loading Sentence-BERT model (first run downloads it)...")
get_model()

print("\n[3/4] Building / loading job embeddings (cached after first run)...")
FINGERPRINT    = _file_hash(CSV_PATH)
JOB_EMBEDDINGS = build_job_embeddings(DF["job_text"].tolist(), FINGERPRINT, cache_dir=CACHE_DIR)

print("\n[4/4] Building skill vocabulary...")
SKILL_VOCAB = build_skill_vocabulary(DF)
print("    -> %d distinct skills recognized" % len(SKILL_VOCAB))
print("\nReady. Starting server...\n")

# Cache for accuracy results (computed once on first request)
_ACCURACY_CACHE = None


@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("analyze_page"))
    return redirect(url_for("auth_page"))


@app.route("/auth")
def auth_page():
    if current_user.is_authenticated:
        return redirect(url_for("analyze_page"))
    return render_template("auth.html")


@app.route("/signup", methods=["POST"])
def signup():
    username = request.form.get("username", "").strip()
    email    = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm  = request.form.get("confirm_password", "")

    error = None
    if not username or not email or not password:
        error = "All fields are required."
    elif password != confirm:
        error = "Passwords do not match."
    elif len(password) < 6:
        error = "Password must be at least 6 characters."
    elif User.query.filter_by(email=email).first():
        error = "An account with that email already exists."
    elif User.query.filter_by(username=username).first():
        error = "That username is already taken."

    if error:
        return render_template("auth.html", signup_error=error, show_signup=True)

    user = User(username=username, email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    login_user(user, remember=True)
    return redirect(url_for("analyze_page"))


@app.route("/login", methods=["POST"])
def login():
    email    = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return render_template("auth.html", login_error="Invalid email or password.", show_signup=False)

    login_user(user, remember=True)
    next_page = request.args.get("next") or url_for("analyze_page")
    return redirect(next_page)


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth_page"))


@app.route("/analyze")
@login_required
def analyze_page():
    return render_template("analyze.html", user=current_user)


@app.route("/dashboard")
@login_required
def dashboard_page():
    return render_template("dashboard.html", user=current_user)


@app.route("/api/samples")
@login_required
def api_samples():
    return jsonify({
        "samples":   [{"id": s["id"], "label": s["label"]} for s in SAMPLE_RESUMES],
        "defaultId": DEFAULT_SAMPLE_ID,
    })


@app.route("/api/analyze", methods=["POST"])
@login_required
def api_analyze():
    resume_text = ""
    location    = ""
    top_k       = 8

    if request.content_type and "multipart/form-data" in request.content_type:
        location  = request.form.get("location", "")
        top_k     = int(request.form.get("top_k", 8))
        sample_id = request.form.get("sample_id")
        if sample_id:
            match = next((s for s in SAMPLE_RESUMES if s["id"] == sample_id), None)
            if not match:
                return jsonify({"error": "Unknown sample id: " + sample_id}), 400
            resume_text = match["text"]
        elif "file" in request.files and request.files["file"].filename:
            f = request.files["file"]
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                f.save(tmp.name)
                tmp_path = tmp.name
            try:
                resume_text = read_pdf(tmp_path)
            finally:
                os.unlink(tmp_path)
        else:
            resume_text = request.form.get("resume_text", "")
    else:
        payload     = request.get_json(silent=True) or {}
        resume_text = payload.get("resume_text", "")
        location    = payload.get("location", "")
        top_k       = int(payload.get("top_k", 8))
        sample_id   = payload.get("sample_id")
        if sample_id:
            match = next((s for s in SAMPLE_RESUMES if s["id"] == sample_id), None)
            if not match:
                return jsonify({"error": "Unknown sample id: " + sample_id}), 400
            resume_text = match["text"]

    resume_text = (resume_text or "").strip()
    if len(resume_text) < 30:
        return jsonify({"error": "Please provide at least a few sentences of resume text (or upload a valid PDF)."}), 400

    analysis = parse_resume(resume_text, SKILL_VOCAB)
    matches  = match_jobs(resume_text, analysis, DF, JOB_EMBEDDINGS, top_k=top_k, location=location)

    snippet   = resume_text[:280].replace("\n", " ")
    top_match = matches[0] if matches else None
    record    = Analysis(
        user_id          = current_user.id,
        resume_snippet   = snippet,
        overall_score    = analysis["overallScore"],
        skills_score     = analysis["skillsScore"],
        experience_score = analysis["experienceScore"],
        education_score  = analysis["educationScore"],
        top_job_title    = top_match["jobTitle"]   if top_match else None,
        top_job_score    = top_match["matchScore"] if top_match else None,
        full_result_json = json.dumps({"analysis": analysis, "matches": matches}),
    )
    db.session.add(record)
    db.session.commit()

    return jsonify({
        "analysis":   analysis,
        "matches":    matches,
        "analysisId": record.id,
    })


@app.route("/api/history")
@login_required
def api_history():
    records = Analysis.query.filter_by(user_id=current_user.id)\
                            .order_by(Analysis.created_at.desc())\
                            .limit(50).all()
    return jsonify([r.to_summary_dict() for r in records])


@app.route("/api/history/<int:analysis_id>")
@login_required
def api_history_item(analysis_id):
    record = Analysis.query.filter_by(id=analysis_id, user_id=current_user.id).first()
    if not record:
        return jsonify({"error": "Not found"}), 404
    return jsonify(record.to_full_dict())



@app.route("/api/model_info")
@login_required
def api_model_info():
    import os
    BASE_DIR_m = os.path.dirname(os.path.abspath(__file__))
    finetuned  = os.path.join(BASE_DIR_m, "models", "finetuned-resume-matcher")
    is_finetuned = os.path.isdir(finetuned)
    return jsonify({
        "modelName":   "fine-tuned (resume-matcher)" if is_finetuned else "all-MiniLM-L6-v2",
        "isFinetuned": is_finetuned,
        "skillsCount": len(SKILL_VOCAB),
        "jobsCount":   len(DF),
    })


@app.route("/api/accuracy")
@login_required
def api_accuracy():
    """Run (or return cached) hold-out accuracy evaluation."""
    global _ACCURACY_CACHE
    if _ACCURACY_CACHE is not None:
        return jsonify(_ACCURACY_CACHE)

    n_samples = int(request.args.get("n", 300))
    k         = int(request.args.get("k", 5))

    from embeddings import embed_text
    metrics = evaluate_accuracy(
        df           = DF,
        job_embeddings = JOB_EMBEDDINGS,
        embed_fn     = embed_text,
        n_samples    = n_samples,
        k            = k,
    )
    _ACCURACY_CACHE = metrics
    return jsonify(metrics)
if __name__ == "__main__":
    app.run(debug=False, port=5000)