**Smart Task Analyzer**

Intelligent task prioritization for faster decision-making.

**Overview**

Smart Task Analyzer is a full-stack web application developed using Django for the backend and vanilla HTML/CSS/JavaScript for the frontend. It analyzes user-provided tasks and
produces a ranked list based on urgency, importance, effort, and dependencies. The system
is designed to assist users in making informed decisions about what to work on first.

This project is implemented as part of the **Singularium Internship Assignment 2025**.

**Key Features**

**Frontend**

- Intuitive dark-themed interface
- JSON input for bulk task analysis
- Inline form for adding individual tasks
- Dropdown for selecting scoring strategy
- Dynamic rendering of ranked tasks with score and explanation
- Button to fetch the top 3 recommended tasks from the database
- Fully responsive layout using custom CSS

**Backend**

- Django-based REST-style endpoints
- Custom scoring algorithm with multiple strategies
- CORS-enabled API
- SQLite database with Django Admin integration
- Well-structured application design following industry conventions

**Scoring Algorithm**

The core of the system is a custom scoring engine that ranks tasks using the following weighted factors:

1. Urgency
Urgency is determined by comparing a task’s due date to the current date.
- Overdue tasks receive a significant boost.
- Tasks due within the next few days receive moderate boosts.
- Tasks with far-off deadlines receive minimal urgency weight.

2. Importance
Importance is rated on a scale of 1–10.
Higher importance values receive proportionally larger weights depending on the chosen strategy.

3. Effort
Low-effort tasks (quick wins) receive a small positive adjustment to encourage short, impactful completions.

4. Dependencies
Tasks that depend on other task completions are penalized to reflect their blocked status.

5. Strategy Modes
The system offers multiple priority strategies:
- Smart Balance: Balanced weighting of urgency, importance, and effort.
- Fastest: Gives preference to tasks with lower estimated hours.
- High Impact: Prefers tasks with higher importance levels.
- Deadline: Strong focus on urgency.

**Final Score**

All components are combined into a single numerical score, and tasks are sorted in descending order.

API Documentation

POST /api/tasks/analyze/
Accepts a list of tasks and an optional strategy to compute ranked priorities.

GET /api/tasks/suggest/
Returns the top 3 scored tasks from the database.

**Project Structure**

task-analyzer/
│
├── backend/
├── tasks/
├── frontend/
├── db.sqlite3
├── manage.py
└── requirements.txt

**Unit Tests**

Three-unit tests are included inside tasks/tests.py:
- High-importance tasks should rank higher than low-importance tasks.
- Overdue tasks must rank higher than similar future tasks.
- Tasks without dependencies should score higher than tasks with dependencies.

**Installation and Setup :**

**Backend Setup:**

python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver

**Frontend Setup:**

Open frontend/index.html with a Live Server.

PS: Enjoyed doing this assignment which helped me gain more real-world skills in Web Development. Thank you for this opportunity and looking forward to work with Singularium which will I believe help me grow in my professional career. Thank You :)
