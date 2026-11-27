"""
pipeline.py
Loads the resume/job dataset, cleans it, builds the text used for
semantic matching, and builds a skill vocabulary used for the
skill-gap analysis.
"""

import ast
import os
import hashlib

import numpy as np
import pandas as pd

RESUME_COLUMNS = [
    "career_objective", "skills",
    "educational_institution_name", "degree_names",
    "major_field_of_studies", "professional_company_names",
    "positions", "responsibilities",
]

JOB_COLUMNS = [
    "job_position_name", "educationaL_requirements",
    "experiencere_requirement", "responsibilities.1",
    "skills_required",
]


def _clean_text(value):
    """Turn a raw CSV cell (often a stringified Python list) into plain text."""
    if pd.isna(value):
        return ""
    value = str(value).strip()
    if value.lower() in ("nan", "none", "null", "n/a", "na", ""):
        return ""
    try:
        parsed = ast.literal_eval(value)
        if isinstance(parsed, list):
            return " ".join(str(x) for x in parsed)
        return str(parsed)
    except (ValueError, SyntaxError):
        return value


def _parse_skill_list(value):
    """Parse a raw skills_required / skills cell into a clean list of
    individual skills, keeping them separate (unlike _clean_text, which
    flattens everything into one string)."""
    if pd.isna(value):
        return []
    value = str(value).strip()
    if value.lower() in ("nan", "none", "null", "n/a", "na", ""):
        return []
    items = None
    try:
        parsed = ast.literal_eval(value)
        if isinstance(parsed, list):
            items = parsed
    except (ValueError, SyntaxError):
        pass
    if items is None:
        # fall back to splitting on common separators
        for sep in [",", ";", "\n", "|"]:
            if sep in value:
                items = value.split(sep)
                break
        if items is None:
            items = [value]
    cleaned = []
    for item in items:
        item = str(item).strip().strip("[]'\"")
        if item and item.lower() not in ("nan", "none", "n/a"):
            cleaned.append(item)
    return cleaned


def _combine_columns(row, columns):
    text = []
    for col in columns:
        if col in row.index:
            value = str(row[col]).strip()
            if value:
                text.append(value)
    return " ".join(text)


def _file_hash(path):
    """Cheap fingerprint of the CSV so we know when to rebuild the cache."""
    h = hashlib.md5()
    h.update(str(os.path.getmtime(path)).encode())
    h.update(str(os.path.getsize(path)).encode())
    return h.hexdigest()[:12]


def load_dataset(csv_path, cache_dir="cache"):
    """Load + clean the dataset. Returns a DataFrame with resume_text,
    job_text and job_skills_list columns. Cached to disk so repeat runs
    are instant."""
    os.makedirs(cache_dir, exist_ok=True)
    fingerprint = _file_hash(csv_path)
    cache_path = os.path.join(cache_dir, f"dataset_{fingerprint}.pkl")

    if os.path.exists(cache_path):
        return pd.read_pickle(cache_path)

    df = pd.read_csv(csv_path)

    # keep raw copies of the skills columns before they get flattened by
    # _clean_text, so we can do proper skill-by-skill matching later
    raw_job_skills = df["skills_required"].copy() if "skills_required" in df.columns else pd.Series([""] * len(df))
    raw_resume_skills = df["skills"].copy() if "skills" in df.columns else pd.Series([""] * len(df))

    for col in df.columns:
        df[col] = df[col].apply(_clean_text)

    df["resume_text"] = df.apply(lambda row: _combine_columns(row, RESUME_COLUMNS), axis=1)
    df["job_text"] = df.apply(lambda row: _combine_columns(row, JOB_COLUMNS), axis=1)
    df["job_skills_list"] = raw_job_skills.apply(_parse_skill_list)
    df["resume_skills_list"] = raw_resume_skills.apply(_parse_skill_list)

    df = df[
        (df["resume_text"].str.len() > 20) & (df["job_text"].str.len() > 20)
    ].reset_index(drop=True)

    df.to_pickle(cache_path)
    return df


def build_skill_vocabulary(df, min_count=3, max_words=4, max_chars=40, min_chars=3):
    """A global list of distinct, plausible skill terms drawn from both
    the job postings' required-skills field and the resumes' own
    skills field. Used to detect which skills appear in a candidate's
    resume text. Long, sentence-like entries (parsing artifacts) are
    filtered out by word/char length."""
    counts = {}
    for col in ("job_skills_list", "resume_skills_list"):
        if col not in df.columns:
            continue
        for skills in df[col]:
            for s in skills:
                key = s.strip().lower().rstrip(".")
                if len(key) < min_chars or len(key) > max_chars:
                    continue
                if len(key.split()) > max_words:
                    continue
                counts[key] = counts.get(key, 0) + 1
    vocab = sorted([s for s, c in counts.items() if c >= min_count], key=lambda x: -counts[x])
    return vocab


def detect_skills_in_text(text, vocabulary):
    """Return the subset of `vocabulary` skills that appear in `text`,
    matched on word boundaries so short skills (e.g. "ma", "ar") don't
    falsely match inside longer words (e.g. "machine")."""
    import re

    text_lower = text.lower()
    found = []
    for skill in vocabulary:
        # skills containing punctuation (c++, c#, .net) can't use \b
        # cleanly on both sides, so fall back to a plain substring check
        if any(c in skill for c in "+#."):
            if skill in text_lower:
                found.append(skill)
            continue
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, text_lower):
            found.append(skill)
    return found
