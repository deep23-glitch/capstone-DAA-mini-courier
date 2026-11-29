# Fleetly — Mini Courier Planner

A local Flask + SQLite courier operations app with a React/Vite dashboard, a lightweight interactive Three.js fleet scene, and a Leaflet/OpenStreetMap route planner. The project was created from scratch: the provided attachments contained visual references, not the prior project's source code.

## Windows quick start

Install **Python 3.10+** (check “Add Python to PATH”) and **Node.js 20+**. Double-click `run.bat`, or run it from a terminal. It creates a Python virtual environment, installs dependencies, and starts the API and Vite in separate windows. Open **http://localhost:5173**. Close the two server windows to stop the application. The first run needs internet for dependency installation.

Demo accounts (change passwords in Settings):
- Admin: `admin` / `admin123` — can create, edit and delete records.
- Staff: `staff` / `staff123` — can create and edit; deletion is admin-only.

## Manual start

In one terminal:
```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
In another:
```
cd frontend
npm install
npm run dev
```
Visit http://localhost:5173. On macOS/Linux, activate the Python environment with `source .venv/bin/activate`. The API is on http://127.0.0.1:5000 and Vite proxies `/api` to it. Do not open the API directly to use the app.

## How to use

Create customers and agents before creating shipments. Editing a shipment's status automatically adds a status-history entry. Track a shipment by its tracking ID. On the route planner, click the map in order to add stops, name the route and optionally assign an agent. Calculate shows an OSRM driving route; saving recalculates and persists it and its stops. Load a saved route to view or use it as a basis for another route. Deletion is restricted to admin. CSV and PDF exports are under Reports. Statistics and charts are derived from stored data; pending means Booked, Picked up or Delayed, and in transit includes Out for delivery.

## Data and service notes

SQLite is initialized automatically at `backend/database/courier.db` on first startup with demo records. Back up this file to retain your data. Delete it only if you want to reset all data and demo passwords. Routes require internet access to the public OSRM demo service; map tiles require OpenStreetMap access. If OSRM is unavailable, the app reports an error and does not fabricate a route, distance or time. Estimates do not account for live traffic. The interactive dashboard scene is illustrative, not live geographic tracking. The public OSRM service is best suited to light demo use; for production, host or contract an appropriate routing service and map tiles.

This is a **local demonstration application**, not a hardened internet-facing deployment. For anything beyond localhost, set `COURIER_SECRET_KEY` to a long random value, configure HTTPS and secure cookies, add CSRF protection, rate limiting, account administration, audit logging and production security controls. Default demo credentials must be changed. Set `COURIER_DATABASE` to change the database path.

## Capstone Planner (DAA capstone)

The `backend/capstone/` package implements the capstone algorithms in plain Python: merge sort, 0/1 knapsack DP, Dijkstra, nearest-neighbour TSP (+ optional 2-opt), with a benchmark and charts. The **Capstone Planner** page in the app runs the same code. See **REPORT.md** for the design, results, charts, screenshots, tests and viva notes.

```
cd backend
python -m capstone.run                    # trace on the bundled sample
python -m capstone.run --benchmark        # runtime charts -> capstone/results/
python -m pytest tests                    # 25 tests
```

Public parcel tracking (no login) is at `http://localhost:5173/#/track`.
