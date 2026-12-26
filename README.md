# DataGuard | CodeAlpha Cloud Computing, Task 1

DataGuard validates a student registry with FastAPI, Pydantic, SQLite and an HTML/CSS/JavaScript dashboard. The demo uses fictional student data. Anyone with access to the demo can read and submit records. Use fictional data only.

## Run on Windows

Install Python 3.11 or newer. Extract the ZIP and double-click Start-DataGuard.cmd. The first launch installs dependencies into a local virtual environment and generates the sample database. Stop any earlier server on port 8001 with Ctrl+C first. Open [the dashboard](http://127.0.0.1:8001/dashboard) after startup. Keep the terminal open while using the demo.

For manual setup in PowerShell, open the directory containing this README and run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path data/demo_records.db)) { .\.venv\Scripts\python.exe scripts/seed_demo.py }
.\.venv\Scripts\python.exe -m uvicorn app.demo_main:app --port 8001
```

The demo begins with 100 accepted students and 30 duplicate attempts. Running the seed script directly resets demo entries. The separate app.main:app entry point uses data/records.db for an empty registry on first launch. The root URL returns JSON status. Interactive API documentation is at /docs.

## Validation and duplicate handling

POST /students validates positive IDs, nonblank names and basic email format. A SQLite write transaction starts before the duplicate checks. Unique ID and case-insensitive email constraints protect the stored records. A duplicate returns HTTP 409 and records the reason. Distinct IDs and emails with the same name are allowed to prevent false positives. Malformed requests return HTTP 422 and do not count toward duplicate statistics. Email format validation does not establish account ownership.

GET /students, /rejections and /statistics supply the dashboard. GET /dashboard serves the interface.

## Verify and demonstrate

From PowerShell after setup, run

```powershell
.\.venv\Scripts\python.exe -m pip install httpx
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Four local tests passed on Python 3.12. They cover the dashboard response and seed counts, duplicate detection and same-name acceptance, invalid inputs, and 12 concurrent submissions with one saved record and 11 logged conflicts.

For a short demo, open the overview and add Sam with ID 9001 and sam@example.com. Repeat the ID with other@example.com, then try ID 9002 with SAM@example.com. Show both reasons in Rejection Logs. Finally save Sam with ID 9002 and other@example.com. On a fresh demo the overview should now show 102 accepted and 32 rejected.

## Docker and Render

```sh
docker build -t dataguard .
docker run --rm -p 8001:8001 dataguard
```

For a Render demo, push the contents of this directory to CodeAlpha_DataGuard with Dockerfile and render.yaml at the repository root. Create a Blueprint from that repository. Open /dashboard on the assigned URL and check /statistics. The startup script reads PORT and seeds an absent database.

The included free demo configuration uses temporary container storage. New data can disappear on restart or redeployment. For persistent cloud storage, use a single instance with a writable persistent disk mounted at /srv/data or adapt the database layer to managed SQL. Verify persistence by adding a fictional record, restarting and checking that its ID still appears and a repeat receives HTTP 409. The Docker build and hosted deployment require separate verification.
