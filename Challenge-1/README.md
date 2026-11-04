# ECHO//NULL

**Category:** Web  
**Difficulty:** Moderate  
**Expected Solve Time:** 20–40 minutes  
**Flag Format:** `OWASP{...}`  

---

## Story

An abandoned internal communication node was discovered during a network audit.

The system was supposedly shut down years ago.

However, one interface still responds.

The original operators left behind a message transmission system.

Nobody knows who is still listening.

You have access to the terminal.

Find out what the system is hiding.

---

## Setup & Installation

### Prerequisites
- Python 3.8+
- pip

### Install Dependencies
Run from the challenge directory:
```bash
pip install -r requirements.txt
```

---

## Running the Application

Launch the local archive node:
```bash
python app.py
```

Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## Objective

Interact with the terminal interface to analyze system behavior, uncover hidden pathways, and recover the flag.
