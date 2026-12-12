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
* !!!!!!!!!! **or look in the IMPORTANT.txt file in the zip**. !!!!!!!!!!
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


## Quick Verification

To verify that all Python dependencies and routes load cleanly before starting the server:

py -c "import backend.backend2.app as m; print('Loaded routes:', len(list(m.app.url_map.iter_rules())))"
