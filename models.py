# -*- coding: utf-8 -*-
"""
models.py
SQLAlchemy models for User accounts and saved Analysis history.
"""

import json
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    analyses = db.relationship("Analysis", backref="user", lazy=True, order_by="Analysis.created_at.desc()")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return "<User %s>" % self.username


class Analysis(db.Model):
    __tablename__ = "analyses"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    resume_snippet = db.Column(db.String(300), nullable=False)
    overall_score = db.Column(db.Integer, nullable=False)
    skills_score = db.Column(db.Integer, nullable=False)
    experience_score = db.Column(db.Integer, nullable=False)
    education_score = db.Column(db.Integer, nullable=False)
    top_job_title = db.Column(db.String(200), nullable=True)
    top_job_score = db.Column(db.Integer, nullable=True)
    full_result_json = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_summary_dict(self):
        return {
            "id": self.id,
            "resumeSnippet": self.resume_snippet,
            "overallScore": self.overall_score,
            "skillsScore": self.skills_score,
            "experienceScore": self.experience_score,
            "educationScore": self.education_score,
            "topJobTitle": self.top_job_title,
            "topJobScore": self.top_job_score,
            "createdAt": self.created_at.strftime("%Y-%m-%d %H:%M"),
        }

    def to_full_dict(self):
        summary = self.to_summary_dict()
        try:
            summary["result"] = json.loads(self.full_result_json)
        except (ValueError, TypeError):
            summary["result"] = {}
        return summary