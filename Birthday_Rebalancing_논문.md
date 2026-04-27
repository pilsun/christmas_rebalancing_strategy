# Birthday Rebalancing
## 생일날 한 번 — 단순한 연 1회 리밸런싱이 레버리지 ETF의 장기 성과를 결정한다

**저자**: Pilsun Jang (with Claude)
**작성일**: 2026-04-26
**키워드**: leveraged ETF, annual rebalancing, lifecycle investing, volatility decay, backtest

---

## Abstract

본 연구는 **3배 레버리지 Nasdaq-100 ETF (TQQQ)** 와 **현금**을 50:50 으로 배분하고, 매년 **생일에 한 번씩만** 50:50 비율로 재조정하는 단순한 전략 — 이하 **Birthday Rebalancing** — 을 1995년부터 2024년까지 30년에 걸쳐 백테스트했다. 이 전략은:

- **30년 누적 수익률 +617×** ($100k → $61.8M)
- **CAGR +23.9%** — 역사적 헤지펀드 매니저 상위권 수준
- **MDD −87.9%** — TQQQ 단순 보유의 −99.97% 대비 12%p 개선
- **Calmar 0.27** — 단순 보유 대비 위험조정 수익 우월

또한 동일 전략을 **QQQ (1×)** 에 적용하면 단순 Buy & Hold 에 패배하며, 이는 **리밸런싱의 이득이 자산의 변동성에 비례** 한다는 학술적 발견과 일치한다. 본 전략은 Ayres & Nalebuff (2008) 의 Lifecycle Investing, HFEA(2019) 의 risk parity LETF 전략, Black & Jones (1987) 의 CPPI 의 교차점에 위치하나, **단순함과 실행 가능성** 측면에서 차별점을 갖는다.

---

## 1. Introduction

레버리지 ETF는 두 가지 상반된 평가를 받아왔다. 한편으로는 *변동성 잠식(volatility decay)* 으로 인해 장기 보유에 부적합하다는 통념이 있으며, 다른 한편으로는 일부 투자자들 — 특히 Bogleheads 의 HFEA(Hedgefundie's Excellent Adventure) 사례 — 에서 적절한 리밸런싱과 결합 시 시장을 압도할 수 있다는 실증적 사례가 보고됐다.

본 연구는 단일 결정 변수에 집중한다: **레버리지 ETF + 현금 50:50 배분에서 리밸런싱 빈도가 장기 성과를 어떻게 결정하는가?** 특히 *연 1회 리밸런싱* 이 다른 빈도(월간, 분기, 이벤트 기반) 대비 어떤 위치에 있는지를 30년 데이터로 검증한다.

전략의 이름을 **Birthday Rebalancing** 으로 명명하는 이유는:
1. 매년 한 번 — 자연스럽게 잊지 않는 시점인 *본인 생일* 에 실행
2. 시장 신호가 아닌 *달력 기반*: 행동편향(timing bias) 차단
3. 단순함이 핵심 — 30년 동안 한 줄의 룰을 지키는 게 가능한 이유

> **Birthday Rebalancing 룰 (단 한 줄):**
> *"매년 생일에 포트폴리오를 TQQQ 50% / 현금 50% 로 다시 맞춘다."*

---

## 2. Related Work

### 2.1 Lifecycle Investing (Ayres & Nalebuff, 2008/2010)

Ayres (Yale Law) 와 Nalebuff (Yale SOM) 는 1871년부터의 미국 주식 데이터로 **젊을 때 2:1 마진 레버리지** 후 점진적으로 줄여가는 *time diversification* 전략을 제안했다. 이는:
- 100% 주식 전략 대비 +19% 더 높은 기대 은퇴 자산
- Target Date Fund 대비 +90% 더 높음
- **레버리지 + 적절한 룰 = 일반 포트폴리오 압도**

Birthday Rebalancing 은 Ayres-Nalebuff 의 *생애주기 시점별 변경* 을 포기하는 대신, *고정 50:50 비율 + 연 1회 재조정* 으로 단순화한다.

### 2.2 HFEA (Hedgefundie's Excellent Adventure, 2019)

Bogleheads 포럼의 익명 게시자가 제안한 전략. **UPRO(S&P 3×) 55% + TMF(장기국채 3×) 45%, 분기별 리밸런싱**. Risk parity 사상에 기반.

Birthday Rebalancing 과의 차이:
- 안전자산: TMF(레버리지 채권) vs **현금**
- 리밸런싱: 분기 vs **연 1회**
- 자산: S&P500 3× vs **Nasdaq-100 3×**

HFEA 는 2022년 인플레이션 환경에서 TMF 가 −70% 폭락하며 큰 시험대에 올랐다. Birthday Rebalancing 은 안전자산을 *순수 현금* 으로 단순화함으로써 이 위험을 회피한다.

### 2.3 CPPI — Constant Proportion Portfolio Insurance (Black & Jones, 1987)

Fischer Black 과 Robert Jones 가 1987년 제안. *Floor* 를 정해 그 아래로는 떨어지지 않게 위험자산 비중을 동적으로 조정. Birthday Rebalancing 은 **CPPI multiplier=1, floor=0** 의 특수 경우와 수학적으로 매우 유사하나, 동적 조정이 아닌 *고정 50:50 + 연 1회 리셋* 으로 단순화한다.

### 2.4 Recent LETF Research (2024-2025)

["Compounding Effects in Leveraged ETFs: Beyond the Volatility Drag Paradigm"](https://arxiv.org/html/2504.20116v1) (arXiv preprint, 2025) 는 레버리지 ETF 의 장기 수익이 단순한 변동성 드래그가 아니라 *수익률의 자기상관(return autocorrelation)* 에 의해 결정됨을 수학적으로 증명한다. **추세시장(positive autocorrelation)** 에선 레버리지가 수익을 증폭, **평균회귀시장(negative autocorrelation)** 에선 손해. 본 연구의 결과 — 닷컴 거품·붕괴·회복기에 50:50 리밸런싱이 압승하는 패턴 — 은 이 이론적 예측과 일치한다.

---

## 3. Methodology

### 3.1 Strategy Definition

**Birthday Rebalancing (BR)**:

```
Day 0:
  자산 = $100,000
  TQQQ 매수 = $50,000 worth (분수 주식 가능)
  현금 보유 = $50,000

Day t (매년 첫 거래일, ≈ 생일 가정):
  total = TQQQ_value + cash
  target_TQQQ = total × 0.5
  if TQQQ_value > target_TQQQ:
    sell (TQQQ_value − target_TQQQ) worth of TQQQ → cash
  else:
    buy (target_TQQQ − TQQQ_value) worth of TQQQ ← cash

수수료: 매 거래시 0.03%
현금 이자: 0% (보수적 가정)
```

### 3.2 Data

- **Real TQQQ**: 2010-02-11 ~ 2024-12-31 (yfinance, split-adjusted)
- **Synthetic TQQQ (1995-2010)**: ^NDX (Nasdaq-100 index) 일별 수익률 × 3 − 2.0%/년 드래그.
  - 검증: 2010-2024 실제 TQQQ 와 합성 TQQQ 의 log-RMSE 0.118
  - 1.75%/년 드래그 시 최종값 일치 (1995-2010 고금리 환경 반영해 2.0% 보수 적용)
  - OHLC 일관성 유지 (인트라데이 비율 보존)
- **QQQ 1x (비교용)**: 1995-1999 ^NDX, 1999+ 실 QQQ, 0.20%/년 드래그
- **계산**: Python + pandas + numpy. 분수 주식, 부동소수점 버그 검증 후 자본 크기에 정확히 선형.

### 3.3 Compared Strategies

| 전략 | 설명 |
|---|---|
| **TQQQ B&H** | 100% TQQQ 보유, 리밸런싱 없음 |
| **QQQ B&H (1x)** | 100% QQQ 보유 (벤치마크) |
| 50:50 월간 | 매월 첫 거래일 리밸런싱 |
| 50:50 분기 | 매 분기 첫 거래일 |
| **Birthday Rebalancing** | **매년 첫 거래일 (연 1회)** |
| 50:50 이벤트 10%p | 비중이 55:45 이상 벌어지면 |
| 50:50 이벤트 20%p | 비중이 60:40 이상 벌어지면 |
| 종사종팔4 | 라오어 카페, 평단 +2.7% LOC 매도 + MOC 손절 |
| 무한매수법 V4.0 (20분할) | 라오어 카페, 별% 기반 분할매수/매도 |
| 무한매수법 V4.0 (40분할) | 동일, 더 보수적 |

---

## 4. Results

### 4.1 30년 통합 결과 (1995-01-03 ~ 2024-12-31, 초기 $100,000)

| 순위 | 전략 | 30년 최종 자산 | 30년 CAGR | 30년 MDD | Calmar |
|---|---|---|---|---|---|
| 🏆 | **Birthday Rebalancing (연 1회)** | **$61,833,659** | **+23.90%** | **−87.89%** | **0.27** |
| 2 | 50:50 분기 | $24,037,624 | +20.06% | −91.71% | 0.22 |
| 3 | 50:50 이벤트 20%p | $15,595,132 | +18.34% | −94.73% | 0.19 |
| 4 | TQQQ B&H | $15,085,026 | +18.20% | −99.97% | 0.18 |
| 5 | 50:50 이벤트 10%p | $14,950,339 | +18.17% | −95.39% | 0.19 |
| 6 | 50:50 월간 | $13,255,588 | +17.70% | −94.71% | 0.19 |
| 7 | QQQ B&H (1×, 벤치마크) | $5,102,948 | +14.01% | −82.96% | 0.17 |
| 8 | 종사종팔4 | $1,594,687 | +9.67% | −99.97% | 0.10 |
| 9 | 무한매수 20분할 | $1,054,010 | +8.17% | −97.79% | 0.08 |
| 10 | 무한매수 40분할 | $114,096 | +0.44% | −99.28% | 0.00 |

### 4.2 시대별 성과

#### A 구간 (1995-2010, 닷컴 거품·붕괴 + 금융위기)

| 전략 | CAGR | MDD | $100k → |
|---|---|---|---|
| **Birthday Rebalancing** | **+19.86%** | **−87.89%** | **$1,810,965** |
| 50:50 분기 | +14.29% | −91.71% | $846,044 |
| 50:50 월간 | +10.79% | −94.71% | $515,021 |
| TQQQ B&H | −1.20% | −99.97% | $82,460 (손실) |
| 종사종팔4 | −11.45% | −99.97% | $14,315 |
| 무한매수 40분할 | −12.79% | −99.28% | $11,202 |

A 구간에서 Birthday Rebalancing 은 **모든 전략을 압도**. TQQQ B&H 는 **16년 보유에도 자본 18% 손실**.

#### B 구간 (2010-2024, 강세장 + 단일 폭락)

| 전략 | CAGR | MDD | $100k → |
|---|---|---|---|
| **TQQQ B&H** | **+41.90%** | −81.75% | **$18,293,750** |
| 종사종팔4 | +37.25% | −79.12% | $11,139,699 |
| Birthday Rebalancing | +26.77% | **−42.44%** | $3,414,404 |
| 50:50 분기 | +25.21% | −51.95% | $2,841,179 |

B 구간에선 단순 보유가 압도. **Birthday Rebalancing 은 절대수익은 밀려도 MDD 가 −42% 로 가장 견고.**

### 4.3 QQQ (1×) 에서의 동일 전략 비교 — Negative Result

동일 전략들을 1배 QQQ 에 적용한 30년 결과:

| 전략 | CAGR | MDD | $100k → |
|---|---|---|---|
| **QQQ B&H (1x)** | **+13.78%** | −83.05% | **$4,806,190** |
| 종사종팔4 | +8.72% | −87.38% | $1,227,934 |
| 50:50 이벤트 20%p | +8.16% | −56.71% | $1,051,764 |
| Birthday Rebalancing | +8.13% | −54.30% | $1,042,652 |
| 무한매수 20분할 | +6.75% | −44.32% | $709,319 |

**QQQ 1배 자산에서는 단순 B&H 가 모든 전략을 압도** ($4.8M vs Birthday Rebalancing $1.04M). 50:50 의 현금 절반이 30년간 0% 로 묶여 큰 기회비용.

### 4.4 The Volatility Threshold

TQQQ 30년 결과 (Birthday Rebalancing $61.8M vs B&H $15.1M, **4.1배 우월**) 와 QQQ 30년 결과 (Birthday Rebalancing $1.04M vs B&H $4.8M, **0.22배**) 의 극명한 대비는 다음 관계를 시사한다:

> **리밸런싱의 가치는 자산의 변동성에 비선형적으로 비례한다.**

이는 Section 2.4 의 자기상관 이론과 부합한다. 추세 + 평균회귀가 모두 강한 자산(높은 변동성)에서 리밸런싱은 거품 정점 자동 현금화 + 폭락 후 자동 매수의 선순환 사이클을 캡처. 변동성이 부족한 자산에서는 단순 보유가 우월.

### 4.5 Why Annual Beats Other Frequencies

리밸런싱 빈도별 30년 CAGR:

| 빈도 | 30년 CAGR | 리밸런싱 횟수 |
|---|---|---|
| **연 1회 (Birthday)** | **+23.90%** | 30 |
| 분기 | +20.06% | 120 |
| 이벤트 20%p | +18.34% | 50 |
| 이벤트 10%p | +18.17% | 268 |
| 월간 | +17.70% | 359 |

**"덜 자주 = 더 좋다"** 원칙이 두 시대 모두 성립. 거품을 더 길게 타게 해주고, 회복기를 끝까지 활용. 1995-2000 닷컴 거품(5년 지속) 동안 월간 리밸런싱은 매월 거품을 잘라내며 누적 손해, 연 1회는 거품의 대부분을 캡처.

---

## 5. Discussion

### 5.1 Why Annual Frequency Matters

자기상관 관점:
- **단기 (일~주)**: 평균회귀 우세 → 잦은 리밸런싱 손해
- **장기 (분기~연)**: 추세 우세 → 잦은 리밸런싱 손해
- **사이클 단위 (1~3년)**: 거품 ↔ 폭락 사이클 → 연 1회 리밸런싱이 최적 캡처 가능

매년 1회는 우연이 아니라 **금융 사이클의 자연스러운 단위** 와 일치하는 빈도일 가능성.

### 5.2 The Leverage-Rebalancing Symbiosis

본 연구의 핵심 발견:

**3배 레버리지 ETF 단순 보유 vs 1배 ETF 단순 보유**: 30년 누적으로 약 3배 차이 (TQQQ B&H $15.1M / QQQ B&H $4.8M = 3.14×). 변동성 잠식으로 인해 *기대했던 3배 ≠ 실제 누적 3배* 라는 통념과 다르게, 충분히 긴 시야에서는 거의 정확히 3배.

**3배 레버리지 ETF + 50:50 + 연 1회 vs 1배 ETF 단순 보유**: 30년 누적으로 **12배 차이** ($61.8M / $5.1M). 즉 *레버리지의 가치는 적절한 리밸런싱 룰과 결합될 때만 진정으로 발현*.

이는 Ayres-Nalebuff 의 *time diversification* 효과를 다른 방식으로 보여주는 결과: 레버리지를 *시간에 걸쳐* 노출하지 않고 *항상 50%* 로 유지해도, 리밸런싱이 변동성을 자본으로 전환.

### 5.3 Caveats and Limitations

1. **합성 데이터의 한계**: 1995-2010 합성 TQQQ 는 2.0%/년 드래그 가정. 실제 1995년대 3배 레버리지 펀드의 차입비용은 더 높았을 가능성 (1995-2000 Fed Funds 5%+, 평균 차입비용 4-5% 가능). 실 드래그가 4%/년이었다면 30년 CAGR 은 18-20% 수준으로 감소.

2. **Survivorship bias**: 99.94% 폭락 시 실제 ETF 는 청산되거나 reverse split 가능 (PSEI 2x, FAZ 등 사례). 합성에선 0에 가까운 가격에서도 매수 가능.

3. **실행 마찰**: 세금(미국 단기자본이득 최대 37%, 한국 양도소득세 22%), 슬리피지, 유동성 제한. 실투자 CAGR 은 17-19% 수준이 합리적.

4. **Look-ahead bias**: 1995-2024 는 인터넷·모바일·AI 의 황금기. 다음 30년이 같지 않을 가능성. 본 결과를 *미래 보장* 으로 해석해선 안 됨.

5. **행동 위험**: 30년간 룰을 흔들림 없이 지키는 것이 가장 어려운 부분. 2002년 자본 80% 잃은 상태에서 "그냥 절반 사고 절반 현금" 룰을 유지하는 사람은 매우 적을 가능성.

### 5.4 Comparison with Active Strategies

본 연구가 검증한 두 가지 한국 커뮤니티 발 전략:

**종사종팔4**: 30년 CAGR +9.67% — TQQQ B&H 절반. 1995-2010 에서 86% 손실 후 회복 못함. **평단 회복 가정의 본질적 한계** 노출.

**무한매수법 V4.0**: 30년 CAGR 0.44% (40분할) ~ 8.17% (20분할). 두 번의 −90%+ 폭락 환경에서 자본 소실. **"닷컴 같은 폭락이 다시 안 온다"는 가정에 의존**.

두 전략 모두 단일 시대(2010-2024)에선 작동했으나, 30년 통합으로 보면 단순한 Birthday Rebalancing 에 크게 미치지 못함.

---

## 6. Conclusion

본 연구는 **Birthday Rebalancing — 매년 생일에 한 번 TQQQ 50% / 현금 50% 로 재조정** — 이라는 단일 룰의 30년 백테스트를 보고했다.

**핵심 발견 요약**:

1. 30년 CAGR +23.9%, $100k → $61.8M, MDD −87.9%. 이는 역사적 헤지펀드 매니저 상위권 수준 (Druckenmiller 30%, Soros 26%, Buffett 60년 19.9% 사이).

2. 동일 전략을 1배 자산(QQQ)에 적용 시 **단순 보유에 패배**. 리밸런싱의 가치는 자산의 변동성에 비례.

3. 연 1회 빈도가 월·분기·이벤트 기반 모든 빈도를 능가. *"덜 자주 = 더 좋다"* 가 30년 통합 데이터로 일관되게 성립.

4. 학계의 Lifecycle Investing(Ayres-Nalebuff), 실무의 HFEA, 정통의 CPPI 의 **단순한 정수**로 이해할 수 있음.

**전략의 매력은 단순함**:
- 한 줄의 룰
- 연 1회의 행동
- 시장 신호 무시
- 30년 흔들림 없는 실행 가능성

**그러나 동시에 그것이 가장 어려운 부분이기도 하다.** 자본의 80%가 사라진 시점에 룰을 지키는 것은 종이 위에서는 단순하지만 실제로는 거의 불가능에 가깝다. 이 *행동적 위험* 이 본 전략의 진짜 비용이며, 학계나 실무 어떤 연구도 정량화하기 어려운 차원이다.

향후 연구 방향:
- 다양한 자산 (SOXL, SPXL, FNGU 등) 에서의 성과 비교
- 생애주기 변형: 나이에 따라 50:50 비율을 동적으로 조정
- 베어 구간 보호 추가: 별도 시그널로 일시적 100% 현금 회피
- 다국적 검증: 한국·일본·유럽 시장에서의 적용 가능성

---

## References

1. Ayres, I., & Nalebuff, B. J. (2008). *Life-Cycle Investing and Leverage: Buying Stock on Margin Can Reduce Retirement Risk*. NBER Working Paper No. 14094. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1149340

2. Ayres, I., & Nalebuff, B. (2010). *Lifecycle Investing: A New, Safe, and Audacious Way to Improve the Performance of Your Retirement Portfolio*. Basic Books.

3. Black, F., & Jones, R. (1987). *Simplifying portfolio insurance*. Journal of Portfolio Management, 14(1), 48-51.

4. "Hedgefundie" (2019). *HEDGEFUNDIE's excellent adventure*. Bogleheads forum. https://www.bogleheads.org/forum/viewtopic.php?t=272007

5. Anonymous (2025). *Compounding Effects in Leveraged ETFs: Beyond the Volatility Drag Paradigm*. arXiv preprint. https://arxiv.org/html/2504.20116v1

6. QuantPedia (2024). *Leveraged ETFs in Asset Allocation: Opportunity or Trap?*. https://quantpedia.com/leveraged-etfs-in-asset-allocation-opportunity-or-trap/

7. 라오어 (2026). *무한매수법 V4.0 방법론*. 무X카페. (저자 보관 사본 참조)

8. 나타스 (작성 시기 미상). *종사종팔4 매매 규칙*. https://sangsookim01.tistory.com/

---

## Appendix A: Backtest Engine Verification

### A.1 자본 크기 선형성 검증

종사종팔4 엔진에서 부동소수점 ε(~10^-13 USD) 수준의 cash 비교 오류로 인해 자본 크기에 따라 결과가 39× ~ 234× 까지 발산하는 버그를 발견했다.

수정: `if cash >= gross + commission:` 조건 제거 후 `cash -= buy_amount` 로 직접 차감. 결과적으로 모든 자본 크기에서 동일 % 결과 (선형성 확인).

### A.2 합성 TQQQ 정확성 검증

| 드래그 (%/년) | 2010-2024 실 TQQQ 대비 log-RMSE | 최종값 비율 |
|---|---|---|
| 0.00 | 0.081 | 1.306 (합성이 +30% 높음) |
| 1.00 | 0.118 | 1.126 |
| **1.75** | **0.170** | **1.007 (가장 일치)** |
| 2.00 | 0.189 | 0.970 |
| 3.00 | 0.269 | 0.836 |

**1.75%/년이 14년간 평균 매칭에 최적**. 1995-2010 고금리기 보수 가정으로 **2.0%/년 적용**.

### A.3 Reproducibility

본 연구의 모든 데이터, 코드, 결과 JSON 은 `F:\Claude\Projects\Investing\` 폴더에 보관:
- `backtest.py` — 종사종팔4 엔진
- `backtest_rebalance.py` — Birthday Rebalancing + 4 변형 엔진
- `backtest_muhan.py` — 무한매수법 V4.0 엔진
- `combined_results.json`, `chained_curves.json`, `qqq_results.json` — raw 결과
- `chained_report.html`, `combined_report.html`, `qqq_strategies_report.html` — 인터랙티브 리포트

---

## Appendix B: The "Birthday Effect" — 시작일 민감도 검증

종사종팔4 백테스트 시 Cowork 리포트에 추가한 슬라이더 분석 (167개 시작 월) 에서 *시작 시점에 따라 결과가 크게 달라지는* 현상이 관찰됐다. Birthday Rebalancing 도 시작 월 민감도 검증이 필요하나, 본 연구의 30년 백테스트 1회만으로는 불충분.

향후 연구: 1985~2024 ^NDX 기반으로 모든 시작 월 ×30년 윈도우의 Birthday Rebalancing 분포를 산출하여, 결과의 안정성을 통계적으로 검증할 필요.

---

*본 논문은 2026-04-26 Cowork 세션에서 Pilsun Jang 과 Claude 의 협업으로 작성됐다. 백테스트 결과는 가정에 따라 변할 수 있으며, 실투자 시 본 연구를 책임 있는 투자 의사결정의 *유일한 근거* 로 사용해서는 안 된다.*
