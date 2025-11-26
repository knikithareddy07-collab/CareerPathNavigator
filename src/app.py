!pip -q install gradio==4.44.0 scikit-learn==1.5.1 spacy==3.7.5 rapidfuzz==3.9.7
!python -m spacy download en_core_web_sm > /dev/null

import re, json, difflib
from typing import List, Dict, Tuple
from ipywidgets import VBox, HBox, Dropdown, Textarea, Button, HTML, Layout

# ---------------- Seed Data ----------------
ROLE_SKILL_MAP: Dict[str, List[str]] = {
    "Data Scientist": [
        "python","statistics","machine learning","pandas","numpy","scikit-learn",
        "sql","data visualization","matplotlib","tensorflow","pytorch","nlp",
        "feature engineering","model evaluation","git","docker","linux"
    ],
    "Backend Engineer (Java)": [
        "java","spring boot","spring","rest apis","microservices","kafka","redis",
        "postgresql","mysql","mongodb","sql","docker","kubernetes","aws","git",
        "testing","junit","oauth2","jwt","hibernate","jpa"
    ],
    "Backend Engineer (Python)": [
        "python","fastapi","flask","rest apis","microservices","kafka","redis",
        "postgresql","mysql","mongodb","sql","docker","kubernetes","aws","git",
        "pytest","oauth2","jwt","pydantic"
    ],
    "Data Engineer": [
        "python","sql","pyspark","spark","airflow","etl","data warehousing",
        "aws","s3","glue","redshift","bigquery","kafka","docker","kubernetes",
        "git","dbt","lakehouse"
    ]
}

COURSE_CATALOG: Dict[str, List[Tuple[str, str]]] = {
    "python": [("Python for Everybody (Coursera)","https://www.coursera.org/specializations/python")],
    "statistics": [("Intro to Statistics (Khan Academy)","https://www.khanacademy.org/math/statistics-probability")],
    "machine learning": [("Machine Learning (Andrew Ng)","https://www.coursera.org/learn/machine-learning")],
    "pandas": [("Data Analysis with Pandas","https://www.coursera.org/learn/data-analysis-with-python")],
    "sql": [("SQL for Data Science","https://www.coursera.org/learn/sql-for-data-science")],
    "scikit-learn": [("Intro to Scikit-learn","https://scikit-learn.org/stable/tutorials/index.html")],
    "data visualization": [("Data Viz with Matplotlib","https://matplotlib.org/stable/tutorials/index.html")],
    "tensorflow": [("Intro to TensorFlow","https://www.coursera.org/learn/introduction-tensorflow")],
    "pytorch": [("Deep Learning with PyTorch","https://pytorch.org/tutorials/")],
    "nlp": [("Practical NLP","https://huggingface.co/learn/nlp-course")],
    "java": [("Java Programming","https://www.coursera.org/specializations/java-programming")],
    "spring boot": [("Spring Boot Guide","https://spring.io/projects/spring-boot")],
    "kafka": [("Kafka Fundamentals","https://developer.confluent.io/learn-kafka/")],
    "redis": [("Redis University RU101","https://university.redis.com/courses/ru101/")],
    "postgresql": [("PostgreSQL Basics","https://www.postgresql.org/docs/")],
    "docker": [("Docker for Developers","https://docs.docker.com/get-started/")],
    "kubernetes": [("Kubernetes Basics","https://kubernetes.io/docs/tutorials/")],
    "aws": [("AWS Developer Basics","https://www.aws.training")],
    "oauth2": [("OAuth 2.0 Simplified","https://oauth.net/2/")],
    "pytest": [("pytest Documentation","https://docs.pytest.org/en/stable/")],
}

CANONICAL_SKILLS = sorted({ s for v in ROLE_SKILL_MAP.values() for s in v })




# ---------------- Helpers ----------------
WORD_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+\-\.#()/]*")

def normalize_skill(text: str) -> str:
    t = text.strip().lower()
    t = re.sub(r"[^a-z0-9 +\-\.#()/]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t

def tokenize(text: str) -> List[str]:
    return WORD_RE.findall(text.lower())

def ngrams(tokens: List[str], n: int) -> List[str]:
    return [" ".join(tokens[i:i+n]) for i in range(len(tokens)-n+1)]

def best_match(src: str, choices: List[str], cutoff=0.88) -> Tuple[str, float]:
    best = ("", 0.0)
    for c in choices:
        score = difflib.SequenceMatcher(None, src, c).ratio()
        if score > best[1]:
            best = (c, score)
    return best if best[1] >= cutoff else ("", 0.0)

def extract_skills_free_text(free_text: str) -> List[str]:
    toks = tokenize(free_text or "")
    grams = toks + ngrams(toks, 2)
    hits = set()
    for g in grams:
        m, sc = best_match(g, CANONICAL_SKILLS, cutoff=0.88)
        if m: hits.add(m)
    return sorted(hits)

def smart_union_skills(list_text: str) -> List[str]:
    parts = re.split(r"[,;\n]", list_text or "")
    out = set()
    for p in parts:
        m, sc = best_match(normalize_skill(p), CANONICAL_SKILLS, cutoff=0.88)
        if m: out.add(m)
    return sorted(out)

def compute_fit_and_gaps(user_skills: List[str], target_role: str):
    required = set(ROLE_SKILL_MAP.get(target_role, []))
    have = set(user_skills)
    overlap = required & have
    missing = required - have
    coverage = (len(overlap) / max(1, len(required))) * 100
    return round(coverage, 1), sorted(missing), sorted(overlap)

def recommend_courses(missing: List[str]):
    recs = []
    for m in missing:
        for title, url in COURSE_CATALOG.get(m, []):
            recs.append(f"<li><b>{m}</b> → <a href='{url}' target='_blank'>{title}</a></li>")
    return "<ul>" + "".join(recs) + "</ul>" if recs else "<i>No suggestions</i>"

# ---------------- UI ----------------
TARGET_ROLES = list(ROLE_SKILL_MAP.keys())

role_dd = Dropdown(options=TARGET_ROLES, value=TARGET_ROLES[0], description='🎯 Role:')
skills_ta = Textarea(value="Python, Pandas, NumPy, SQL", description='🧰 Skills:')
resume_ta = Textarea(value="Worked with ML models and SQL ETL pipelines.", description='📄 Resume:')
analyze_btn = Button(description='Analyze Fit', button_style='primary')
output_html = HTML(value="")

def on_analyze_clicked(_):
    structured = smart_union_skills(skills_ta.value)
    free_extracted = extract_skills_free_text(resume_ta.value)
    user_skills = sorted(set(structured) | set(free_extracted))

    fit, missing, overlap = compute_fit_and_gaps(user_skills, role_dd.value)

    html = f"""
    <h3>📊 Results</h3>
    <p><b>Target Role:</b> {role_dd.value}</p>
    <p><b>Fit Score:</b> {fit}%</p>
    <p><b>Detected Skills:</b> {user_skills}</p>
    <p><b>Matched Skills:</b> {overlap}</p>
    <p><b>Missing Skills:</b> {missing}</p>
    <p><b>Recommendations:</b> {recommend_courses(missing)}</p>
    """
    output_html.value = html

analyze_btn.on_click(on_analyze_clicked)

display(VBox([
    HTML("<h2>🔎 AI-Powered Career Path Navigator (POC)</h2>"),
    role_dd, skills_ta, resume_ta,
    analyze_btn, output_html
]))
