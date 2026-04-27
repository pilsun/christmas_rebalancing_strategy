"""
무한매수법 V4.0 백테스트 엔진
- 일반모드: 처음매수 / 전반전 / 후반전
- 리버스모드: 직전 5거래일 평균 별지점, 매도/쿼터매수
- 종료 시 복리 재시작 (cycle_principal = cash)

매도 우선순위 (각 거래일 종가 시점):
  1) 지정가 매도 (high >= avg_cost*(1+prof_pct))  → fill at limit, T *= 0.25
  2) LOC 별지점 매도 (close >= 별지점)            → fill at close, T *= 0.75
  3) LOC 매수 (close <= 매수점 = 별지점-0.01)      → fill at close, T += 1 or 0.5

전반전: 1회매수액의 절반을 별지점, 절반을 평단에 LOC 매수
후반전: 1회매수액 전체를 별지점에 LOC 매수
"""
import pandas as pd
import numpy as np

COMMISSION_RATE = 0.0003


def get_star_pct_func(ticker, n_split):
    """별% 공식 계수: TQQQ 20분할 (15-1.5T), 40분할 (15-0.75T) etc."""
    if ticker == 'TQQQ':
        if n_split == 20: return lambda t: (15 - 1.5*t) / 100.0
        else:             return lambda t: (15 - 0.75*t) / 100.0
    else:  # SOXL
        if n_split == 20: return lambda t: (20 - 2*t) / 100.0
        else:             return lambda t: (20 - t) / 100.0


def get_profit_pct(ticker):
    return 0.15 if ticker == 'TQQQ' else 0.20


def backtest_muhan(prices, initial_capital, ticker, n_split, include_reverse=True):
    closes = prices['Close'].astype(float).values
    highs  = prices['High'].astype(float).values
    dates  = prices.index.to_list()
    n = len(dates)

    star_pct_fn = get_star_pct_func(ticker, n_split)
    prof_pct    = get_profit_pct(ticker)
    half_split  = n_split / 2

    cash = initial_capital
    shares = 0.0
    avg_cost = 0.0
    T = 0.0
    mode = 'normal'
    cycle_principal = initial_capital

    equity = np.zeros(n)
    mode_arr = []
    n_buys = n_sells_loc = n_sells_lim = n_cycles = n_reverse_entries = 0

    for i in range(n):
        close = closes[i]
        high  = highs[i]

        if mode == 'normal':
            # ── Initial buy when shares == 0 ──────────────────
            if shares <= 0.0001:
                buy_amt = cycle_principal / n_split
                buy_amt = min(buy_amt, cash)
                if buy_amt > 0:
                    sh = buy_amt / close / (1 + COMMISSION_RATE)
                    cost = sh * close * (1 + COMMISSION_RATE)
                    if cost <= cash and sh > 0:
                        avg_cost = close
                        shares = sh
                        cash -= cost
                        T = 1.0
                        n_buys += 1
            else:
                # Existing position
                star_pct = star_pct_fn(T)
                star_price = avg_cost * (1 + star_pct)
                buy_limit  = star_price - 0.01
                sell_loc_limit  = star_price
                sell_lim_limit  = avg_cost * (1 + prof_pct)

                sold_lim = False

                # 1) 지정가매도: high >= sell_lim_limit
                if high >= sell_lim_limit:
                    qty = shares * 3 / 4
                    proceeds = qty * sell_lim_limit * (1 - COMMISSION_RATE)
                    cash += proceeds
                    shares -= qty
                    n_sells_lim += 1
                    sold_lim = True
                    T = T * 0.25
                    # avg_cost unchanged after sells

                # 2) LOC 매도: close >= 별지점
                if shares > 0.0001 and close >= sell_loc_limit:
                    qty = shares / 4
                    proceeds = qty * close * (1 - COMMISSION_RATE)
                    cash += proceeds
                    shares -= qty
                    n_sells_loc += 1
                    T = T * 0.75

                # 3) LOC 매수: close <= 매수점
                if cash > 0 and close <= buy_limit:
                    if T < half_split:
                        # 전반전
                        per_buy = cash / max(0.001, n_split - T)
                        half_amt = per_buy / 2
                        # 별지점 buy (close <= buy_limit, always in this branch)
                        bought = 0
                        # 별지점 매수
                        b1 = min(half_amt, cash)
                        sh1 = b1 / close / (1 + COMMISSION_RATE)
                        if sh1 > 0:
                            cost1 = sh1 * close * (1 + COMMISSION_RATE)
                            if cost1 <= cash:
                                cash -= cost1
                                avg_cost = (avg_cost * shares + close * sh1) / (shares + sh1)
                                shares += sh1
                                bought += b1
                        # 평단 매수: close <= avg_cost
                        if close <= avg_cost:
                            b2 = min(half_amt, cash)
                            sh2 = b2 / close / (1 + COMMISSION_RATE)
                            if sh2 > 0:
                                cost2 = sh2 * close * (1 + COMMISSION_RATE)
                                if cost2 <= cash:
                                    cash -= cost2
                                    avg_cost = (avg_cost * shares + close * sh2) / (shares + sh2)
                                    shares += sh2
                                    bought += b2
                        # T update
                        if bought > 0:
                            if bought >= per_buy * 0.99:
                                T = T + 1 if not sold_lim else T + 1
                            else:
                                T = T + 0.5 if not sold_lim else T + 0.5
                            n_buys += 1
                    else:
                        # 후반전: 별지점 매수만
                        per_buy = cash / max(0.001, n_split - T)
                        b = min(per_buy, cash)
                        sh = b / close / (1 + COMMISSION_RATE)
                        if sh > 0:
                            cost = sh * close * (1 + COMMISSION_RATE)
                            if cost <= cash:
                                cash -= cost
                                avg_cost = (avg_cost * shares + close * sh) / (shares + sh)
                                shares += sh
                                T += 1
                                n_buys += 1

                # ── Cycle termination ─────────────────────────────
                if shares < 0.0001:
                    shares = 0
                    avg_cost = 0
                    T = 0
                    cycle_principal = cash  # 복리
                    n_cycles += 1

                # ── Reverse mode trigger ──────────────────────────
                if include_reverse and T > n_split - 1 and shares > 0.0001:
                    mode = 'reverse'
                    n_reverse_entries += 1
                    reverse_first_day = True

        elif mode == 'reverse':
            # 별지점 = 직전 5거래일 종가 평균
            if i >= 5:
                star_price = closes[i-5:i].mean()
            else:
                star_price = close
            buy_limit  = star_price - 0.01
            sell_limit = star_price

            if 'reverse_first_day' in dir() and reverse_first_day:
                # 처음매도: MOC, 전체개수의 10등분(20분할) or 20등분(40분할), 자연수 내림
                divisor = 10 if n_split == 20 else 20
                qty = int(shares / divisor)  # 자연수 내림
                if qty > 0:
                    proceeds = qty * close * (1 - COMMISSION_RATE)
                    cash += proceeds
                    shares -= qty
                    # T 업데이트: 매도시 T × 0.9 (20분할) or × 0.95 (40분할)
                    T = T * (0.9 if n_split == 20 else 0.95)
                reverse_first_day = False
            else:
                # 매도 시도: close >= 별지점
                divisor = 10 if n_split == 20 else 20
                if close >= sell_limit:
                    qty = int(shares / divisor)
                    if qty > 0:
                        proceeds = qty * close * (1 - COMMISSION_RATE)
                        cash += proceeds
                        shares -= qty
                        T = T * (0.9 if n_split == 20 else 0.95)
                # 매수 시도: close <= 매수점, 잔금/4 만큼
                if close <= buy_limit and cash > 0:
                    buy_amt = cash / 4
                    sh = buy_amt / close / (1 + COMMISSION_RATE)
                    if sh > 0:
                        cost = sh * close * (1 + COMMISSION_RATE)
                        if cost <= cash:
                            cash -= cost
                            avg_cost = (avg_cost * shares + close * sh) / (shares + sh)
                            shares += sh
                            T = T + (n_split - T) * 0.25

            # ── Reverse termination: close >= avg_cost * (1 - 0.15 or 0.20) ──
            stop_pct = 0.15 if ticker == 'TQQQ' else 0.20
            if shares > 0.0001 and close >= avg_cost * (1 - stop_pct):
                mode = 'normal'

            # 보유 0 → 종료
            if shares < 0.0001:
                shares = 0
                avg_cost = 0
                T = 0
                cycle_principal = cash
                n_cycles += 1
                mode = 'normal'

        equity[i] = cash + shares * close
        mode_arr.append(mode)

    # Stats
    final = equity[-1]
    total_return = final / initial_capital - 1
    years = (dates[-1] - dates[0]).days / 365.25
    cagr = (final / initial_capital) ** (1/years) - 1 if years > 0 and final > 0 else 0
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
        'ticker': ticker, 'n_split': n_split,
        'initial_capital': initial_capital,
        'years': round(years, 2),
        'final_equity': round(final, 2),
        'total_return': round(total_return*100, 2),
        'cagr': round(cagr*100, 2),
        'mdd': round(mdd*100, 2),
        'n_buys': n_buys, 'n_sells_loc': n_sells_loc, 'n_sells_lim': n_sells_lim,
        'n_cycles': n_cycles, 'n_reverse_entries': n_reverse_entries,
        'bh_final': round(bh_eq[-1], 2),
        'bh_cagr': round(bh_cagr*100, 2),
        'bh_mdd': round(bh_mdd*100, 2),
        'bh_return': round((bh_eq[-1]/initial_capital - 1)*100, 2),
        'dates': [str(d.date()) for d in dates],
        'equity_curve': [round(float(e), 2) for e in equity.tolist()],
        'bh_curve': [round(float(e), 2) for e in bh_eq.tolist()],
        'yearly': yearly,
    }
