# FIN — Personal Finance Web Application (cs370Project)

A full-stack personal finance management web application built with Python (Flask), Neon PostgreSQL, and modular HTML/CSS/JavaScript. FIN helps users manage accounts, track income and expenses, monitor period-based budgets, track savings goals, and explore financial education guides.

## Prerequisites

* Python 3.12+
* A Neon PostgreSQL database connection string (DATABASE_URL)

## Installation

From the repository root (cs370Project), install the required Python packages:

Windows (PowerShell / Command Prompt):
py -m pip install flask "psycopg[binary]" python-dotenv cryptography

Linux / macOS / Ubuntu Terminal:
python3 -m pip install flask "psycopg[binary]" python-dotenv cryptography

## Environment Configuration

Keep a single .env file in the repository root (cs370Project/.env). backend/backend2/config.py locates it automatically regardless of the working directory you run Python from:

DATABASE_URL=postgresql://:@/?sslmode=require
FLASK_SECRET_KEY=replace-with-a-random-secret-key
FIN_ENCRYPTION_KEY=replace-with-a-random-encryption-secret

* !!!!!!!!!! **email salin102@csusm.edu for the key/.env file if needed**. !!!!!!!!!!
* 
* DATABASE_URL (required): Your Neon PostgreSQL connection URI.
* FLASK_SECRET_KEY (recommended): Secret key used to sign Flask session cookies.
* FIN_ENCRYPTION_KEY (recommended): Seed used for Fernet field-level encryption of account numbers at rest.

## Running the Application

From the repository root (cs370Project), start the Flask server using either command below:

Option 1: Run via Python module (Recommended)

# Windows

py -m backend.backend2.app

# Linux / macOS / Ubuntu

python3 -m backend.backend2.app

Option 2: Run via Flask CLI

# Windows

py -m flask --app backend.backend2.app run --host 127.0.0.1 --port 5000

# Linux / macOS / Ubuntu

python3 -m flask --app backend.backend2.app run --host 127.0.0.1 --port 5000

Once running, open your browser and go to:
[http://127.0.0.1:5000](https://www.google.com/search?q=http://127.0.0.1:5000)

## Project Structure

cs370Project/
├── .env                        # Local environment variables (gitignored)
├── .gitignore
├── README.md
├── backend/
│   └── backend2/
│       ├── app.py               # Flask routes (HTML pages + REST JSON APIs)
│       ├── config.py            # Root .env loader and DATABASE_URL helper
│       ├── db.py                # Neon PostgreSQL DatabaseConnection wrapper
│       ├── models.py            # Domain models (Money, Account, Budget, Expense, Goal, User)
│       ├── security.py          # Password hashing (Werkzeug) & Fernet encryption at rest
│       ├── user_dao.py          # User persistence (DAO)
│       ├── auth_service.py      # Registration and login validation
│       ├── account_dao.py       # Account persistence (DAO)
│       ├── account_service.py   # Account business logic
│       ├── budget_dao.py        # Budget & category persistence (DAO)
│       ├── budget_service.py    # Budget calculations & period overviews
│       ├── expense_dao.py       # Expense & income persistence (DAO)
│       ├── expense_service.py   # Transaction business logic
│       ├── goal_dao.py          # Financial goal persistence (DAO)
│       ├── goal_service.py      # Goal progress & CRUD logic
│       └── knowledge_service.py # Financial education guides & feed integration
├── frontend/
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css       # Shared layout & page-specific themes
│   │   └── js/
│   │       ├── api/            # Fetch wrappers for backend REST endpoints
│   │       ├── accounts.js
│   │       ├── budgets.js
│   │       ├── expenses.js
│   │       ├── goals.js
│   │       ├── knowledge.js
│   │       └── login.js
│   └── templates/
│       ├── base.html           # Shared navigation header & layout
│       ├── login.html
│       ├── accounts.html
│       ├── budgets.html
│       ├── expenses.html
│       ├── goals.html
│       └── knowledge.html
└── docs/
├── FILE-STRUCTURE.md
├── SPRINTS.md
└── sprints/
└── sprint-01.md

## Quick Verification

To verify that all Python dependencies and routes load cleanly before starting the server:

py -c "import backend.backend2.app as m; print('Loaded routes:', len(list(m.app.url_map.iter_rules())))"