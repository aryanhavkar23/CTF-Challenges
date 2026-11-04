# ARCHIVE // 09

## Challenge Information

- Name: ARCHIVE // 09
- Category: Web
- Difficulty: Hard+
- Expected Solve Time: 30–60 minutes
- Flag Format: `OWASP{...}`

---

## Story

A legacy records archive contains thousands of operational records. Most records are harmless, but one archived incident was supposedly deleted years ago.

The archive search system is still responding.

You have been given access to an analyst account.

Something about the application does not behave the way it should.

Some records appear inconsistent.

Some information seems to have survived the decommissioning process.

Your objective is to investigate the archive, identify the missing incident, and recover the final incident report.

### Your Objective

1. Investigate the archive.
2. Analyze the application's behavior.
3. Identify the relevant database information.
4. Follow the evidence through the system.
5. Recover the incident report and obtain the flag.

> LLMs and AI assistants are allowed for this challenge.

---

## Access Credentials

The following credentials are intentionally provided for the challenge:

Username:
```text
archivist
```

Password:
```text
archive2026
```

---

## How to Run

1. Create a virtual environment:
   ```bash
   python -m venv venv
   ```

2. Activate the virtual environment:
   - **Windows:**
     ```cmd
     venv\Scripts\activate
     ```
   - **Linux / macOS:**
     ```bash
     source venv/bin/activate
     ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Run the challenge:
   ```bash
   python app.py
   ```

5. Access the application:
   ```text
   http://localhost:5000/
   ```
