# Backend (FastAPI)

## Run
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Backend: http://localhost:8000

## Database
Put your DB into `backend/data/` and set:
- `STRATEGY_DB_PATH` (default: `backend/data/stock_data.duckdb`)

Expected tables:
- `stock_prices(date, stock_code, open, close, circ_mv/total_mv)`
Optional:
- `stock_fundamentals(stock_code, stock_name)`
