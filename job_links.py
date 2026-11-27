"""
job_links.py
Builds direct, ready-to-click job search links for a job title on the
major job boards. No API key required — these are direct search-result
URLs on each platform.
"""

from urllib.parse import quote


def get_job_links(job_title, location=""):
    q = quote(job_title.strip())
    loc = quote(location.strip()) if location else ""

    links = {
        "🔍 Google Jobs": f"https://www.google.com/search?q={q}+jobs" + (f"+in+{loc}" if loc else ""),
        "💼 LinkedIn": f"https://www.linkedin.com/jobs/search/?keywords={q}" + (f"&location={loc}" if loc else ""),
        "🟦 Indeed": f"https://www.indeed.com/jobs?q={q}" + (f"&l={loc}" if loc else ""),
        "🏢 Glassdoor": f"https://www.glassdoor.com/Job/jobs.htm?sc.keyword={q}",
        "🇮🇳 Naukri": f"https://www.naukri.com/{q.replace('%20', '-')}-jobs" + (f"-in-{loc.replace('%20', '-')}" if loc else ""),
    }
    return links
