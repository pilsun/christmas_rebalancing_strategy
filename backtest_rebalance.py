"""
50:50 자산:현금 리밸런싱 백테스트
- 5가지 모드: monthly / quarterly / yearly / event10 / event20
- 현금 이자 0%
- 분수 주식 + 0.03% 수수료
"""
import pandas as pd
import numpy as np

COMMISSION_RATE = 0.0003
TARGET_STOCK_PCT = 0.50

EVENT_THRESHOLDS = {
    'event10': 0.05,   # 55:45 -> stock pct deviates 5%p
    'event20': 0.10,   # 60:40 -> stock pct deviates 10%p
}


def is_first_trading_day_of_month(idx, dates):
    if idx == 0: return True
    return dates[idx].month != dates[idx-1].month


def is_first_trading_day_of_quarter(idx, dates):
    if idx == 0: return True
    cur_q = (dates[idx].month - 1) // 3
    prev_q = (dates[idx-1].month - 1) // 3
    return cur_q != prev_q or dates[idx].year != dates[idx-1].year


def is_first_trading_day_of_year(idx, dates):
    if idx == 0: return True
    return dates[idx].year != dates[idx-1].year


def backtest_rebalance(prices, initial_capital, mode):
    """mode: 'monthly', 'quarterly', 'yearly', 'event10', 'event20'."""
    dates  = prices.index.to_list()
    closes = prices['Close'].astype(float).values
    n = len(dates)

    stock_value_target = initial_capital * TARGET_STOCK_PCT
    shares = stock_value_target / closes[0] / (1 + COMMISSION_RATE)
    spent  = shares * closes[0] * (1 + COMMISSION_RATE)
    cash   = initial_capital - spent

    equity     = np.zeros(n)
    stock_pct  = np.zeros(n)
    rebal_days = []
    n_rebal    = 0

    for i in range(n):
        close = closes[i]
        stock_value = shares * close
        total = cash + stock_value
        equity[i] = total
        stock_pct[i] = stock_value / total if total > 0 else 0

        do_rebal = False
        if i == 0:
            pass
        elif mode == 'monthly':
            do_rebal = is_first_trading_day_of_month(i, dates)
        elif mode == 'quarterly':
            do_rebal = is_first_trading_day_of_quarter(i, dates)
        elif mode == 'yearly':
            do_rebal = is_first_trading_day_of_year(i, dates)
        elif mode in EVENT_THRESHOLDS:
            do_rebal = abs(stock_pct[i] - 0.5) >= EVENT_THRESHOLDS[mode]

        if do_rebal:
            target_stock = total * TARGET_STOCK_PCT
            diff = target_stock - stock_value
            if abs(diff) > 0.01:
                if diff > 0:
                    buy_shares = diff / close / (1 + COMMISSION_RATE)
                    cost = buy_shares * close * (1 + COMMISSION_RATE)
                    shares += buy_shares
                    cash   -= cost
                else:
                    sell_shares = -diff / close
                    proceeds = sell_shares * close * (1 - COMMISSION_RATE)
                    shares -= sell_shares
                    cash   += proceeds
                stock_value = shares * close
                total = cash + stock_value
                equity[i] = total
                stock_pct[i] = stock_value / total if total > 0 else 0
                n_rebal += 1
                rebal_days.append(i)

    final = equity[-1]
    years = (dates[-1] - dates[0]).days / 365.25
    cagr = (final / initial_capital) ** (1/years) - 1 if years > 0 else 0
    peak = np.maximum.accumulate(equity)
    drawdown = equity / peak - 1
    mdd = drawdown.min()

    bh_eq = initial_capital * (closes / closes[0])
    bh_peak = np.maximum.accumulate(bh_eq)
    bh_mdd = (bh_eq / bh_peak - 1).min()
    bh_cagr = (closes[-1]/closes[0]) ** (1/years) - 1 if years > 0 else 0

    df = pd.DataFrame({'date': dates, 'eq': equity, 'bh': bh_eq}).set_index('date')
    yr_eq = df['eq'].resample('YE').last()
    yr_bh = df['bh'].resample('YE').last()
    yearly = {}
    prev_eq = initial_capital
    prev_bh = initial_capital
    for d in yr_eq.index:
        yearly[str(d.year)] = {
            'strategy': float(yr_eq.loc[d] / prev_eq - 1),
            'bh': float(yr_bh.loc[d] / prev_bh - 1),
        }
        prev_eq = yr_eq.loc[d]
        prev_bh = yr_bh.loc[d]

    return {
        'mode'           : mode,
        'initial_capital': initial_capital,
        'years'          : round(years, 2),
        'final_equity'   : round(final, 2),
        'total_return'   : round((final/initial_capital - 1)*100, 2),
        'cagr'           : round(cagr*100, 2),
        'mdd'            : round(mdd*100, 2),
        'n_rebalances'   : n_rebal,
        'bh_final'       : round(bh_eq[-1], 2),
        'bh_cagr'        : round(bh_cagr*100, 2),
        'bh_mdd'         : round(bh_mdd*100, 2),
        'dates'          : [str(d.date()) for d in dates],
        'equity_curve'   : [round(float(e), 2) for e in equity.tolist()],
        'bh_curve'       : [round(float(e), 2) for e in bh_eq.tolist()],
        'stock_pct_curve': [round(float(p)*100, 2) for p in stock_pct.tolist()],
        'rebal_days'     : rebal_days,
        'yearly'         : yearly,
    }
