"""
extract_signals.py
Experience-years and education-level detection, ported from the same
heuristics used in the reference ResumeAI JSX demo (resumeParser.ts),
so this app's scoring behaves the same way.
"""

import re
from datetime import datetime

EDUCATION_PATTERNS = [
    (re.compile(r"ph\.?\s*d\.?|doctorate|doctoral", re.I), "PhD"),
    (re.compile(
        r"master(?:'s)?\s*(?:of\s*(?:science|arts|engineering|business))?\s*(?:degree)?"
        r"|m\.?s\.?c\.?|m\.?a\.?|m\.?b\.?a\.?|m\.?e\.?ng\.?", re.I
    ), "Master\u2019s Degree"),
    (re.compile(
        r"bachelor(?:'s)?\s*(?:of\s*(?:science|arts|engineering|technology))?\s*(?:degree)?"
        r"|b\.?s\.?c\.?|b\.?a\.?|b\.?tech\.?|b\.?e\.?ng\.?", re.I
    ), "Bachelor\u2019s Degree"),
    (re.compile(r"associate(?:'s)?\s*(?:degree)?|a\.?s\.?|a\.?a\.?", re.I), "Associate Degree"),
    (re.compile(r"diploma|certificate", re.I), "Diploma / Certificate"),
    (re.compile(r"high school|secondary school|h\.?s\.?c\.?", re.I), "High School"),
]

SENIORITY_PATTERNS = [
    (re.compile(r"\b(intern|internship|trainee)\b", re.I), 0),
    (re.compile(r"\b(junior|entry[\s-]level|graduate|fresh(?:er)?)\b", re.I), 1),
    (re.compile(r"\b(mid(?:dle)?[\s-]level|intermediate)\b", re.I), 3),
    (re.compile(r"\b(senior|sr\.?|lead|principal|staff)\b", re.I), 6),
    (re.compile(r"\b(architect|head of|director|vp|vice president|cto|chief)\b", re.I), 8),
]

_YEAR_PATTERNS = [
    re.compile(r"(\d+)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|exp|professional)", re.I),
    re.compile(r"(?:experience|exp)\s+(?:of\s+)?(\d+)\+?\s*(?:years?|yrs?)", re.I),
    re.compile(r"(\d+)\+?\s*(?:years?|yrs?)\s+(?:in|as)", re.I),
    re.compile(r"over\s+(\d+)\+?\s*(?:years?|yrs?)", re.I),
    re.compile(r"(\d+)\s*years?\s*experience", re.I),
    re.compile(
        r"(\d+)\s*years?\s*in\s+(?:the\s+)?(?:industry|software|IT|data|web|frontend|backend|"
        r"development|design|marketing|product|cloud|devops|security|analytics|research|engineering)",
        re.I,
    ),
    re.compile(r"(\d+)\+?\s*(?:years?|yrs?)", re.I),
]

_DATE_RANGE_PATTERN = re.compile(r"(20\d{2})\s*[-\u2013\u2014/]+\s*(20\d{2}|present|current|now)", re.I)


def extract_education(text):
    for pattern, label in EDUCATION_PATTERNS:
        if pattern.search(text):
            return label
    return "Not specified"


def extract_experience_years(text):
    max_years = 0
    for pattern in _YEAR_PATTERNS:
        match = pattern.search(text)
        if match:
            try:
                years = int(match.group(1))
            except (ValueError, IndexError):
                continue
            if 0 <= years <= 50:
                max_years = max(max_years, years)

    for match in _DATE_RANGE_PATTERN.finditer(text):
        start_str, end_str = match.group(1), match.group(2)
        try:
            start = int(start_str)
        except ValueError:
            continue
        if re.match(r"present|current|now", end_str, re.I):
            end = datetime.now().year
        else:
            try:
                end = int(end_str)
            except ValueError:
                continue
        if end >= start:
            max_years = max(max_years, end - start)

    if max_years == 0:
        for pattern, years in SENIORITY_PATTERNS:
            if pattern.search(text):
                max_years = max(max_years, years)
                break

    return max_years


def parse_min_experience_requirement(text):
    """Best-effort parse of a job's free-text experience requirement
    (e.g. 'At least 1 year', '3-5 years', 'Entry level') into an int
    number of years. Returns None if nothing numeric is found."""
    if not text:
        return None
    match = re.search(r"(\d+)", text)
    if match:
        try:
            return int(match.group(1))
        except ValueError:
            return None
    if re.search(r"entry|fresher|no experience", text, re.I):
        return 0
    return None


EDUCATION_SCORE_MAP = {
    "PhD": 100,
    "Master\u2019s Degree": 90,
    "Bachelor\u2019s Degree": 75,
    "Associate Degree": 55,
    "Diploma / Certificate": 40,
    "High School": 25,
    "Not specified": 30,
}


def experience_score(years):
    if years >= 8:
        return 100
    if years >= 5:
        return 85
    if years >= 3:
        return 70
    if years >= 1:
        return 50
    return 25


def education_score(label):
    return EDUCATION_SCORE_MAP.get(label, 30)
