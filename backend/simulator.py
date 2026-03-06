from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
import math

import numpy as np
import pandas as pd

try:
    import duckdb
except Exception:
    duckdb = None

import sqlite3


def _read_prices(db_path: str, start_date: str, end_date: str) -> pd.DataFrame:
    """
    Read stock_prices between start_date and end_date (inclusive).
    Supports DuckDB (.duckdb) and SQLite (.db/.sqlite/.sqlite3).

    Required columns:
      - date, stock_code, open, close, total_mv
    """
    ext = db_path.lower().split(".")[-1]
    if ext in ("duckdb",) and duckdb is not None:
        con = duckdb.connect(db_path, read_only=True)
        try:
            df = con.execute(
                "SELECT * FROM stock_prices WHERE date >= ? AND date <= ?",
                [start_date, end_date],
            ).fetchdf()
        finally:
            con.close()
    else:
        con = sqlite3.connect(db_path)
        try:
            df = pd.read_sql(
                "SELECT * FROM stock_prices WHERE date >= ? AND date <= ?",
                con,
                params=(start_date, end_date),
            )
        finally:
            con.close()

    required = ["date", "stock_code", "open", "close", "total_mv"]
    for c in required:
        if c not in df.columns:
            raise ValueError(f"stock_prices must contain '{c}' column")

    df["date"] = pd.to_datetime(df["date"])
    df["stock_code"] = df["stock_code"].astype(str).str.zfill(6)
    df["open"] = pd.to_numeric(df["open"], errors="coerce")
    df["close"] = pd.to_numeric(df["close"], errors="coerce")
    df["total_mv"] = pd.to_numeric(df["total_mv"], errors="coerce")

    return df


def _read_name_map(db_path: str) -> Dict[str, str]:
    """
    Optional table: stock_fundamentals(stock_code, stock_name)
    """
    ext = db_path.lower().split(".")[-1]
    try:
        if ext in ("duckdb",) and duckdb is not None:
            con = duckdb.connect(db_path, read_only=True)
            try:
                df = con.execute("SELECT stock_code, stock_name FROM stock_fundamentals").fetchdf()
            finally:
                con.close()
        else:
            con = sqlite3.connect(db_path)
            try:
                df = pd.read_sql("SELECT stock_code, stock_name FROM stock_fundamentals", con)
            finally:
                con.close()

        df["stock_code"] = df["stock_code"].astype(str).str.zfill(6)
        return df.set_index("stock_code")["stock_name"].astype(str).to_dict()
    except Exception:
        return {}


def _compute_metrics(equity: List[float]) -> Dict[str, Any]:
    if len(equity) < 2:
        return {"cagr": 0.0, "maxDrawdown": 0.0, "vol": 0.0, "sharpe": 0.0, "totalReturn": 0.0}

    eq = np.array(equity, dtype=float)
    ret = eq[1:] / eq[:-1] - 1.0
    total_return = float(eq[-1] / eq[0] - 1.0)

    years = max(len(ret) / 252.0, 1e-9)
    cagr = float((eq[-1] / eq[0]) ** (1.0 / years) - 1.0)

    peak = np.maximum.accumulate(eq)
    dd = eq / peak - 1.0
    mdd = float(dd.min())

    vol = float(np.std(ret, ddof=1) * math.sqrt(252)) if len(ret) > 1 else 0.0
    sharpe = float((np.mean(ret) / (np.std(ret, ddof=1) + 1e-12)) * math.sqrt(252)) if len(ret) > 1 else 0.0

    return {"cagr": cagr, "maxDrawdown": mdd, "vol": vol, "sharpe": sharpe, "totalReturn": total_return}


@dataclass
class SimParams:
    startDate: str
    endDate: str
    initialCash: float = 1_000_000.0
    numStocks: int = 10
    holdDays: int = 20
    rankBoost: int = 50
    lotSize: int = 100
    blacklist: List[str] = field(default_factory=list)

    # Risk control modes: none | microcap_ma | jan_apr
    riskMode: str = "none"

    # Filters
    minPrice: float = 2.0
    excludePrefixes: Tuple[str, ...] = ("688", "8", "9", "30")
    excludeNameRegex: str = r"ST|退|PT"

    # Cash utilization
    targetCashRatio: float = 0.05  # 目标现金占比（尽量满仓）
    maxExtraHoldMultiple: int = 3  # 允许临时突破持仓数上限：最多 numStocks * 该倍数


@dataclass
class Position:
    code: str
    shares: int
    cost: float
    buy_date: pd.Timestamp
    buy_rank: Optional[int] = None
    lowest_rank: Optional[int] = None


@dataclass
class Trade:
    date: str
    action: str
    code: str
    name: str
    shares: int
    price: float
    reason: str = ""
    pnl: Optional[float] = None


@dataclass
class SimState:
    simId: str
    db_path: str
    params: SimParams
    prices_df: pd.DataFrame
    name_map: Dict[str, str]
    all_dates: List[pd.Timestamp]

    idx: int = 0
    cash: float = 0.0
    positions: Dict[str, Position] = field(default_factory=dict)
    pending_orders: List[Dict[str, Any]] = field(default_factory=list)

    logs: List[Dict[str, Any]] = field(default_factory=list)
    trades: List[Trade] = field(default_factory=list)

    _microcap_index: Optional[pd.DataFrame] = None  # date, idx_close, ma_s, ma_l
    _mv_unit_is_wan: Optional[bool] = None

    def __post_init__(self):
        self.cash = float(self.params.initialCash)
        self._microcap_index = self._build_microcap_proxy_index(top_n=200, ma_short=5, ma_long=20)
        # 自动判断 total_mv 单位：若中位数小于 1e7，通常是“万元”；否则更像“元”
        mv = pd.to_numeric(self.prices_df["total_mv"], errors="coerce").dropna()
        if len(mv) > 0:
            med = float(mv.median())
            self._mv_unit_is_wan = med < 1e7
        else:
            self._mv_unit_is_wan = True

    @property
    def done(self) -> bool:
        return self.idx >= (len(self.all_dates) - 1)

    def _today_df(self, date: pd.Timestamp) -> pd.DataFrame:
        return self.prices_df[self.prices_df["date"] == date].copy()

    def _valid_df(self, today_df: pd.DataFrame) -> pd.DataFrame:
        """
        Build the valid stock universe and sort by TOTAL market cap (total_mv) ascending (smallest first).
        """
        p = self.params
        df = today_df.copy()

        df = df[pd.to_numeric(df["close"], errors="coerce") > p.minPrice]
        df = df[~df["stock_code"].str.startswith(p.excludePrefixes)]

        if p.blacklist:
            bl = set([str(x).zfill(6) for x in p.blacklist])
            df = df[~df["stock_code"].isin(bl)]

        if self.name_map:
            df["name"] = df["stock_code"].map(self.name_map)
            df = df[~df["name"].fillna("").str.contains(p.excludeNameRegex, regex=True)]

        df["market_cap"] = pd.to_numeric(df["total_mv"], errors="coerce")
        df = df[df["market_cap"] > 0]

        return df.sort_values(by="market_cap", ascending=True)

    # -------------------- Risk Controls --------------------
    def _build_microcap_proxy_index(self, top_n: int = 200, ma_short: int = 5, ma_long: int = 20) -> pd.DataFrame:
        frames = []
        for d in sorted(self.prices_df["date"].dropna().unique().tolist()):
            day = self._today_df(d)
            if len(day) == 0:
                continue
            day = day.copy()
            day["market_cap"] = pd.to_numeric(day["total_mv"], errors="coerce")
            day = day[(pd.to_numeric(day["close"], errors="coerce") > 0) & (day["market_cap"] > 0)]
            if len(day) == 0:
                continue
            day = day.sort_values("market_cap", ascending=True).head(top_n)
            frames.append({"date": d, "idx_close": float(day["close"].mean())})

        if not frames:
            return pd.DataFrame(columns=["date", "idx_close", "ma_s", "ma_l"])

        df = pd.DataFrame(frames).sort_values("date")
        df["ma_s"] = df["idx_close"].rolling(ma_short, min_periods=ma_short).mean()
        df["ma_l"] = df["idx_close"].rolling(ma_long, min_periods=ma_long).mean()
        return df

    def _risk_is_on(self, cur_date: pd.Timestamp) -> Tuple[bool, str]:
        mode = (self.params.riskMode or "none").lower().strip()

        if mode == "none":
            return True, ""

        if mode == "jan_apr":
            if cur_date.month in (1, 4):
                return False, "风控：1月/4月空仓"
            return True, ""

        if mode == "microcap_ma":
            if self._microcap_index is None or self._microcap_index.empty:
                return True, ""
            row = self._microcap_index[self._microcap_index["date"] == cur_date]
            if row.empty:
                return True, ""
            ma_s = row["ma_s"].iloc[0]
            ma_l = row["ma_l"].iloc[0]
            if pd.isna(ma_s) or pd.isna(ma_l):
                return True, ""
            if float(ma_s) < float(ma_l):
                return False, "风控：微盘均线空仓（MA5<MA20）"
            return True, ""

        return True, ""

    # -------------------- Simulation Step --------------------
    def step(self) -> Dict[str, Any]:
        if self.done:
            last_date = self.all_dates[min(self.idx, len(self.all_dates) - 1)]
            return self._build_payload(last_date, None, None, {}, [f"=== {last_date.strftime('%Y-%m-%d')} ==="])

        cur_date = self.all_dates[self.idx]
        next_date = self.all_dates[self.idx + 1]
        today_str = cur_date.strftime("%Y-%m-%d")

        today_df = self._today_df(cur_date)
        valid_df = self._valid_df(today_df)
        valid_codes = valid_df["stock_code"].tolist()
        rank_map = {code: i + 1 for i, code in enumerate(valid_codes)}

        next_open_df = self._today_df(next_date).set_index("stock_code")

        day_log: List[str] = [f"=== {today_str} ==="]

        # Risk status (based on T day)
        risk_on, risk_off_reason = self._risk_is_on(cur_date)
        if not risk_on:
            day_log.append(risk_off_reason)

        # 1) Execute SELL orders at T+1 open
        for order in [o for o in self.pending_orders if o["action"] == "sell"]:
            code = order["code"]
            shares = int(order["shares"])
            open_price = (
                float(next_open_df.at[code, "open"])
                if code in next_open_df.index and pd.notna(next_open_df.at[code, "open"])
                else None
            )
            if open_price and shares > 0:
                self.cash += shares * open_price
                pos = self.positions.get(code)
                if pos:
                    pnl = (open_price - pos.cost) * shares
                    self.trades.append(
                        Trade(
                            next_date.strftime("%Y-%m-%d"),
                            "SELL",
                            code,
                            self.name_map.get(code, ""),
                            shares,
                            open_price,
                            order.get("reason", ""),
                            float(pnl),
                        )
                    )
                    day_log.append(
                        f"卖出 {code}({self.name_map.get(code,'')}) {shares}股 @ {open_price:.2f}，盈亏:{pnl:.2f}，原因:{order.get('reason','')}"
                    )
                    del self.positions[code]
            else:
                day_log.append(f"卖出 {code}({self.name_map.get(code,'')}) 失败：无次日开盘价")

        # 2) Execute BUY orders at T+1 open
        # 若现金不足：自动按 lotSize 缩量到可成交（尽量不失败）
        for order in [o for o in self.pending_orders if o["action"] == "buy"]:
            code = order["code"]
            want_shares = int(order["shares"])
            open_price = (
                float(next_open_df.at[code, "open"])
                if code in next_open_df.index and pd.notna(next_open_df.at[code, "open"])
                else None
            )

            if not open_price or want_shares <= 0:
                day_log.append(f"买入 {code}({self.name_map.get(code,'')}) 失败：无次日开盘价")
                continue

            max_affordable = int(self.cash // (open_price + 1e-12))
            max_lot = (max_affordable // self.params.lotSize) * self.params.lotSize
            exec_shares = min(want_shares, max_lot)

            if exec_shares >= self.params.lotSize:
                cost = exec_shares * open_price
                self.cash -= cost
                buy_rank = order.get("buy_rank")
                self.positions[code] = Position(code, exec_shares, open_price, next_date, buy_rank, buy_rank)
                self.trades.append(Trade(next_date.strftime("%Y-%m-%d"), "BUY", code, self.name_map.get(code, ""), exec_shares, open_price))
                if exec_shares < want_shares:
                    day_log.append(f"买入 {code}({self.name_map.get(code,'')}) {exec_shares}股 @ {open_price:.2f}（自动缩量，原计划{want_shares}股）")
                else:
                    day_log.append(f"买入 {code}({self.name_map.get(code,'')}) {exec_shares}股 @ {open_price:.2f}")
            else:
                day_log.append(f"买入 {code}({self.name_map.get(code,'')}) 失败：现金不足（无法买入≥{self.params.lotSize}股）")

        self.pending_orders = []

        # 3) Generate new orders for T+1 open
        p = self.params
        codes_to_sell: List[str] = []
        sell_reasons: Dict[str, str] = {}

        if not risk_on:
            for code in list(self.positions.keys()):
                codes_to_sell.append(code)
                sell_reasons[code] = risk_off_reason or "风控空仓"
        else:
            for code, pos in list(self.positions.items()):
                cur_rank = rank_map.get(code)

                if cur_rank is not None:
                    pos.lowest_rank = cur_rank if pos.lowest_rank is None else min(pos.lowest_rank, cur_rank)

                # 跌出股票池：强制换出（不受 holdDays 限制）
                if code not in valid_codes:
                    codes_to_sell.append(code)
                    sell_reasons[code] = "因不符合选股规则被换出"
                    continue

                days_held = int((cur_date - pos.buy_date).days)

                # holdDays：解锁检查门槛（未到期不检查阈值）
                if days_held < p.holdDays:
                    continue

                reasons: List[str] = []
                if pos.buy_rank is not None and cur_rank is not None and (cur_rank - pos.buy_rank) >= p.rankBoost:
                    reasons.append(f"排名下降{cur_rank - pos.buy_rank}≥{p.rankBoost}")

                if reasons:
                    codes_to_sell.append(code)
                    sell_reasons[code] = ", ".join(reasons)

        for code in codes_to_sell:
            if code in self.positions:
                self.pending_orders.append({"action": "sell", "code": code, "shares": self.positions[code].shares, "reason": sell_reasons.get(code, "")})

        # 风控空仓时不新开仓
        if risk_on:
            # 估算总资产（按当日收盘估算市值）用于仓位/现金占比判断
            market_value_now = 0.0
            close_map = today_df.set_index("stock_code")["close"].to_dict()
            for code, pos in self.positions.items():
                px = close_map.get(code)
                if px is not None and not pd.isna(px):
                    market_value_now += pos.shares * float(px)
            total_assets_est = float(self.cash + market_value_now)

            holdings_after_sell = set(self.positions.keys()) - set(codes_to_sell)
            available_df = valid_df[~valid_df["stock_code"].isin(holdings_after_sell)]
            candidates = available_df["stock_code"].tolist()

            # ✅ 资金分配改为“尽量满仓”：以目标等权仓位为基准，现金多就允许临时超出 numStocks
            # 目标单仓资金（等权）：总资产 / numStocks
            target_amount = (total_assets_est / max(p.numStocks, 1)) if total_assets_est > 0 else 0.0

            planned_cash = float(self.cash)
            planned_count = int(len(holdings_after_sell))
            max_hold = int(max(p.numStocks, 1) * max(p.maxExtraHoldMultiple, 1))

            def cash_ratio(cash_v: float) -> float:
                return cash_v / max(total_assets_est, 1e-12)

            # 先补齐到 numStocks（若不足）
            i = 0
            while i < len(candidates) and planned_count < p.numStocks:
                code = candidates[i]
                i += 1
                px = float(close_map.get(code, np.nan))
                if not px or pd.isna(px) or px <= 0:
                    continue
                budget = min(target_amount, planned_cash * 0.99)
                shares = int((budget / px) // p.lotSize) * p.lotSize
                if shares >= p.lotSize:
                    self.pending_orders.append({"action": "buy", "code": code, "shares": shares, "buy_rank": rank_map.get(code)})
                    planned_cash -= shares * px
                    planned_count += 1

            # 再尽量把现金压到目标占比以内：允许临时超出持仓数（最多 numStocks * maxExtraHoldMultiple）
            while i < len(candidates) and planned_count < max_hold and cash_ratio(planned_cash) > p.targetCashRatio:
                code = candidates[i]
                i += 1
                px = float(close_map.get(code, np.nan))
                if not px or pd.isna(px) or px <= 0:
                    continue
                # 仍按“目标等权单仓资金”下单，让多余现金分散到更多股票上
                budget = min(target_amount, planned_cash * 0.99)
                shares = int((budget / px) // p.lotSize) * p.lotSize
                if shares >= p.lotSize:
                    self.pending_orders.append({"action": "buy", "code": code, "shares": shares, "buy_rank": rank_map.get(code)})
                    planned_cash -= shares * px
                    planned_count += 1
                else:
                    # 预算下不出一手，说明现金很少或价格很高，结束
                    break

            if cash_ratio(planned_cash) > p.targetCashRatio:
                day_log.append(f"提示：计划后现金占比仍为 {cash_ratio(planned_cash)*100:.1f}%（可能受一手/价格约束）")
            if planned_count > p.numStocks:
                day_log.append(f"提示：为尽量满仓，临时持仓数上限从 {p.numStocks} 扩展到 {planned_count}（封顶 {max_hold}）")

        # 4) mark-to-close
        market_value = 0.0
        for code, pos in self.positions.items():
            px = today_df.loc[today_df["stock_code"] == code, "close"]
            if len(px) > 0 and pd.notna(px.iloc[0]):
                market_value += pos.shares * float(px.iloc[0])

        total_assets = float(self.cash + market_value)
        day_log.append(f"现金: {self.cash:,.2f} 持仓市值: {market_value:,.2f} 总资产: {total_assets:,.2f}")

        payload = self._build_payload(cur_date, today_df, valid_df, rank_map, day_log)
        self.logs.append(payload["dailyLog"])
        self.idx += 1
        return payload

    def _mcap_to_yi(self, mcap_raw: float) -> Optional[float]:
        if mcap_raw is None or pd.isna(mcap_raw):
            return None
        # 若 total_mv 为“万元”，亿元=万元/1e4；若为“元”，亿元=元/1e8
        if self._mv_unit_is_wan:
            return float(mcap_raw) / 1e4
        return float(mcap_raw) / 1e8

    def _build_payload(self, cur_date: pd.Timestamp, today_df, valid_df, rank_map: Dict[str, int], day_log: List[str]) -> Dict[str, Any]:
        date_str = cur_date.strftime("%Y-%m-%d")
        positions_snapshot: List[Dict[str, Any]] = []

        if today_df is None:
            today_df = self._today_df(cur_date)

        mcap_map: Dict[str, Any] = {}
        if valid_df is not None and len(valid_df) > 0:
            mcap_map = valid_df.set_index("stock_code")["market_cap"].to_dict()

        for code, pos in self.positions.items():
            row = today_df[today_df["stock_code"] == code]
            open_px = float(row["open"].iloc[0]) if len(row) and pd.notna(row["open"].iloc[0]) else None
            close_px = float(row["close"].iloc[0]) if len(row) and pd.notna(row["close"].iloc[0]) else None

            mv = (pos.shares * close_px) if close_px is not None else 0.0
            pnl_pct = ((close_px - pos.cost) / pos.cost * 100.0) if close_px is not None and pos.cost else None
            days_held = int((cur_date - pos.buy_date).days)
            cur_rank = rank_map.get(code)

            mcap_raw = mcap_map.get(code)
            mcap_yi = self._mcap_to_yi(mcap_raw) if mcap_raw is not None else None

            positions_snapshot.append(
                {
                    "code": code,
                    "name": self.name_map.get(code, ""),
                    "shares": int(pos.shares),
                    "cost": float(pos.cost),
                    "open": open_px,
                    "close": close_px,
                    "marketValue": float(mv),
                    "mcapYi": mcap_yi,
                    "daysHeld": days_held,
                    "pnlPct": pnl_pct,
                    "buyRank": pos.buy_rank,
                    "curRank": cur_rank,
                    "lowestRank": pos.lowest_rank,
                }
            )

        positions_snapshot.sort(key=lambda x: (x["curRank"] if x["curRank"] is not None else 10**9))

        market_value_total = float(sum(p["marketValue"] for p in positions_snapshot))
        total_assets = float(self.cash + market_value_total)

        equity = [float(x["total_assets"]) for x in self.logs] + [total_assets]
        metrics = _compute_metrics(equity)

        daily_log = {
            "date": date_str,
            "cash": float(self.cash),
            "market_value": market_value_total,
            "total_assets": total_assets,
            "log": "\n".join(day_log),
        }

        return {
            "date": date_str,
            "done": self.done,
            "cash": float(self.cash),
            "marketValue": market_value_total,
            "totalAssets": total_assets,
            "metrics": metrics,
            "equityCurve": [{"date": d["date"], "equity": float(d["total_assets"])} for d in self.logs]
            + [{"date": date_str, "equity": total_assets}],
            "positionsSnapshot": positions_snapshot,
            "logText": daily_log["log"],
            "dailyLog": daily_log,
            "pendingOrders": self.pending_orders,
        }


def create_sim_state(sim_id: str, db_path: str, params: SimParams) -> SimState:
    prices_df = _read_prices(db_path, params.startDate, params.endDate)
    name_map = _read_name_map(db_path)

    all_dates = sorted(prices_df["date"].dropna().unique().tolist())
    if len(all_dates) < 2:
        raise ValueError("Not enough trading dates in the selected range (need at least 2).")

    return SimState(simId=sim_id, db_path=db_path, params=params, prices_df=prices_df, name_map=name_map, all_dates=all_dates)
