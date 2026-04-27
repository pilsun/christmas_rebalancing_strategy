"""
무한매수법 V4.0 자동매매 전략 — 한국투자증권 (해외주식) API
============================================================

이 파일은 **참고용 스켈레톤**입니다. 실제 운용 전 반드시:
  1. 모의투자 계좌(VTS)로 충분히 검증
  2. 주문 체결/거부 로직, 시간대(서머타임), 환율, 수수료 등 검증
  3. 본인 책임으로 운용

요구사항:
  pip install requests pyyaml pandas

한국투자 OpenAPI 문서:
  https://apiportal.koreainvestment.com/

핵심 엔드포인트 (해외주식):
  - POST /uapi/oauth2/tokenP                       토큰 발급
  - POST /uapi/overseas-stock/v1/trading/order     해외주식 주문 (LOC, 지정가)
  - POST /uapi/overseas-stock/v1/trading/order-rvsecncl  주문 정정/취소
  - GET  /uapi/overseas-stock/v1/trading/inquire-balance 잔고
  - GET  /uapi/overseas-stock/v1/quotations/price        현재가
  - GET  /uapi/overseas-stock/v1/quotations/dailyprice   일봉

LOC 주문은 한국투자에서 일부 미국 거래소(나스닥)만 지원하며,
주문 구분 코드(ORD_DVSN)가 별도. 현재 V1.0 기준:
  - "00" 지정가
  - "31" LOO (Limit on Open)
  - "32" LOC (Limit on Close)
  - "34" MOC (Market on Close)

본 코드는 동작 흐름을 보여주는 골격이며, 실 매매에 사용하려면
반드시 본인 환경에 맞춰 수정·검증이 필요합니다.
"""
from __future__ import annotations
import os
import json
import time
import logging
import datetime as dt
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Literal, Optional

import requests
import yaml

# ── Config ──────────────────────────────────────────────────────
log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

CONFIG_PATH = Path("config.yaml")          # API 키 등 보관
STATE_PATH  = Path("state.json")           # 매매 상태 영속화

DEFAULT_CONFIG = """\
# 한국투자증권 OpenAPI 자격증명
# !!! 절대 git에 commit 하지 말 것 !!!
appkey: ""
appsecret: ""
account_no: ""           # 계좌번호 8자리-2자리 형식 ("12345678-01")
is_real: false           # true: 실거래, false: 모의투자(VTS)

# 전략 파라미터
ticker: "TQQQ"           # TQQQ 또는 SOXL
n_split: 40              # 20 또는 40
initial_principal: 20000 # 원금 (USD)
profit_pct: 0.15         # TQQQ 0.15 / SOXL 0.20
max_hold_pct_drop: 0.15  # 리버스 종료 기준 (TQQQ 0.15, SOXL 0.20)
"""


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        CONFIG_PATH.write_text(DEFAULT_CONFIG, encoding='utf-8')
        raise FileNotFoundError(f"config.yaml 생성됨. API 키를 채워넣으세요: {CONFIG_PATH}")
    return yaml.safe_load(CONFIG_PATH.read_text(encoding='utf-8'))


# ── Korea Investment API client ─────────────────────────────────
class KISClient:
    REAL_BASE = "https://openapi.koreainvestment.com:9443"
    VTS_BASE  = "https://openapivts.koreainvestment.com:29443"

    def __init__(self, cfg: dict):
        self.appkey    = cfg['appkey']
        self.appsecret = cfg['appsecret']
        self.account   = cfg['account_no']
        self.base_url  = self.REAL_BASE if cfg.get('is_real') else self.VTS_BASE
        self.is_real   = cfg.get('is_real', False)
        self.token: Optional[str] = None
        self.token_expiry: float = 0

    def _ensure_token(self):
        if self.token and time.time() < self.token_expiry - 60:
            return
        url = f"{self.base_url}/oauth2/tokenP"
        body = {
            "grant_type": "client_credentials",
            "appkey": self.appkey,
            "appsecret": self.appsecret,
        }
        r = requests.post(url, json=body, timeout=10)
        r.raise_for_status()
        data = r.json()
        self.token = data['access_token']
        # expires_in은 초 단위
        self.token_expiry = time.time() + int(data.get('expires_in', 86400))
        log.info(f"Token issued, expires in {data.get('expires_in')}s")

    def _headers(self, tr_id: str, hashkey: Optional[str] = None) -> dict:
        self._ensure_token()
        h = {
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.token}",
            "appkey": self.appkey,
            "appsecret": self.appsecret,
            "tr_id": tr_id,
        }
        if hashkey:
            h['hashkey'] = hashkey
        return h

    # -------- Quotes --------
    def get_price(self, symbol: str, exchange: str = "NASD") -> float:
        """현재가 조회 (해외주식)."""
        url = f"{self.base_url}/uapi/overseas-price/v1/quotations/price"
        params = {"AUTH": "", "EXCD": exchange, "SYMB": symbol}
        r = requests.get(url, headers=self._headers("HHDFS00000300"), params=params, timeout=10)
        r.raise_for_status()
        out = r.json().get('output', {})
        return float(out.get('last', 0))

    def get_daily_close(self, symbol: str, exchange: str = "NASD", days: int = 30) -> list[dict]:
        """일봉 (직전 N일 종가)."""
        url = f"{self.base_url}/uapi/overseas-price/v1/quotations/dailyprice"
        params = {"AUTH": "", "EXCD": exchange, "SYMB": symbol, "GUBN": "0", "BYMD": "", "MODP": "0"}
        r = requests.get(url, headers=self._headers("HHDFS76240000"), params=params, timeout=10)
        r.raise_for_status()
        return r.json().get('output2', [])[:days]

    # -------- Account --------
    def get_balance(self, exchange: str = "NASD") -> dict:
        """해외주식 잔고."""
        url = f"{self.base_url}/uapi/overseas-stock/v1/trading/inquire-balance"
        cano, prdt = self.account.split('-')
        params = {
            "CANO": cano, "ACNT_PRDT_CD": prdt,
            "OVRS_EXCG_CD": exchange, "TR_CRCY_CD": "USD",
            "CTX_AREA_FK200": "", "CTX_AREA_NK200": "",
        }
        tr_id = "TTTS3012R" if self.is_real else "VTTS3012R"
        r = requests.get(url, headers=self._headers(tr_id), params=params, timeout=10)
        r.raise_for_status()
        return r.json()

    # -------- Orders --------
    def place_order(self, symbol: str, qty: int, price: float, side: Literal['buy', 'sell'],
                    order_type: Literal['limit', 'loc', 'moc'] = 'loc',
                    exchange: str = "NASD") -> dict:
        """
        해외주식 주문.
        order_type: 'limit'(00) / 'loc'(32) / 'moc'(34)
        side:       'buy' or 'sell'
        """
        url = f"{self.base_url}/uapi/overseas-stock/v1/trading/order"
        cano, prdt = self.account.split('-')

        # tr_id (실거래 vs VTS)
        if side == 'buy':
            tr_id = ("TTTT1002U" if order_type == 'limit' else
                     "TTTT1006U" if order_type == 'loc' else
                     "TTTT1006U")  # MOC도 임시
            if not self.is_real:
                tr_id = "VTTT" + tr_id[4:]
        else:
            tr_id = ("TTTT1001U" if order_type == 'limit' else
                     "TTTT1005U" if order_type == 'loc' else
                     "TTTT1004U")  # MOC
            if not self.is_real:
                tr_id = "VTTT" + tr_id[4:]

        ord_dvsn = {'limit': '00', 'loc': '32', 'moc': '34'}[order_type]

        body = {
            "CANO": cano, "ACNT_PRDT_CD": prdt,
            "OVRS_EXCG_CD": exchange,
            "PDNO": symbol,
            "ORD_QTY": str(qty),
            "OVRS_ORD_UNPR": f"{price:.2f}",
            "ORD_SVR_DVSN_CD": "0",
            "ORD_DVSN": ord_dvsn,
        }
        r = requests.post(url, headers=self._headers(tr_id),
                          data=json.dumps(body), timeout=10)
        r.raise_for_status()
        log.info(f"Order placed: {side} {qty} {symbol} @ {price} ({order_type})")
        return r.json()

    def cancel_all_pending(self, symbol: str, exchange: str = "NASD"):
        """미체결 주문 일괄 취소 — 매일 시작 시 클린업용."""
        # 미체결 조회 → 각각 정정·취소 호출
        # 실제 구현은 inquire-nccs (미체결 조회) → order-rvsecncl 반복
        log.info(f"[stub] cancel pending orders for {symbol}")


# ── 무한매수법 V4.0 전략 상태 ────────────────────────────────────
@dataclass
class StrategyState:
    mode: Literal['normal', 'reverse'] = 'normal'
    T: float = 0.0
    avg_cost: float = 0.0
    shares: float = 0.0
    cash: float = 0.0                       # USD 잔고
    cycle_principal: float = 0.0           # 현재 사이클의 원금 (복리)
    last_5_closes: list[float] = field(default_factory=list)
    reverse_first_day: bool = False

    def save(self, path: Path = STATE_PATH):
        path.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding='utf-8')

    @classmethod
    def load(cls, path: Path = STATE_PATH) -> 'StrategyState':
        if path.exists():
            return cls(**json.loads(path.read_text(encoding='utf-8')))
        return cls()


def star_pct(ticker: str, n_split: int, T: float) -> float:
    """별% 공식 (소수점 비율로 반환)."""
    if ticker == 'TQQQ':
        return (15 - 1.5*T)/100 if n_split == 20 else (15 - 0.75*T)/100
    else:  # SOXL
        return (20 - 2*T)/100   if n_split == 20 else (20 - T)/100


def per_buy_amount(cash: float, n_split: int, T: float) -> float:
    """1회매수액 = 잔금 / (분할수 - T)."""
    denom = max(0.001, n_split - T)
    return cash / denom


# ── 일일 사이클 ─────────────────────────────────────────────────
class MuhanStrategy:
    def __init__(self, cfg: dict, kis: KISClient, state: StrategyState):
        self.cfg = cfg
        self.kis = kis
        self.state = state
        self.ticker  = cfg['ticker']
        self.n_split = int(cfg['n_split'])
        self.profit_pct = float(cfg['profit_pct'])
        self.max_drop   = float(cfg['max_hold_pct_drop'])

    def daily_run(self):
        """
        매일 한국시간 저녁 5시(서머타임) 또는 6시(비서머타임) 직후 호출.
        프리장 시작 시점에 모든 LOC + 지정가 주문을 걸어둠.
        """
        log.info(f"=== Daily run start: ticker={self.ticker} mode={self.state.mode} T={self.state.T:.2f}")

        # 1) 미체결 일괄 취소
        self.kis.cancel_all_pending(self.ticker)

        # 2) 잔고/평단/보유수량 갱신
        self._refresh_balance()

        # 3) 모드별 주문 산출 및 발주
        if self.state.mode == 'normal':
            self._run_normal()
        else:
            self._run_reverse()

        # 4) 상태 저장
        self.state.save()
        log.info("=== Daily run done")

    def _refresh_balance(self):
        """한투 API 잔고 조회 후 state 갱신."""
        bal = self.kis.get_balance()
        # output1: 보유종목 리스트, output2: 평가금/예수금 etc.
        for pos in bal.get('output1', []):
            if pos.get('ovrs_pdno') == self.ticker:
                self.state.shares   = float(pos.get('ovrs_cblc_qty', 0))
                self.state.avg_cost = float(pos.get('pchs_avg_pric', 0))
                break
        else:
            self.state.shares = 0
            self.state.avg_cost = 0
        self.state.cash = float(bal.get('output2', {}).get('frcr_dncl_amt1', 0))
        log.info(f"Balance: shares={self.state.shares} avg=${self.state.avg_cost:.2f} cash=${self.state.cash:.2f}")

    def _run_normal(self):
        """일반모드 매일 주문 산출."""
        s = self.state
        if s.shares <= 0:
            # 처음매수: 1회매수액으로 LOC 매수 (대략 +10~15% 위 가격)
            s.cycle_principal = max(s.cycle_principal, s.cash + s.shares * 0.0)
            buy_amt = s.cycle_principal / self.n_split
            cur_price = self.kis.get_price(self.ticker)
            target = cur_price * 1.12  # 10~15% 위
            qty = max(1, int(buy_amt / target))
            self.kis.place_order(self.ticker, qty, target, 'buy', 'loc')
            return

        # 별% 계산
        sp = star_pct(self.ticker, self.n_split, s.T)
        star_price = s.avg_cost * (1 + sp)
        buy_limit  = round(star_price - 0.01, 2)
        sell_loc   = round(star_price, 2)
        sell_lim   = round(s.avg_cost * (1 + self.profit_pct), 2)

        # 매도: 1/4은 별지점 LOC, 3/4은 평단+15/20% 지정가
        qty_quarter = max(1, int(s.shares / 4))
        qty_full    = max(0, int(s.shares - qty_quarter))
        self.kis.place_order(self.ticker, qty_quarter, sell_loc, 'sell', 'loc')
        if qty_full > 0:
            self.kis.place_order(self.ticker, qty_full, sell_lim, 'sell', 'limit')

        # 매수: 1회매수액 산출
        per_buy = per_buy_amount(s.cash, self.n_split, s.T)
        half_split = self.n_split / 2

        if s.T < half_split:
            # 전반전: 절반은 별지점, 절반은 평단
            half_amt = per_buy / 2
            qty1 = max(1, int(half_amt / buy_limit))
            qty2 = max(1, int(half_amt / s.avg_cost))
            self.kis.place_order(self.ticker, qty1, buy_limit, 'buy', 'loc')
            self.kis.place_order(self.ticker, qty2, s.avg_cost, 'buy', 'loc')
        else:
            # 후반전: 전체를 별지점
            qty = max(1, int(per_buy / buy_limit))
            self.kis.place_order(self.ticker, qty, buy_limit, 'buy', 'loc')

        log.info(f"Normal mode orders sent. T={s.T:.2f} 별점=${star_price:.2f}")

    def _run_reverse(self):
        """리버스모드 매일 주문 산출."""
        s = self.state

        # 직전 5거래일 종가 평균 = 별지점
        bars = self.kis.get_daily_close(self.ticker, days=5)
        closes = [float(b.get('clos', 0)) for b in bars[:5]]
        if len(closes) < 5:
            log.warning("리버스 별지점 계산용 데이터 부족, 스킵")
            return
        star = sum(closes) / 5
        sell_limit = round(star, 2)
        buy_limit  = round(star - 0.01, 2)

        if s.reverse_first_day:
            # 첫날: MOC 매도
            divisor = 10 if self.n_split == 20 else 20
            qty = int(s.shares / divisor)  # 자연수 내림
            if qty > 0:
                self.kis.place_order(self.ticker, qty, 0, 'sell', 'moc')
            s.reverse_first_day = False
        else:
            # 둘째날 이후: 별지점 위에 매도, 별지점 아래에 잔금/4 매수
            divisor = 10 if self.n_split == 20 else 20
            qty_sell = int(s.shares / divisor)
            if qty_sell > 0:
                self.kis.place_order(self.ticker, qty_sell, sell_limit, 'sell', 'loc')
            buy_amt = s.cash / 4
            qty_buy = max(1, int(buy_amt / buy_limit))
            if buy_amt > 0:
                self.kis.place_order(self.ticker, qty_buy, buy_limit, 'buy', 'loc')

        # 종료조건 체크는 다음날 _refresh_balance 후 _run_normal 진입 전에


# ── Entrypoint ──────────────────────────────────────────────────
def main():
    cfg = load_config()
    if not cfg.get('appkey'):
        raise SystemExit("config.yaml에 appkey 채워주세요.")
    kis = KISClient(cfg)
    state = StrategyState.load()
    if state.cycle_principal == 0:
        state.cycle_principal = float(cfg.get('initial_principal', 20000))

    strat = MuhanStrategy(cfg, kis, state)
    strat.daily_run()


if __name__ == "__main__":
    main()
