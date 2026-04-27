"""
Run the strategy for many monthly start dates (end fixed at 2024-12-31).
Embeds compact per-start results for the slider UI.
"""
import pandas as pd
import json
from backtest import backtest, load_prices

TICKERS = {
    'SOXL': ('soxl_raw.csv', '2010-03-11'),
    'TQQQ': ('tqqq_raw.csv', '2010-02-11'),
}
CAPITALS = [10_000, 20_000, 50_000, 80_000, 100_000]
END_DATE = '2024-12-31'
MIN_BACKTEST_DAYS = 180

all_starts = pd.date_range('2010-02-01', '2023-12-01', freq='MS')

slider = {}
print(f"Running {len(all_starts)} months x {len(TICKERS)} tickers x {len(CAPITALS)} capitals")

for ticker, (csv_path, inception) in TICKERS.items():
    prices = load_prices(csv_path)
    inception_ts = pd.Timestamp(inception)
    slider[ticker] = {}
    for cap in CAPITALS:
        runs = []
        for start in all_starts:
            sd = max(start, inception_ts)
            sub = prices.loc[sd:END_DATE]
            if len(sub) < MIN_BACKTEST_DAYS:
                continue
            r = backtest(sub, cap, label=str(sd.date()))
            ds = 21
            slim = {
                'start_date'   : str(sub.index[0].date()),
                'years'        : r['years'],
                'final_equity' : r['final_equity'],
                'total_return' : r['total_return'],
                'cagr'         : r['cagr'],
                'mdd'          : r['mdd'],
                'win_rate'     : r['win_rate'],
                'n_trades'     : r['n_trades'],
                'bh_cagr'      : r['bh_cagr'],
                'bh_mdd'       : r['bh_mdd'],
                'bh_return'    : r['bh_return'],
                'bh_final'     : round(cap * (1 + r['bh_return']/100), 2),
                'ds_dates'     : r['dates'][::ds],
                'ds_equity'    : r['equity_curve'][::ds],
                'ds_under'     : r['soxl_curve'][::ds],
            }
            runs.append(slim)
        slider[ticker][str(cap)] = runs
        print(f"  {ticker} ${cap:,}: {len(runs)} runs")

with open('slider_results.json', 'w') as f:
    json.dump(slider, f)
print("Wrote slider_results.json")
