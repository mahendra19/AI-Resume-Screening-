# AI Resume Screening & Job Recommendation — ResumeAI UI

A dark, polished single-page UI (score rings, skill pills, job-match
cards — matching the reference `resume-ai-demo.jsx` design) backed by
a real Flask API that runs the actual dataset + Sentence-BERT model,
instead of the reference demo's 10 hardcoded sample jobs.

## What's real vs. what's styled

- **Real:** the dataset (9,500+ resume/job records), the Sentence-BERT
  semantic matching, the skill-overlap matched/missing lists, the
  experience/education heuristics, and the direct job-search links.
- **Styled after the reference demo:** the hero → input → loading →
  results flow, the score ring, the score bars, the skill pills, and
  the job-match cards.

## Project structure

```
.
├── app.py                # Flask entry point — run this
├── pipeline.py             # CSV loading / cleaning / skill parsing
├── embeddings.py            # Sentence-BERT loading + cached job embeddings
├── analysis.py               # Scoring: semantic + skill overlap + experience/education
├── extract_signals.py         # Experience-years / education-level heuristics
├── job_links.py                # Direct job-search links
├── resume_reader.py             # PDF text extraction
├── sample_resumes.py             # Built-in sample resumes
├── static/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── data/
│   └── resume_data_for_ranking.csv
├── cache/                  # Auto-created: cached embeddings (safe to delete)
└── requirements.txt
```

## Setup (VS Code)

1. Open this folder in VS Code.
2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS / Linux:
   source .venv/bin/activate
   ```

3. Select `.venv` as the interpreter (`Ctrl+Shift+P` → *Python: Select Interpreter*).
4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Run the app:

   ```bash
   python app.py
   ```

6. Open **http://127.0.0.1:5000** in your browser.

**First run** downloads the `all-MiniLM-L6-v2` model (~90MB) and builds
embeddings for the dataset — this can take a minute or two. Every run
after that starts almost instantly thanks to the `cache/` folder.

## Using the app

1. Click **Try it now**.
2. Choose **Paste text** or **Upload PDF**. In paste mode you can also
   pick a built-in sample and click **Load sample into box**.
3. (Optional) set a preferred location — it's added to the job-search links.
4. Click **🚀 Analyze resume**.
5. You'll see: an overall score ring, Skills/Experience/Education bars,
   a plain-language summary, detected skills, resume suggestions, and
   a grid of job-match cards — each with a match score, matched vs.
   missing skills, why it matched, and direct **Apply** links (Google
   Jobs, LinkedIn, Indeed, Glassdoor, Naukri).

## Notes / things you can tune

- `analysis.py` → `SEMANTIC_WEIGHT` / `SKILL_WEIGHT` / `EXPERIENCE_WEIGHT`
  control how the overall job-match score is composed (currently 45/35/20).
- `sample_resumes.py` → add/edit the built-in sample resumes.
- Delete the `cache/` folder any time to force a clean rebuild (e.g.
  after editing the CSV).
- To use a different port, change `app.run(debug=False, port=5000)` at
  the bottom of `app.py`.
