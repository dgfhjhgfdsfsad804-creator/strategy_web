# Strategy Web (Ant Design) — 高级版历史模拟工作台

功能：
- ✅ 历史模拟持仓（按日快照）
- ✅ 日志（逐日输出）
- ✅ 参数调整（持仓只数 / 持有天数 / 排名阈值）
- ✅ 前进一天 / 自动演变
- ✅ 导出交易记录 Excel
- ✅ 高级指标：总收益、年化收益、最大回撤、年化波动、Sharpe
- ✅ 净值曲线（总资产）

已移除：
- ❌ 当前持仓模拟（实时账户部分）

## 1) 启动后端
```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# 可选：指定你的数据库路径
export STRATEGY_DB_PATH=./data/stock_data.duckdb
python main.py
```

## 2) 启动前端
```bash
cd frontend
npm i
npm run dev
```

打开： http://localhost:5173
