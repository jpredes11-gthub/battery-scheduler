# Battery Scheduler

Decides when a battery should charge and discharge, using real New York electricity prices.

**Status:** part 3 of 4. It stores NYISO day-ahead prices in PostgreSQL, finds the most profitable
charging schedule for any day, and shows it on a web page.

- [x] 1. Download and store prices
- [x] 2. Find the best charging schedule for a day
- [x] 3. API and web page
- [ ] 4. Price forecasts, deployment, and measured results

## Set up (Windows PowerShell)

You need [Python 3.11+](https://www.python.org/downloads/),
[Docker Desktop](https://www.docker.com/products/docker-desktop/) (open), and
[Node.js](https://nodejs.org) 22 or newer.

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
docker compose up -d --wait
cd web
npm install
cd ..
```

## Run

```powershell
.\.venv\Scripts\python -m battery.load_prices --start 2026-11-01 --end 2026-11-30
.\.venv\Scripts\python -m battery.show_day --zone N.Y.C. --date 2026-11-02
.\.venv\Scripts\python -m battery.schedule_day --zone N.Y.C. --date 2026-11-02
.\.venv\Scripts\python -m pytest
```

Start the API and leave it running. Its test page is at http://127.0.0.1:8000/docs.

```powershell
.\.venv\Scripts\python -m uvicorn battery.api:app --reload
```

In a second window, start the web page, then open http://localhost:5173:

```powershell
cd web
npm run dev
```

Stop the database with `docker compose stop`. Your data is kept.

## How it works

| File | Job |
|---|---|
| `battery/nyiso.py` | Downloads and reads NYISO's price files |
| `battery/schema.sql` | Defines the price table |
| `battery/db.py` | Saves and reads prices |
| `battery/load_prices.py` | Command that loads a date range and reports missing hours |
| `battery/show_day.py` | Command that prints one day's prices |
| `battery/optimizer.py` | Finds the most profitable schedule |
| `battery/schedule_day.py` | Command that prints the best schedule for one day |
| `battery/api.py` | Web API: zones, saved dates, and schedules |
| `web/src/App.jsx` | Web page: inputs, and requests to the API |
| `web/src/Results.jsx`, `Charts.jsx` | Web page: profit, charts, and table |

## Assumptions

- Prices for the whole day are known in advance, so the profit is the best possible, not a forecast.
- The battery starts and ends each day empty, and is too small to affect market prices.
- 85% of the energy bought can be sold again.
- Battery wear, fees, and other income such as grid services are not included.
