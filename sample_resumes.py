"""
sample_resumes.py
Built-in sample resumes so the app is useful immediately, without
requiring a PDF upload first.
"""

SAMPLE_RESUMES = [
    {
        "id": "frontend",
        "label": "Senior Frontend Developer",
        "text": """Senior Frontend Developer with 5 years of experience building scalable web applications.

Skills: React, TypeScript, JavaScript, Node.js, CSS, HTML, Tailwind CSS, GraphQL, Git, Docker, AWS, Jest

Experience:
Senior Frontend Developer, PixelWorks Inc. — 2019 - Present
- Led a team building a design system used across 12 products
- Migrated legacy jQuery codebase to React + TypeScript

Frontend Developer, Loop Studio — 2017 - 2019
- Built responsive marketing sites and internal dashboards

Education: Bachelor's Degree in Computer Science, State University""",
    },
    {
        "id": "ml_engineer",
        "label": "Machine Learning Engineer",
        "text": """Machine Learning Engineer with 3 years of experience in Python,
machine learning, deep learning, NLP, SQL, TensorFlow and PyTorch.
Skilled in data analysis, model deployment, and building end-to-end
machine learning applications. Familiar with cloud platforms (AWS,
Azure) and MLOps practices.

Education: Bachelor's Degree in Computer Science
Skills: Python, Machine Learning, Deep Learning, NLP, SQL, TensorFlow,
PyTorch, Data Analysis, AWS, Docker, Git""",
    },
    {
        "id": "data_analyst",
        "label": "Data Analyst",
        "text": """Data Analyst with 2 years of experience building dashboards, running
statistical analysis, and communicating insights to stakeholders.
Proficient in SQL, Excel, Python (pandas, numpy), and Power BI/Tableau
for data visualization.

Education: Bachelor's Degree in Statistics
Skills: SQL, Python, Pandas, Excel, Power BI, Tableau, Data Visualization,
Statistics, A/B Testing""",
    },
    {
        "id": "fresher",
        "label": "Data Science Fresher",
        "text": """Fresher looking to join as a data analyst / junior data scientist.
Experienced (through academic projects) in building data dashboards,
predictive models, and evaluation pipelines.

Education: Bachelor's Degree in Computer Science
Skills: Data Analysis, Data Analytics, Business Analysis, R, Python,
Machine Learning, SQL, Excel""",
    },
]

DEFAULT_SAMPLE_ID = "frontend"
