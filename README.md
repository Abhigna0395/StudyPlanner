# Study Planner Web App

A full-stack Study Planner built with Flask, SQLite (SQLAlchemy ORM), and vanilla HTML/CSS/JS.

## Features

- User authentication (register/login/logout)
- Dashboard with today tasks, upcoming deadlines, and study summary
- To-do module with priority, deadlines, edit/delete/toggle
- Syllabus tracker with per-subject progress bars
- Monthly calendar with reminders/deadlines
- Notes module with subject categorization, tags, and search/filter
- Study session tracker (manual + start/stop timer)
- Weekly reflections with historical entries
- Pomodoro timer (25 min) with completion tracking
- Chart.js analytics dashboard with study trends, task completion, and subject distribution
- Recommendation engine, focus score, weekly insights, streaks, XP, and achievements
- Dark mode toggle and responsive modern UI

## Project Structure

- app.py
- extensions.py
- models/
- routes/
- templates/
- static/css/
- static/js/
- requirements.txt

## Setup

1. Create and activate a virtual environment (optional but recommended).
2. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```
3. Run app:
   ```bash
   python app.py
   ```
4. Open http://127.0.0.1:5000

The SQLite database (`study_planner.db`) is created automatically on first run.
