# DataGuard | CodeAlpha Cloud Computing, Task 1

DataGuard validates a student registry with FastAPI, Pydantic, SQLite locally, optional PostgreSQL on Render and an HTML/CSS/JavaScript dashboard. The demo uses fictional student data. Anyone with access to the demo can read and submit records. Use fictional data only.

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

POST /students validates positive IDs, nonblank names and basic email format. An atomic insert handles conflicts even during simultaneous requests. Unique ID and case-insensitive email constraints protect the stored records. A duplicate returns HTTP 409 and records the reason. A name-only match is classified as false_positive and accepted when both identifiers are new. This rule classifies the name match, without confirming the real identity of the person. The dashboard displays this decision after submission. Malformed requests return HTTP 422 and do not count toward duplicate statistics. Email format validation does not establish account ownership.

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

For a Render demo, push the contents of this directory to CodeAlpha_DataGuard with Dockerfile and render.yaml at the repository root. Create a Blueprint from that repository. Open /dashboard on the assigned URL and check /statistics. The startup script reads PORT. The demo seeds an empty PostgreSQL database or a missing local demo file.

## Connect persistent PostgreSQL storage

1. Before redeploying, export any extra demo submissions you want to keep from Student Records and Rejection Logs. The switch starts a separate database and does not migrate custom SQLite entries.
2. Create a dedicated empty PostgreSQL project in the Neon console. Choose Connect and copy the connection string including the SSL parameters. Keep this password-bearing string private.
3. Push the updated code to your existing main branch. Wait for that build to go live. In the Render web service, open Environment, choose Add variable and set DATABASE_URL to the connection string. Select Save and deploy.
4. Visit the service root and check that storage reads PostgreSQL. SQLite indicates that DATABASE_URL is missing. With SQLite, Render can discard changes on restart, spin-down or redeploy.
5. Open /dashboard and try the Sam example above. Restart the service and verify both IDs remain. Repeat ID 9001 and check for a new rejection. Subsequent boots skip seeding when records exist.

The PostgreSQL path was tested with a temporary local server, including application restart, matching names, case-insensitive email conflicts and 12 simultaneous requests. Verify the hosted deployment separately. Use only synthetic records, since this demo is public.
