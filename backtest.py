"""
종사종팔4 (Jong-sa Jong-pal 4) Backtest Engine
Source: sangsookim01.tistory.com (CAGR 40% / MDD -35% / Win 80% claim)

Rules:
  a) Daily target = total capital / 10
  b) Buy at close for daily-target $; SKIP buy on any day a sell occurs (v4)
  c) Sell: LOC at buy_price * 1.027 (days t+1 ~ t+9)
  d) Stop: forced MOC sell on day t+10
  e) Compound: add 70% of past 20-10d realized profits to daily-target (v4)
"""
import pandas as pd
import numpy as np
import json

TARGET_PROFIT_PCT = 0.027
MAX_HOLD_DAYS     = 10
COMMISSION_RATE   = 0.0003
DIVISOR           = 10
COMPOUND_RATE     = 0.70
WINDOW_START      = 20
WINDOW_END        = 10


def backtest(prices, initial_capital, label="", fractional=True):
    dates  = prices.index.to_list()
    closes = prices['Close'].astype(float).values
    n = len(dates)

    cash = initial_capital
    daily_target = initial_capital / DIVISOR
    open_positions = []
    realized_pnl   = np.zeros(n)
    equity         = np.zeros(n)
    daily_target_arr = np.zeros(n)
    cash_arr       = np.zeros(n)
    no_buy_days = buy_days = 0
    trades = []

    for i in range(n):
        close = closes[i]
        sells_today = False
        day_pnl = 0.0

        kept = []
        for pos in open_positions:
            age = i - pos['buy_idx']
            sold = False
            sell_price = None
            reason = None
            if age >= MAX_HOLD_DAYS:
                sell_price, reason, sold = close, 'stop_loss', True
            elif age >= 1 and close >= pos['target_price']:
                sell_price, reason, sold = close, 'profit', True

            if sold:
                shares = pos['shares']
                gross  = sell_price * shares
                commission = gross * COMMISSION_RATE
                cash += gross - commission
                pnl = (sell_price - pos['buy_price']) * shares - commission - pos['buy_commission']
                trades.append({
                    'buy_date'  : str(dates[pos['buy_idx']].date()),
                    'sell_date' : str(dates[i].date()),
                    'buy_price' : round(pos['buy_price'], 4),
                    'sell_price': round(sell_price, 4),
                    'shares'    : shares,
                    'pnl'       : round(pnl, 2),
                    'pnl_pct'   : round((sell_price/pos['buy_price'] - 1) * 100, 3),
                    'reason'    : reason,
                    'hold_days' : age,
                })
                day_pnl += pnl
                sells_today = True
            else:
                kept.append(pos)
        open_positions = kept
        realized_pnl[i] = day_pnl

        if i >= WINDOW_START:
            window_profit = realized_pnl[i - WINDOW_START : i - WINDOW_END].sum()
            if window_profit > 0:
                daily_target += (window_profit * COMPOUND_RATE) / WINDOW_END

        if not sells_today and cash > 0:
            buy_amount = min(daily_target, cash)
            if fractional:
                shares = round(buy_amount / close / (1 + COMMISSION_RATE), 4)
            else:
                shares = int(buy_amount / close)
            if shares > 0:
                gross = shares * close
                commission = gross * COMMISSION_RATE
                # By construction: gross + commission == buy_amount (mathematically).
                # Floating point may diverge by ~1e-13 at higher scales, so deduct
                # buy_amount directly to keep results strictly capital-linear.
                cash -= buy_amount
                open_positions.append({
                    'buy_idx'        : i,
                    'buy_price'      : close,
                    'target_price'   : close * (1 + TARGET_PROFIT_PCT),
                    'shares'         : shares,
                    'buy_commission' : commission,
                })
                buy_days += 1
        else:
            if sells_today:
                no_buy_days += 1

        position_value = sum(p['shares'] * close for p in open_positions)
        equity[i] = cash + position_value
        daily_target_arr[i] = daily_target
        cash_arr[i] = cash

    final_equity = equity[-1]
    total_return = final_equity / initial_capital - 1
    years = (dates[-1] - dates[0]).days / 365.25
    cagr = (final_equity / initial_capital) ** (1 / years) - 1 if years > 0 and final_equity > 0 else 0

    peak = np.maximum.accumulate(equity)
    drawdown = (equity / peak) - 1
    mdd = drawdown.min()

    n_trades = len(trades)
    if n_trades:
        wins = [t for t in trades if t['pnl'] > 0]
        win_rate = len(wins) / n_trades
        total_pnl = sum(t['pnl'] for t in trades)
        avg_pnl = total_pnl / n_trades
        n_profit = sum(1 for t in trades if t['reason'] == 'profit')
        n_stop   = sum(1 for t in trades if t['reason'] == 'stop_loss')
        avg_hold = sum(t['hold_days'] for t in trades) / n_trades
    else:
        win_rate = avg_pnl = total_pnl = avg_hold = 0
        n_profit = n_stop = 0

    bh_return = closes[-1] / closes[0] - 1
    bh_cagr = (closes[-1] / closes[0]) ** (1 / years) - 1 if years > 0 else 0
    bh_eq = initial_capital * (closes / closes[0])
    bh_peak = np.maximum.accumulate(bh_eq)
    bh_mdd = ((bh_eq / bh_peak) - 1).min()

    df = pd.DataFrame({'date': dates, 'equity': equity, 'soxl': closes}).set_index('date')
    yearly = df['equity'].resample('YE').last().pct_change()
    if not yearly.empty:
        first = df['equity'].resample('YE').last().iloc[0] / initial_capital - 1
        yearly.iloc[0] = first
    yearly_soxl = df['soxl'].resample('YE').last().pct_change()
    if not yearly_soxl.empty:
        yearly_soxl.iloc[0] = df['soxl'].resample('YE').last().iloc[0] / closes[0] - 1
    yearly_dict = {str(d.year): {'strategy': float(yearly.loc[d]) if pd.notna(yearly.loc[d]) else 0,
                                  'soxl': float(yearly_soxl.loc[d]) if pd.notna(yearly_soxl.loc[d]) else 0}
                   for d in yearly.index}

    return {
        'label'             : label,
        'initial_capital'   : initial_capital,
        'start_date'        : str(dates[0].date()),
        'end_date'          : str(dates[-1].date()),
        'years'             : round(years, 2),
        'final_equity'      : round(final_equity, 2),
        'total_return'      : round(total_return * 100, 2),
        'cagr'              : round(cagr * 100, 2),
        'mdd'               : round(mdd * 100, 2),
        'n_trades'          : n_trades,
        'n_profit'          : n_profit,
        'n_stop'            : n_stop,
        'win_rate'          : round(win_rate * 100, 2),
        'avg_pnl'           : round(avg_pnl, 2),
        'total_pnl'         : round(total_pnl, 2),
        'avg_hold_days'     : round(avg_hold, 2),
        'no_buy_days'       : no_buy_days,
        'buy_days'          : buy_days,
        'total_days'        : n,
        'final_daily_target': round(daily_target, 2),
        'bh_return'         : round(bh_return * 100, 2),
        'bh_cagr'           : round(bh_cagr * 100, 2),
        'bh_mdd'            : round(bh_mdd * 100, 2),
        'equity_curve'      : [round(e, 2) for e in equity.tolist()],
        'soxl_curve'        : [round(c, 4) for c in closes.tolist()],
        'dates'             : [str(d.date()) for d in dates],
        'yearly'            : yearly_dict,
    }


def load_prices(csv_path):
    df = pd.read_csv(csv_path, skiprows=[1, 2], index_col=0, parse_dates=True)
    df.index.name = 'Date'
    return df


if __name__ == "__main__":
    tickers = {
        'SOXL': ('soxl_raw.csv', '2010-03-11'),
        'TQQQ': ('tqqq_raw.csv', '2010-02-11'),
    }
    capitals = [10_000, 20_000, 50_000, 80_000, 100_000]

    all_results = {}
    for ticker, (csv_path, inception) in tickers.items():
        prices = load_prices(csv_path)
        msg = f"\n=== {ticker}: {len(prices)} rows, {prices.index[0].date()} -> {prices.index[-1].date()}"
        print(msg)
        all_results[ticker] = {}
        for cap in capitals:
            all_results[ticker][cap] = []
            periods = [
                ('2010-2014', inception, '2014-12-31'),
                ('2015-2019', '2015-01-01', '2019-12-31'),
                ('2020-2024', '2020-01-01', '2024-12-31'),
                ('2010-2024 (full)', inception, '2024-12-31'),
            ]
            for label, s, e in periods:
                sub = prices.loc[s:e]
                if len(sub) < 30:
                    continue
                r = backtest(sub, cap, label)
                r['ticker'] = ticker
                line = f"  [${cap:>7,}] {label:18s} CAGR {r['cagr']:>6.2f}%  MDD {r['mdd']:>6.2f}%  Win {r['win_rate']:.1f}%  Trades {r['n_trades']:>3d}  Final ${r['final_equity']:,.0f}"
                print(line)
                all_results[ticker][cap].append(r)

    out = {tkr: {str(k): v for k, v in caps.items()} for tkr, caps in all_results.items()}
    with open('results.json', 'w') as f:
        json.dump(out, f)
    print("Wrote results.json")
