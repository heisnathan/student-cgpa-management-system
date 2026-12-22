# Student CGPA & Academic Performance System

Prototype web application for the project: “Assessing the Factors Affecting Students' CGPA in Federal College of Animal Health and Production Technology, Vom.”

## Features
- Administrator login and password change
- Student records and course/grade entry
- Weighted CGPA calculation on a 5-point scale
- Anonymous questionnaire for the seven project factors
- Dashboard averages calculated from actual submitted responses
- CSV export of student CGPA and survey responses
- SQLite database created automatically

## Run on Windows
1. Install Python 3.10 or newer.
2. Extract this ZIP to a folder.
3. Open Command Prompt in that folder.
4. Run: `py -m venv .venv`
5. Activate: `.venv\\Scripts\\activate`
6. Run: `pip install -r requirements.txt`
7. Run: `py app.py`
8. Open `http://127.0.0.1:5000` in your browser.

## First login
- Username: `admin`
- Password: `ChangeMe123!`
- Immediately change this password in Administration → Change administrator password.

## Important security and research notes
- This is a local prototype, not a hosted production system. Do not expose it to the public internet as-is.
- Before public deployment, set a long random `SECRET_KEY`, use HTTPS, add CSRF protection, rate limiting, backups, stronger access controls and a production WSGI server.
- The app stores personal student records. Obtain institutional approval, restrict access, and collect only necessary data.
- Survey responses are anonymous in this prototype; still tell participants the purpose and obtain consent.
- The CGPA formula is weighted grade points divided by total credit units. Confirm the official grading scale and repeat-course rules with the College.
- The application does not contain fabricated research results. Dashboard averages appear only after responses are submitted. Do not describe them as your Chapter 4 findings unless they are your genuine approved research data.
- This application is a technology demonstration; it does not establish causal effects between the survey factors and CGPA.
