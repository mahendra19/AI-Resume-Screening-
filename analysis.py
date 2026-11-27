"""
analysis.py
Full resume analysis + job matching. Combines:
  - real semantic similarity (Sentence-BERT) against actual job postings
  - skill-by-skill overlap (matched / missing) against each job's real
    required skills
  - experience-years and education-level heuristics (ported from the
    reference JSX demo) for the three score bars

Output shape mirrors what the reference UI (resume-ai-demo.jsx) expects,
so the frontend can render it the same way — but every number here
comes from the real dataset + real model instead of 10 hardcoded jobs.
"""

import numpy as np

from pipeline import detect_skills_in_text
from embeddings import embed_text
from extract_signals import (
    extract_education, extract_experience_years, parse_min_experience_requirement,
    experience_score, education_score,
)
from job_links import get_job_links

SEMANTIC_WEIGHT = 0.45
SKILL_WEIGHT = 0.35
EXPERIENCE_WEIGHT = 0.20


def _grade(score):
    if score >= 80:
        return "Excellent match", "#34d399"
    if score >= 60:
        return "Good match", "#60a5fa"
    if score >= 40:
        return "Fair match", "#fbbf24"
    return "Stretch match", "#fb7185"


def parse_resume(resume_text, skill_vocab):
    """Top-level resume analysis: scores + summary + suggestions."""
    skills = detect_skills_in_text(resume_text, skill_vocab)
    experience_years = extract_experience_years(resume_text)
    education = extract_education(resume_text)

    skills_score = min(100, round(len(skills) / 15 * 100))
    exp_score = experience_score(experience_years)
    edu_score = education_score(education)
    overall_score = round(skills_score * 0.5 + exp_score * 0.3 + edu_score * 0.2)

    summary_parts = [f"Detected {len(skills)} technical skill{'s' if len(skills) != 1 else ''}."]
    if experience_years > 0:
        summary_parts.append(f"Approximately {experience_years} year{'s' if experience_years != 1 else ''} of experience.")
    else:
        summary_parts.append("Experience level appears to be entry-level.")
    if education != "Not specified":
        summary_parts.append(f"Highest education: {education}.")
    summary = " ".join(summary_parts)

    suggestions = []
    if len(skills) < 8:
        suggestions.append("Add more specific technical skills to your resume — aim for at least 8-10 relevant skills.")
    else:
        suggestions.append("Great skill coverage! Consider adding proficiency levels (e.g., Expert, Intermediate) for key skills.")
    if experience_years == 0:
        suggestions.append("Explicitly state your years of experience or include date ranges for each role.")
    if education == "Not specified":
        suggestions.append("Include your education details — degree, institution, and graduation year.")
    suggestions.append('Use action verbs and quantify achievements (e.g., "Improved performance by 40%").')
    if 0 < experience_years < 3:
        suggestions.append("Highlight projects, internships, or coursework to compensate for limited experience.")
    if experience_years >= 5:
        suggestions.append("Emphasize leadership, mentoring, and impact at a system/organizational level.")

    return {
        "skills": skills,
        "experienceYears": experience_years,
        "education": education,
        "overallScore": overall_score,
        "skillsScore": skills_score,
        "experienceScore": exp_score,
        "educationScore": edu_score,
        "summary": summary,
        "suggestions": suggestions,
    }


def match_jobs(resume_text, resume_analysis, df, job_embeddings, top_k=8, location=""):
    """Rank real job postings against the resume, combining semantic
    similarity + skill overlap + experience fit."""
    resume_embedding = embed_text(resume_text)
    semantic_scores = np.dot(job_embeddings, resume_embedding)

    resume_skills_lower = {s.lower() for s in resume_analysis["skills"]}
    experience_years = resume_analysis["experienceYears"]

    results = df.copy()
    results["semantic_score"] = semantic_scores
    results = results.sort_values("semantic_score", ascending=False)
    results = results.drop_duplicates("job_position_name")
    results = results.head(top_k * 4)  # widen pool before final re-rank

    matches = []
    for _, row in results.iterrows():
        required_skills = row["job_skills_list"]
        matched, missing = [], []
        for skill in required_skills:
            if skill.strip().lower() in resume_skills_lower:
                matched.append(skill)
            else:
                missing.append(skill)
        skill_ratio = (len(matched) / len(required_skills)) if required_skills else 1.0
        skills_score_pct = round(skill_ratio * 100)

        min_exp = parse_min_experience_requirement(row.get("experiencere_requirement", ""))
        if min_exp is None:
            exp_score_pct = 100
        elif experience_years >= min_exp:
            exp_score_pct = 100
        else:
            gap = min_exp - experience_years
            exp_score_pct = max(0, 100 - gap * 20)

        match_score = round(
            SEMANTIC_WEIGHT * row["semantic_score"] * 100
            + SKILL_WEIGHT * skills_score_pct
            + EXPERIENCE_WEIGHT * exp_score_pct
        )
        match_score = max(0, min(100, match_score))

        reasons = []
        if required_skills:
            sample = ", ".join(matched[:4]) + ("..." if len(matched) > 4 else "")
            reasons.append(f"You match {len(matched)} of {len(required_skills)} required skills" + (f" ({sample})." if matched else "."))
        if min_exp is not None:
            if experience_years >= min_exp:
                reasons.append(f"Your {experience_years} years of experience meets the {min_exp}-year requirement.")
            else:
                reasons.append(f"This role asks for {min_exp}+ years; you have {experience_years}.")
        if missing:
            reasons.append(f"Consider developing: {', '.join(missing[:3])}.")
        if not reasons:
            reasons.append("This posting didn't list specific required skills — ranked by overall resume-to-role text similarity.")

        grade_label, grade_color = _grade(match_score)

        matches.append({
            "jobTitle": row["job_position_name"],
            "educationRequirement": row.get("educationaL_requirements", "") or "Not specified",
            "experienceRequirement": row.get("experiencere_requirement", "") or "Not specified",
            "matchScore": match_score,
            "semanticScore": round(float(row["semantic_score"]) * 100),
            "skillsScore": skills_score_pct,
            "matchedSkills": matched,
            "missingSkills": missing,
            "reasons": reasons,
            "gradeLabel": grade_label,
            "gradeColor": grade_color,
            "links": get_job_links(row["job_position_name"], location),
        })

    matches.sort(key=lambda m: m["matchScore"], reverse=True)
    return matches[:top_k]
