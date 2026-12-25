import os
import re
from cs50 import SQL
from flask import Flask, jsonify, redirect, render_template, request, url_for
from generator import generate_scenario

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True

# Use a local SQLite database inside project/
db = SQL("sqlite:///deca.db")

# Create tables on startup if they don't exist
db.execute("""
    CREATE TABLE IF NOT EXISTS scenarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        event_type TEXT NOT NULL,
        role TEXT NOT NULL,
        judge_role TEXT NOT NULL,
        prompt TEXT NOT NULL,
        indicators TEXT NOT NULL,
        keywords TEXT NOT NULL
    )
""")

db.execute("""
    CREATE TABLE IF NOT EXISTS attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        scenario_id INTEGER NOT NULL,
        transcript TEXT NOT NULL,
        duration_seconds INTEGER NOT NULL,
        wpm INTEGER NOT NULL,
        filler_count INTEGER NOT NULL,
        indicator_score INTEGER NOT NULL,
        total_score INTEGER NOT NULL,
        feedback TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (scenario_id) REFERENCES scenarios(id)
    )
""")

# Seed sample DECA scenarios if empty
existing = db.execute("SELECT COUNT(*) AS count FROM scenarios")[0]["count"]
if existing == 0:
    db.execute(
        """
        INSERT INTO scenarios (title, event_type, role, judge_role, prompt, indicators, keywords)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        "Eco-Friendly Coffee Shop Rebrand",
        "Principles of Marketing",
        "Marketing Coordinator",
        "Store Owner",
        "A local coffee shop has seen declining foot traffic from high school and college students. Propose a low-budget promotional campaign highlighting sustainable packaging and loyalty rewards.",
        "Explain the concept of target markets|Identify ways to promote a product|Explain the nature of customer relationship management",
        "target,market,students,audience,promote,campaign,social,discount,loyalty,relationship,customer,retention,sustainable,packaging",
    )
    db.execute(
        """
        INSERT INTO scenarios (title, event_type, role, judge_role, prompt, indicators, keywords)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        "Supply Delay Crisis at Retail Store",
        "Business Services / Retail",
        "Assistant Manager",
        "Regional Director",
        "A key holiday shipment is delayed by two weeks. Present a plan to communicate transparently with customers, keep staff motivated, and protect sales revenue.",
        "Handle difficult customers|Explain the nature of staff communication|Determine ways to increase sales",
        "customer,apologize,transparent,update,refund,alternative,staff,team,communicate,morale,sales,bundle,pre-order,revenue",
    )

FILLER_WORDS = ["um", "uh", "like", "you know", "basically", "actually", "literally"]


def evaluate_pitch(transcript, duration_seconds, keywords_csv):
    """Score a DECA roleplay transcript on pacing, filler words, and indicator coverage."""
    text = (transcript or "").strip()
    words = re.findall(r"\b[\w']+\b", text.lower())
    word_count = len(words)

    minutes = max(duration_seconds / 60.0, 0.1)
    wpm = round(word_count / minutes) if word_count > 0 else 0

    lower_text = " " + text.lower() + " "
    filler_count = 0
    for filler in FILLER_WORDS:
        filler_count += len(re.findall(r"\b" + re.escape(filler) + r"\b", lower_text))

    keywords = [k.strip().lower() for k in keywords_csv.split(",") if k.strip()]
    matched = [k for k in keywords if re.search(r"\b" + re.escape(k) + r"\b", lower_text)]
    indicator_score = round((len(matched) / max(len(keywords), 1)) * 60)

    if 115 <= wpm <= 165:
        pace_score = 20
    elif 90 <= wpm <= 185:
        pace_score = 14
    elif wpm > 0:
        pace_score = 8
    else:
        pace_score = 0

    delivery_score = max(0, 20 - (filler_count * 2))
    total_score = min(100, indicator_score + pace_score + delivery_score)

    missing = [k for k in keywords if k not in matched][:4]
    feedback_parts = []
    if matched:
        feedback_parts.append(f"Good coverage of key concepts: {', '.join(matched[:6])}.")
    else:
        feedback_parts.append("Try tying your pitch directly to the performance indicators.")
    if missing:
        feedback_parts.append(f"Consider mentioning: {', '.join(missing)}.")
    if wpm < 110 and word_count > 0:
        feedback_parts.append("Your pace was a bit slow—aim for 120–160 WPM.")
    elif wpm > 170:
        feedback_parts.append("Your pace was fast—slow down slightly for key points.")
    if filler_count > 3:
        feedback_parts.append(f"Watch filler words ({filler_count} detected); pause silently instead.")

    return {
        "wpm": wpm,
        "filler_count": filler_count,
        "indicator_score": indicator_score,
        "total_score": total_score,
        "feedback": " ".join(feedback_parts),
    }


@app.route("/")
def index():
    scenarios = db.execute("SELECT * FROM scenarios")
    attempts = db.execute("""
        SELECT a.*, s.title AS scenario_title
        FROM attempts a
        JOIN scenarios s ON a.scenario_id = s.id
        ORDER BY a.created_at DESC
        LIMIT 10
    """)
    return render_template("index.html", scenarios=scenarios, attempts=attempts)


@app.route("/generate", methods=["POST"])
def generate():
    event_type = request.form.get("event_type", "Marketing")
    data = generate_scenario(event_type=event_type, num_pis=4)

    new_id = db.execute(
        """
        INSERT INTO scenarios (title, event_type, role, judge_role, prompt, indicators, keywords)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        data["title"],
        data["event_type"],
        data["role"],
        data["judge_role"],
        data["prompt"],
        data["indicators"],
        data["keywords"],
    )
    return redirect(url_for("practice", scenario_id=new_id))


@app.route("/practice/<int:scenario_id>")
def practice(scenario_id):
    rows = db.execute("SELECT * FROM scenarios WHERE id = ?", scenario_id)
    if not rows:
        return redirect(url_for("index"))
    scenario = rows[0]
    indicators = [i.strip() for i in scenario["indicators"].split("|") if i.strip()]
    return render_template("practice.html", scenario=scenario, indicators=indicators)


@app.route("/submit/<int:scenario_id>", methods=["POST"])
def submit(scenario_id):
    rows = db.execute("SELECT * FROM scenarios WHERE id = ?", scenario_id)
    if not rows:
        return jsonify({"error": "Scenario not found"}), 404

    scenario = rows[0]
    transcript = request.form.get("transcript", "").strip()
    try:
        duration_seconds = max(1, int(request.form.get("duration_seconds", 1)))
    except ValueError:
        duration_seconds = 1

    _video = request.files.get("video")

    scores = evaluate_pitch(transcript, duration_seconds, scenario["keywords"])
    attempt_id = db.execute(
        """
        INSERT INTO attempts (
            scenario_id, transcript, duration_seconds, wpm,
            filler_count, indicator_score, total_score, feedback
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        scenario_id,
        transcript or "(No transcript captured)",
        duration_seconds,
        scores["wpm"],
        scores["filler_count"],
        scores["indicator_score"],
        scores["total_score"],
        scores["feedback"],
    )

    return redirect(url_for("result", attempt_id=attempt_id))


@app.route("/result/<int:attempt_id>")
def result(attempt_id):
    rows = db.execute("""
        SELECT a.*, s.title AS scenario_title, s.indicators
        FROM attempts a
        JOIN scenarios s ON a.scenario_id = s.id
        WHERE a.id = ?
    """, attempt_id)
    if not rows:
        return redirect(url_for("index"))
    attempt = rows[0]
    indicators = [i.strip() for i in attempt["indicators"].split("|") if i.strip()]
    return render_template("result.html", attempt=attempt, indicators=indicators)
