# StudyPilot AI

Adaptive exam-prep website: onboarding, study plan, syllabus map, adaptive practice, mock tests,
spaced revision, AI tutor, focus garden, puzzles, badges and profiles. Soft white cartoon UI.

## Run (2 minutes)
```bash
cd studypilot
pip install -r requirements.txt
cp .env.example .env        # optional: paste your ANTHROPIC_API_KEY
python app.py               # open http://localhost:5000
```
Works on phone too: open `http://<your-computer-ip>:5000` on the same Wi-Fi.

## What works without an API key
Everything except full AI explanations and AI-generated questions: the tutor falls back to
syllabus notes + your uploaded notes (offline mode). Maths topics have unlimited auto-generated practice.

## How the agent "trains itself" (honest version)
No model fine-tuning. Per exam goal the agent keeps a learner model:
* topic mastery + difficulty target updated after every answer (confidence-aware)
* spaced-repetition scheduler for missed questions
* reflection every 10 answers (and on demand) -> readable "agent memory" notes
* tutor prompt = syllabus + retrieved notes (BM25) + memory + your thumbs-up/down style
* planner re-weights topics by weakness, weight and time left

See the "What the agent knows about you" page (/#/agent).

## Content notes
* Syllabus maps are SAMPLES, not official. Edit weights/topics; verify with the exam authority.
* Seed questions are practice items written for this app, labelled "Sample". They are not past-year papers.
* AI / auto-generated questions are always labelled.

## Layout
app.py (API) · agent.py (learner model, planner, tutor) · data.py (exams, questions, generators)
db.py (SQLite) · static/ (SPA: app.js, views2.js, art.js, style.css)

## Before a public launch
HTTPS + a real WSGI server (gunicorn), Postgres, managed auth, rate limits, privacy policy,
verified exam content, and real learner testing (see your blueprint sections 9, 10, 18).
