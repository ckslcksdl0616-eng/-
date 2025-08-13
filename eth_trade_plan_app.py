import streamlit as st
import pandas as pd
import time
import requests
from math import floor

st.set_page_config(page_title="ETH 트레이딩 계산기 (복구 플랜 + 알람)", page_icon="📊", layout="wide")

st.title("📊 ETH 트레이딩 플랜 — 2단 손절 · 레버리지 추천 · 복구 플랜 · 알람")
st.caption("가격만 넣어도 진입·익절·손절·권장 레버리지 자동 계산. 목표 복구 경로와 가격 알림까지 한 번에.")

# =============================================================
# 0) 헬퍼
# =============================================================
@st.cache_data(ttl=60)
def fetch_eth_price_usd():
    try:
        r = requests.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={"ids": "ethereum", "vs_currencies": "usd"}, timeout=10
        )
        r.raise_for_status()
        return float(r.json()["ethereum"]["usd"])
    except Exception:
        return None


def fmt2(x):
    try:
        return float(x)
    except Exception:
        return x

# 텔레그램 전송

def send_telegram(msg: str, tg_token: str, tg_chat: str):
    if tg_token and tg_chat:
        try:
            url = f"https://api.telegram.org/bot{tg_token}/sendMessage"
            requests.post(url, data={"chat_id": tg_chat, "text": msg}, timeout=10)
        except Exception:
            pass

# =============================================================
# 1) 프로필(프리셋)
# =============================================================
profile = st.selectbox("프로필 선택", ["단타·고배율", "스윙·저배율", "커스텀"], index=0)
with st.expander("프로필 설명", expanded=False):
    st.markdown(
        """
        - **단타·고배율**: 손절이 빠름 (경고 -1.5%, 최종 -2.5%), 목표가도 짧음.
        - **스윙·저배율**: 손절을 넓게 (경고 -2.0%, 최종 -4.5%), 목표가도 넓음.
        - **커스텀**: 퍼센트를 직접 설정.
        """
    )

if profile == "단타·고배율":
    params = {
        "breakout": {"entry_pct": 0.15, "tp1_pct": 1.7, "tp2_pct": 5.0, "warn_sl_pct": 1.5, "final_sl_pct": 2.5},
        "fade":     {"entry_pct": 0.70, "tp1_pct": 4.0, "tp2_pct": 6.7, "warn_sl_pct": 0.4, "final_sl_pct": 1.2},
        "retrace":  {"entry_pct": 6.6,  "tp1_pct": 5.0, "tp2_pct": 6.8, "warn_sl_pct": 1.9, "final_sl_pct": 3.5}
    }
elif profile == "스윙·저배율":
    params = {
        "breakout": {"entry_pct": 0.20, "tp1_pct": 2.5, "tp2_pct": 7.0, "warn_sl_pct": 2.0, "final_sl_pct": 4.5},
        "fade":     {"entry_pct": 1.00, "tp1_pct": 5.0, "tp2_pct": 8.0, "warn_sl_pct": 0.7, "final_sl_pct": 2.0},
        "retrace":  {"entry_pct": 7.5,  "tp1_pct": 6.0, "tp2_pct": 9.0, "warn_sl_pct": 2.0, "final_sl_pct": 5.0}
    }
else:
    st.subheader("커스텀 파라미터 설정 (%)")
    col1, col2, col3 = st.columns(3)
    with col1:
        bo_entry = st.number_input("돌파 진입 +%", min_value=0.0, value=0.15, step=0.05)
        bo_tp1   = st.number_input("돌파 익절1 +%", min_value=0.1, value=2.0, step=0.1)
        bo_tp2   = st.number_input("돌파 익절2 +%", min_value=0.1, value=6.0, step=0.1)
        bo_warn  = st.number_input("돌파 경고 손절 -%", min_value=0.1, value=2.0, step=0.1)
        bo_final = st.number_input("돌파 최종 손절 -%", min_value=0.1, value=4.5, step=0.1)
    with col2:
        fd_entry = st.number_input("페이드 진입 +%", min_value=0.0, value=1.0, step=0.1)
        fd_tp1   = st.number_input("페이드 익절1 -%", min_value=0.1, value=5.0, step=0.1)
        fd_tp2   = st.number_input("페이드 익절2 -%", min_value=0.1, value=8.0, step=0.1)
        fd_warn  = st.number_input("페이드 경고 손절 +%", min_value=0.1, value=0.7, step=0.1)
        fd_final = st.number_input("페이드 최종 손절 +%", min_value=0.1, value=2.0, step=0.1)
    with col3:
        rt_entry = st.number_input("되돌림 진입 -%", min_value=0.0, value=7.5, step=0.1)
        rt_tp1   = st.number_input("되돌림 익절1 +%", min_value=0.1, value=6.0, step=0.1)
        rt_tp2   = st.number_input("되돌림 익절2 +%", min_value=0.1, value=9.0, step=0.1)
        rt_warn  = st.number_input("되돌림 경고 손절 -%", min_value=0.1, value=2.0, step=0.1)
        rt_final = st.number_input("되돌림 최종 손절 -%", min_value=0.1, value=5.0, step=0.1)
    params = {
        "breakout": {"entry_pct": bo_entry, "tp1_pct": bo_tp1, "tp2_pct": bo_tp2, "warn_sl_pct": bo_warn, "final_sl_pct": bo_final},
        "fade":     {"entry_pct": fd_entry, "tp1_pct": fd_tp1, "tp2_pct": fd_tp2, "warn_sl_pct": fd_warn, "final_sl_pct": fd_final},
        "retrace":  {"entry_pct": rt_entry, "tp1_pct": rt_tp1, "tp2_pct": rt_tp2, "warn_sl_pct": rt_warn, "final_sl_pct": rt_final}
    }

# =============================================================
# 2) 기본 입력
# =============================================================
colA, colB, colC, colD = st.columns([1,1,1,1])
with colA:
    auto_price = st.toggle("실시간 가격 사용(CoinGecko)", value=True)
with colB:
    current_price_manual = st.number_input("수동 가격 입력 ($)", min_value=0.0, value=4721.00, step=0.01)
with colC:
    account = st.number_input("계좌 크기 ($)", min_value=0.0, value=10000.0, step=100.0)
with colD:
    risk_pct = st.number_input("트레이드당 리스크 %", min_value=0.1, value=1.0, step=0.1)

max_lev_cap = st.number_input("레버리지 상한 (배)", min_value=1, value=20, step=1)

if auto_price:
    live_price = fetch_eth_price_usd()
    if live_price is not None:
        current_price = live_price
        st.success(f"실시간 가격 불러옴: ${current_price:,.2f}")
    else:
        current_price = current_price_manual
        st.warning("실시간 가격 불러오기 실패. 수동 입력값을 사용합니다.")
else:
    current_price = current_price_manual

# =============================================================
# 3) 계산 함수들
# =============================================================

def long_plan(base, pct):
    entry = base * (1 + pct["entry_pct"]/100)
    tp1   = entry * (1 + pct["tp1_pct"]/100)
    tp2   = entry * (1 + pct["tp2_pct"]/100)
    warn  = entry * (1 - pct["warn_sl_pct"]/100)
    final = entry * (1 - pct["final_sl_pct"]/100)
    return entry, tp1, tp2, warn, final


def short_plan(base, pct):
    entry = base * (1 + pct["entry_pct"]/100)  # 저항 위에서 진입
    tp1   = entry * (1 - pct["tp1_pct"]/100)
    tp2   = entry * (1 - pct["tp2_pct"]/100)
    warn  = entry * (1 + pct["warn_sl_pct"]/100)
    final = entry * (1 + pct["final_sl_pct"]/100)
    return entry, tp1, tp2, warn, final


def size_and_leverage(entry, final_stop, account, risk_pct, side: str):
    # per-unit loss
    if side == "long":
        per_unit_loss = max(entry - final_stop, 1e-9)
    else:
        per_unit_loss = max(final_stop - entry, 1e-9)

    risk_amount = account * (risk_pct/100)   # 허용 손실액 ($)
    qty = risk_amount / per_unit_loss        # 권장 수량(ETH)
    qty = floor(qty*1000)/1000               # 소수 셋째 자리까지

    position_value = entry * qty
    # 전액 증거금 가정 → 권장 레버리지(계산) = 포지션 가치 / 계좌 크기
    rec_lev_calc = position_value / account if account > 0 else 0.0
    # 상한 적용
    applied_lev = min(rec_lev_calc, float(max_lev_cap)) if account > 0 else 0.0
    # 필요한 증거금(상한 적용 기준)
    required_margin = position_value / applied_lev if applied_lev > 0 else float('inf')

    return qty, position_value, rec_lev_calc, applied_lev, required_margin

# =============================================================
# 4) 전략별 계산 및 표 출력
# =============================================================
if st.button("계산하기", type="primary"):
    data = []

    # 1) 돌파 추종 롱
    e, t1, t2, w, f = long_plan(current_price, params["breakout"])
    qty, pos_val, rec_lev, app_lev, margin = size_and_leverage(e, f, account, risk_pct, "long")
    data.append(["돌파 롱", e, t1, t2, w, f, qty, pos_val, rec_lev, app_lev, margin])

    # 2) 저항대 페이드 숏
    e2, t12, t22, w2, f2 = short_plan(current_price, params["fade"])
    qty2, pos_val2, rec_lev2, app_lev2, margin2 = size_and_leverage(e2, f2, account, risk_pct, "short")
    data.append(["페이드 숏", e2, t12, t22, w2, f2, qty2, pos_val2, rec_lev2, app_lev2, margin2])

    # 3) 되돌림 매수 롱 (진입은 현재가 아래)
    rt = params["retrace"]
    e3 = current_price * (1 - rt["entry_pct"]/100)
    t13 = e3 * (1 + rt["tp1_pct"]/100)
    t23 = e3 * (1 + rt["tp2_pct"]/100)
    w3  = e3 * (1 - rt["warn_sl_pct"]/100)
    f3  = e3 * (1 - rt["final_sl_pct"]/100)
    qty3, pos_val3, rec_lev3, app_lev3, margin3 = size_and_leverage(e3, f3, account, risk_pct, "long")
    data.append(["되돌림 롱", e3, t13, t23, w3, f3, qty3, pos_val3, rec_lev3, app_lev3, margin3])

    df = pd.DataFrame(data, columns=[
        "전략","진입가","익절1","익절2","경고 손절","최종 손절",
        "권장 수량(ETH)","포지션 가치($)","권장 레버리지(계산)","적용 레버리지(상한)","필요 증거금($)"
    ])

    for c in ["진입가","익절1","익절2","경고 손절","최종 손절","포지션 가치($)","권장 레버리지(계산)","적용 레버리지(상한)","필요 증거금($)"]:
        df[c] = df[c].map(lambda x: float(x))
    for c in ["진입가","익절1","익절2","경고 손절","최종 손절","포지션 가치($)","필요 증거금($)"]:
        df[c] = df[c].round(2)
    for c in ["권장 레버리지(계산)","적용 레버리지(상한)"]:
        df[c] = df[c].round(2)

    st.subheader("전략별 계산 결과")
    st.dataframe(df, use_container_width=True)

    # 경고 표시: 상한 적용 후 필요한 증거금이 계좌를 초과하는 경우
    over_mask = df["필요 증거금($)"] > account
    if over_mask.any():
        st.warning("일부 전략에서 '레버리지 상한' 적용 시 필요한 증거금이 계좌 크기를 초과합니다. 상한을 높이거나 포지션 수량/리스크%를 낮춰주세요.")

# =============================================================
# 5) 복구 플랜 계산기
# =============================================================
st.markdown("---")
st.header("💪 목표 복구 플랜")
col1, col2, col3, col4 = st.columns([1,1,1,1])
with col1:
    start_balance = st.number_input("현재 잔고 (KRW)", min_value=0.0, value=1300000.0, step=10000.0)
with col2:
    goal_balance = st.number_input("목표 잔고 (KRW)", min_value=0.0, value=20000000.0, step=100000.0)
with col3:
    step_growth = st.number_input("단계별 성장률 %", min_value=5.0, value=20.0, step=1.0, help="각 단계마다 몇 %씩 계좌를 키울지 설정")
with col4:
    base_strategy = st.selectbox("기준 전략", ["돌파 롱","페이드 숏","되돌림 롱"], index=0)

# 손절폭(최종 손절 %) 결정: 선택된 전략의 'final_sl_pct' 사용
if base_strategy == "돌파 롱":
    base_sl_pct = params["breakout"]["final_sl_pct"]
elif base_strategy == "페이드 숏":
    base_sl_pct = params["fade"]["final_sl_pct"]
else:
    base_sl_pct = params["retrace"]["final_sl_pct"]

if st.button("복구 플랜 생성"):
    stages = []
    bal = float(start_balance)
    i = 1
    # 최소 단계 1, 최대 200단계 안전장치
    while bal < float(goal_balance) and i <= 200:
        target = bal * (1 + step_growth/100)
        if target > goal_balance:
            target = goal_balance
        required_gain = target - bal
        # 수익 목표만 보여주고, 포지션 크기/레버리지는 현재 달러 가격 기준으로 추정
        # 손절폭(base_sl_pct)과 리스크(risk_pct)로 권장 수량 & 레버리지 계산
        # 진입가는 기준 전략별로 계산된 entry 사용
        if base_strategy == "돌파 롱":
            entry, _, _, _, final = long_plan(current_price, params["breakout"])
            side = "long"
        elif base_strategy == "페이드 숏":
            entry, _, _, _, final = short_plan(current_price, params["fade"])
            side = "short"
        else:
            rt = params["retrace"]
            entry = current_price * (1 - rt["entry_pct"]/100)
            final = entry * (1 - rt["final_sl_pct"]/100)
            side = "long"

        qty, pos_val, rec_lev, app_lev, margin = size_and_leverage(entry, final, account, risk_pct, side)

        # 예상 필요 트레이드 수 (대략): 목표 수익 / (포지션가치 * 기대수익률)
        # 기대수익률은 전략의 tp1_pct를 보수적으로 사용
        if base_strategy == "돌파 롱":
            exp_rr = params["breakout"]["tp1_pct"]/100
        elif base_strategy == "페이드 숏":
            exp_rr = params["fade"]["tp1_pct"]/100
        else:
            exp_rr = params["retrace"]["tp1_pct"]/100
        expected_profit_per_trade = pos_val * exp_rr
        est_trades = required_gain / expected_profit_per_trade if expected_profit_per_trade > 0 else float('inf')

        stages.append([
            i, round(bal), round(target), round(required_gain), entry, final, qty, pos_val, rec_lev, app_lev, est_trades
        ])

        bal = target
        i += 1

    df_plan = pd.DataFrame(stages, columns=[
        "단계","시작 잔고(KRW)","목표 잔고(KRW)","필요 수익(KRW)",
        "기준 진입가($)","기준 최종 손절($)","권장 수량(ETH)","포지션 가치($)",
        "권장 레버리지","적용 레버리지(상한)","대략 필요 트레이드 수"
    ])

    st.subheader("복구 단계별 제안")
    st.dataframe(df_plan, use_container_width=True)
    st.info("참고: '대략 필요 트레이드 수'는 각 단계에서 TP1만 달성한다고 가정한 거친 추정치입니다. 실제 체결/수수료/슬리피지에 따라 달라집니다.")

# =============================================================
# 6) 가격 알림 (앱 내부 실시간) — 자동 새로고침 방식
# =============================================================
st.markdown("---")
st.header("⏰ 가격 알림 — 진입/손절/익절 트리거")
colx1, colx2 = st.columns([2,1])
with colx1:
    st.write("아래 임계값 중 하나라도 충족하면 화면 알림을 띄우고(선택 시) 텔레그램으로도 보냅니다. 앱을 켜둔 동안에만 동작합니다.")
with colx2:
    poll_sec = st.number_input("체크 주기(초)", min_value=5, value=30, step=5)

# 최근 계산값 있으면 기본값 자동 채움
try:
    default_entry = e
    default_stop  = f
    default_take1 = t1
except Exception:
    default_entry = current_price
    default_stop = current_price * 0.98
    default_take1 = current_price * 1.02

colm1, colm2, colm3 = st.columns(3)
with colm1:
    alert_entry = st.number_input("진입가 알림($)", min_value=0.0, value=float(default_entry), step=0.1)
with colm2:
    alert_stop  = st.number_input("손절가 알림($)", min_value=0.0, value=float(default_stop), step=0.1)
with colm3:
    alert_tp    = st.number_input("익절가 알림($)", min_value=0.0, value=float(default_take1), step=0.1)

c1, c2, c3, c4 = st.columns(4)
with c1:
    on_entry = st.checkbox("진입가 도달 알림", value=True)
with c2:
    on_stop  = st.checkbox("손절가 도달 알림", value=True)
with c3:
    on_tp    = st.checkbox("익절가 도달 알림", value=False)
with c4:
    toast_ui = st.checkbox("화면 알림 활성화", value=True)

st.subheader("(선택) 텔레그램 푸시")
colt1, colt2 = st.columns(2)
with colt1:
    tg_token = st.text_input("Bot Token", type="password", help="@BotFather로 발급")
with colt2:
    tg_chat  = st.text_input("Chat ID", help="@userinfobot 등으로 확인")

if "alerts_fired" not in st.session_state:
    st.session_state.alerts_fired = {"entry": False, "stop": False, "tp": False}

# 자동 새로고침으로 주기적 체크(무한 루프 X)
start = st.toggle("모니터링 시작", value=False, help="켜두는 동안 주기적으로 새로고침하여 체크합니다")

# autorefresh는 True일 때만 작동
if start:
    # 주기적 새로고침 등록
    _ = st.autorefresh(interval=int(poll_sec*1000), key="auto_refresh_key")

    # 이번 런에서 가격 체크 1회 수행
    price_now = fetch_eth_price_usd() if auto_price else current_price
    if price_now is None:
        price_now = current_price

    st.metric("현재 가격(USD)", f"${price_now:,.2f}")

    fired_msgs = []

    if on_entry and not st.session_state.alerts_fired["entry"]:
        # 기본: 롱 방향 기준 위로 터치 시, 숏은 아래로 터치 시
        cond = (price_now >= alert_entry)
        if cond:
            st.session_state.alerts_fired["entry"] = True
            fired_msgs.append(f"[ETH] 진입가 도달: {price_now:.2f} (트리거 {alert_entry:.2f})")

    if on_stop and not st.session_state.alerts_fired["stop"]:
        cond = price_now <= alert_stop
        if cond:
            st.session_state.alerts_fired["stop"] = True
            fired_msgs.append(f"[ETH] 손절가 도달: {price_now:.2f} (트리거 {alert_stop:.2f})")

    if on_tp and not st.session_state.alerts_fired["tp"]:
        cond = price_now >= alert_tp
        if cond:
            st.session_state.alerts_fired["tp"] = True
            fired_msgs.append(f"[ETH] 익절가 도달: {price_now:.2f} (트리거 {alert_tp:.2f})")

    for m in fired_msgs:
        if toast_ui:
            st.success(m)
        send_telegram(m, tg_token, tg_chat)

else:
    # 모니터링 OFF 면 상태 리셋 옵션 제공
    if st.button("알림 상태 초기화"):
        st.session_state.alerts_fired = {"entry": False, "stop": False, "tp": False}
        st.success("알림 상태가 초기화되었습니다.")

st.info("⚠️ 알림 기능은 앱이 켜져 있는 동안에만 작동합니다. 24시간 상시 푸시가 필요하면 텔레그램 연동을 사용하세요.")
import streamlit as st
import pandas as pd
import time
import requests
from math import floor

st.set_page_config(page_title="ETH 트레이딩 계산기 (복구 플랜 + 알람)", page_icon="📊", layout="wide")

st.title("📊 ETH 트레이딩 플랜 — 2단 손절 · 레버리지 추천 · 복구 플랜 · 알람")
st.caption("가격만 넣어도 진입·익절·손절·권장 레버리지 자동 계산. 목표 복구 경로와 가격 알림까지 한 번에.")

# =============================================================
# 0) 헬퍼
# =============================================================
@st.cache_data(ttl=60)
def fetch_eth_price_usd():
    try:
        r = requests.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={"ids": "ethereum", "vs_currencies": "usd"}, timeout=10
        )
        r.raise_for_status()
        return float(r.json()["ethereum"]["usd"])
    except Exception:
        return None


def fmt2(x):
    try:
        return float(x)
    except Exception:
        return x

# 텔레그램 전송

def send_telegram(msg: str, tg_token: str, tg_chat: str):
    if tg_token and tg_chat:
        try:
            url = f"https://api.telegram.org/bot{tg_token}/sendMessage"
            requests.post(url, data={"chat_id": tg_chat, "text": msg}, timeout=10)
        except Exception:
            pass

# =============================================================
# 1) 프로필(프리셋)
# =============================================================
profile = st.selectbox("프로필 선택", ["단타·고배율", "스윙·저배율", "커스텀"], index=0)
with st.expander("프로필 설명", expanded=False):
    st.markdown(
        """
        - **단타·고배율**: 손절이 빠름 (경고 -1.5%, 최종 -2.5%), 목표가도 짧음.
        - **스윙·저배율**: 손절을 넓게 (경고 -2.0%, 최종 -4.5%), 목표가도 넓음.
        - **커스텀**: 퍼센트를 직접 설정.
        """
    )

if profile == "단타·고배율":
    params = {
        "breakout": {"entry_pct": 0.15, "tp1_pct": 1.7, "tp2_pct": 5.0, "warn_sl_pct": 1.5, "final_sl_pct": 2.5},
        "fade":     {"entry_pct": 0.70, "tp1_pct": 4.0, "tp2_pct": 6.7, "warn_sl_pct": 0.4, "final_sl_pct": 1.2},
        "retrace":  {"entry_pct": 6.6,  "tp1_pct": 5.0, "tp2_pct": 6.8, "warn_sl_pct": 1.9, "final_sl_pct": 3.5}
    }
elif profile == "스윙·저배율":
    params = {
        "breakout": {"entry_pct": 0.20, "tp1_pct": 2.5, "tp2_pct": 7.0, "warn_sl_pct": 2.0, "final_sl_pct": 4.5},
        "fade":     {"entry_pct": 1.00, "tp1_pct": 5.0, "tp2_pct": 8.0, "warn_sl_pct": 0.7, "final_sl_pct": 2.0},
        "retrace":  {"entry_pct": 7.5,  "tp1_pct": 6.0, "tp2_pct": 9.0, "warn_sl_pct": 2.0, "final_sl_pct": 5.0}
    }
else:
    st.subheader("커스텀 파라미터 설정 (%)")
    col1, col2, col3 = st.columns(3)
    with col1:
        bo_entry = st.number_input("돌파 진입 +%", min_value=0.0, value=0.15, step=0.05)
        bo_tp1   = st.number_input("돌파 익절1 +%", min_value=0.1, value=2.0, step=0.1)
        bo_tp2   = st.number_input("돌파 익절2 +%", min_value=0.1, value=6.0, step=0.1)
        bo_warn  = st.number_input("돌파 경고 손절 -%", min_value=0.1, value=2.0, step=0.1)
        bo_final = st.number_input("돌파 최종 손절 -%", min_value=0.1, value=4.5, step=0.1)
    with col2:
        fd_entry = st.number_input("페이드 진입 +%", min_value=0.0, value=1.0, step=0.1)
        fd_tp1   = st.number_input("페이드 익절1 -%", min_value=0.1, value=5.0, step=0.1)
        fd_tp2   = st.number_input("페이드 익절2 -%", min_value=0.1, value=8.0, step=0.1)
        fd_warn  = st.number_input("페이드 경고 손절 +%", min_value=0.1, value=0.7, step=0.1)
        fd_final = st.number_input("페이드 최종 손절 +%", min_value=0.1, value=2.0, step=0.1)
    with col3:
        rt_entry = st.number_input("되돌림 진입 -%", min_value=0.0, value=7.5, step=0.1)
        rt_tp1   = st.number_input("되돌림 익절1 +%", min_value=0.1, value=6.0, step=0.1)
        rt_tp2   = st.number_input("되돌림 익절2 +%", min_value=0.1, value=9.0, step=0.1)
        rt_warn  = st.number_input("되돌림 경고 손절 -%", min_value=0.1, value=2.0, step=0.1)
        rt_final = st.number_input("되돌림 최종 손절 -%", min_value=0.1, value=5.0, step=0.1)
    params = {
        "breakout": {"entry_pct": bo_entry, "tp1_pct": bo_tp1, "tp2_pct": bo_tp2, "warn_sl_pct": bo_warn, "final_sl_pct": bo_final},
        "fade":     {"entry_pct": fd_entry, "tp1_pct": fd_tp1, "tp2_pct": fd_tp2, "warn_sl_pct": fd_warn, "final_sl_pct": fd_final},
        "retrace":  {"entry_pct": rt_entry, "tp1_pct": rt_tp1, "tp2_pct": rt_tp2, "warn_sl_pct": rt_warn, "final_sl_pct": rt_final}
    }

# =============================================================
# 2) 기본 입력
# =============================================================
colA, colB, colC, colD = st.columns([1,1,1,1])
with colA:
    auto_price = st.toggle("실시간 가격 사용(CoinGecko)", value=True)
with colB:
    current_price_manual = st.number_input("수동 가격 입력 ($)", min_value=0.0, value=4721.00, step=0.01)
with colC:
    account = st.number_input("계좌 크기 ($)", min_value=0.0, value=10000.0, step=100.0)
with colD:
    risk_pct = st.number_input("트레이드당 리스크 %", min_value=0.1, value=1.0, step=0.1)

max_lev_cap = st.number_input("레버리지 상한 (배)", min_value=1, value=20, step=1)

if auto_price:
    live_price = fetch_eth_price_usd()
    if live_price is not None:
        current_price = live_price
        st.success(f"실시간 가격 불러옴: ${current_price:,.2f}")
    else:
        current_price = current_price_manual
        st.warning("실시간 가격 불러오기 실패. 수동 입력값을 사용합니다.")
else:
    current_price = current_price_manual

# =============================================================
# 3) 계산 함수들
# =============================================================

def long_plan(base, pct):
    entry = base * (1 + pct["entry_pct"]/100)
    tp1   = entry * (1 + pct["tp1_pct"]/100)
    tp2   = entry * (1 + pct["tp2_pct"]/100)
    warn  = entry * (1 - pct["warn_sl_pct"]/100)
    final = entry * (1 - pct["final_sl_pct"]/100)
    return entry, tp1, tp2, warn, final


def short_plan(base, pct):
    entry = base * (1 + pct["entry_pct"]/100)  # 저항 위에서 진입
    tp1   = entry * (1 - pct["tp1_pct"]/100)
    tp2   = entry * (1 - pct["tp2_pct"]/100)
    warn  = entry * (1 + pct["warn_sl_pct"]/100)
    final = entry * (1 + pct["final_sl_pct"]/100)
    return entry, tp1, tp2, warn, final


def size_and_leverage(entry, final_stop, account, risk_pct, side: str):
    # per-unit loss
    if side == "long":
        per_unit_loss = max(entry - final_stop, 1e-9)
    else:
        per_unit_loss = max(final_stop - entry, 1e-9)

    risk_amount = account * (risk_pct/100)   # 허용 손실액 ($)
    qty = risk_amount / per_unit_loss        # 권장 수량(ETH)
    qty = floor(qty*1000)/1000               # 소수 셋째 자리까지

    position_value = entry * qty
    # 전액 증거금 가정 → 권장 레버리지(계산) = 포지션 가치 / 계좌 크기
    rec_lev_calc = position_value / account if account > 0 else 0.0
    # 상한 적용
    applied_lev = min(rec_lev_calc, float(max_lev_cap)) if account > 0 else 0.0
    # 필요한 증거금(상한 적용 기준)
    required_margin = position_value / applied_lev if applied_lev > 0 else float('inf')

    return qty, position_value, rec_lev_calc, applied_lev, required_margin

# =============================================================
# 4) 전략별 계산 및 표 출력
# =============================================================
if st.button("계산하기", type="primary"):
    data = []

    # 1) 돌파 추종 롱
    e, t1, t2, w, f = long_plan(current_price, params["breakout"])
    qty, pos_val, rec_lev, app_lev, margin = size_and_leverage(e, f, account, risk_pct, "long")
    data.append(["돌파 롱", e, t1, t2, w, f, qty, pos_val, rec_lev, app_lev, margin])

    # 2) 저항대 페이드 숏
    e2, t12, t22, w2, f2 = short_plan(current_price, params["fade"])
    qty2, pos_val2, rec_lev2, app_lev2, margin2 = size_and_leverage(e2, f2, account, risk_pct, "short")
    data.append(["페이드 숏", e2, t12, t22, w2, f2, qty2, pos_val2, rec_lev2, app_lev2, margin2])

    # 3) 되돌림 매수 롱 (진입은 현재가 아래)
    rt = params["retrace"]
    e3 = current_price * (1 - rt["entry_pct"]/100)
    t13 = e3 * (1 + rt["tp1_pct"]/100)
    t23 = e3 * (1 + rt["tp2_pct"]/100)
    w3  = e3 * (1 - rt["warn_sl_pct"]/100)
    f3  = e3 * (1 - rt["final_sl_pct"]/100)
    qty3, pos_val3, rec_lev3, app_lev3, margin3 = size_and_leverage(e3, f3, account, risk_pct, "long")
    data.append(["되돌림 롱", e3, t13, t23, w3, f3, qty3, pos_val3, rec_lev3, app_lev3, margin3])

    df = pd.DataFrame(data, columns=[
        "전략","진입가","익절1","익절2","경고 손절","최종 손절",
        "권장 수량(ETH)","포지션 가치($)","권장 레버리지(계산)","적용 레버리지(상한)","필요 증거금($)"
    ])

    for c in ["진입가","익절1","익절2","경고 손절","최종 손절","포지션 가치($)","권장 레버리지(계산)","적용 레버리지(상한)","필요 증거금($)"]:
        df[c] = df[c].map(lambda x: float(x))
    for c in ["진입가","익절1","익절2","경고 손절","최종 손절","포지션 가치($)","필요 증거금($)"]:
        df[c] = df[c].round(2)
    for c in ["권장 레버리지(계산)","적용 레버리지(상한)"]:
        df[c] = df[c].round(2)

    st.subheader("전략별 계산 결과")
    st.dataframe(df, use_container_width=True)

    # 경고 표시: 상한 적용 후 필요한 증거금이 계좌를 초과하는 경우
    over_mask = df["필요 증거금($)"] > account
    if over_mask.any():
        st.warning("일부 전략에서 '레버리지 상한' 적용 시 필요한 증거금이 계좌 크기를 초과합니다. 상한을 높이거나 포지션 수량/리스크%를 낮춰주세요.")

# =============================================================
# 5) 복구 플랜 계산기
# =============================================================
st.markdown("---")
st.header("💪 목표 복구 플랜")
col1, col2, col3, col4 = st.columns([1,1,1,1])
with col1:
    start_balance = st.number_input("현재 잔고 (KRW)", min_value=0.0, value=1300000.0, step=10000.0)
with col2:
    goal_balance = st.number_input("목표 잔고 (KRW)", min_value=0.0, value=20000000.0, step=100000.0)
with col3:
    step_growth = st.number_input("단계별 성장률 %", min_value=5.0, value=20.0, step=1.0, help="각 단계마다 몇 %씩 계좌를 키울지 설정")
with col4:
    base_strategy = st.selectbox("기준 전략", ["돌파 롱","페이드 숏","되돌림 롱"], index=0)

# 손절폭(최종 손절 %) 결정: 선택된 전략의 'final_sl_pct' 사용
if base_strategy == "돌파 롱":
    base_sl_pct = params["breakout"]["final_sl_pct"]
elif base_strategy == "페이드 숏":
    base_sl_pct = params["fade"]["final_sl_pct"]
else:
    base_sl_pct = params["retrace"]["final_sl_pct"]

if st.button("복구 플랜 생성"):
    stages = []
    bal = float(start_balance)
    i = 1
    # 최소 단계 1, 최대 200단계 안전장치
    while bal < float(goal_balance) and i <= 200:
        target = bal * (1 + step_growth/100)
        if target > goal_balance:
            target = goal_balance
        required_gain = target - bal
        # 수익 목표만 보여주고, 포지션 크기/레버리지는 현재 달러 가격 기준으로 추정
        # 손절폭(base_sl_pct)과 리스크(risk_pct)로 권장 수량 & 레버리지 계산
        # 진입가는 기준 전략별로 계산된 entry 사용
        if base_strategy == "돌파 롱":
            entry, _, _, _, final = long_plan(current_price, params["breakout"])
            side = "long"
        elif base_strategy == "페이드 숏":
            entry, _, _, _, final = short_plan(current_price, params["fade"])
            side = "short"
        else:
            rt = params["retrace"]
            entry = current_price * (1 - rt["entry_pct"]/100)
            final = entry * (1 - rt["final_sl_pct"]/100)
            side = "long"

        qty, pos_val, rec_lev, app_lev, margin = size_and_leverage(entry, final, account, risk_pct, side)

        # 예상 필요 트레이드 수 (대략): 목표 수익 / (포지션가치 * 기대수익률)
        # 기대수익률은 전략의 tp1_pct를 보수적으로 사용
        if base_strategy == "돌파 롱":
            exp_rr = params["breakout"]["tp1_pct"]/100
        elif base_strategy == "페이드 숏":
            exp_rr = params["fade"]["tp1_pct"]/100
        else:
            exp_rr = params["retrace"]["tp1_pct"]/100
        expected_profit_per_trade = pos_val * exp_rr
        est_trades = required_gain / expected_profit_per_trade if expected_profit_per_trade > 0 else float('inf')

        stages.append([
            i, round(bal), round(target), round(required_gain), entry, final, qty, pos_val, rec_lev, app_lev, est_trades
        ])

        bal = target
        i += 1

    df_plan = pd.DataFrame(stages, columns=[
        "단계","시작 잔고(KRW)","목표 잔고(KRW)","필요 수익(KRW)",
        "기준 진입가($)","기준 최종 손절($)","권장 수량(ETH)","포지션 가치($)",
        "권장 레버리지","적용 레버리지(상한)","대략 필요 트레이드 수"
    ])

    st.subheader("복구 단계별 제안")
    st.dataframe(df_plan, use_container_width=True)
    st.info("참고: '대략 필요 트레이드 수'는 각 단계에서 TP1만 달성한다고 가정한 거친 추정치입니다. 실제 체결/수수료/슬리피지에 따라 달라집니다.")

# =============================================================
# 6) 가격 알림 (앱 내부 실시간) — 자동 새로고침 방식
# =============================================================
st.markdown("---")
st.header("⏰ 가격 알림 — 진입/손절/익절 트리거")
colx1, colx2 = st.columns([2,1])
with colx1:
    st.write("아래 임계값 중 하나라도 충족하면 화면 알림을 띄우고(선택 시) 텔레그램으로도 보냅니다. 앱을 켜둔 동안에만 동작합니다.")
with colx2:
    poll_sec = st.number_input("체크 주기(초)", min_value=5, value=30, step=5)

# 최근 계산값 있으면 기본값 자동 채움
try:
    default_entry = e
    default_stop  = f
    default_take1 = t1
except Exception:
    default_entry = current_price
    default_stop = current_price * 0.98
    default_take1 = current_price * 1.02

colm1, colm2, colm3 = st.columns(3)
with colm1:
    alert_entry = st.number_input("진입가 알림($)", min_value=0.0, value=float(default_entry), step=0.1)
with colm2:
    alert_stop  = st.number_input("손절가 알림($)", min_value=0.0, value=float(default_stop), step=0.1)
with colm3:
    alert_tp    = st.number_input("익절가 알림($)", min_value=0.0, value=float(default_take1), step=0.1)

c1, c2, c3, c4 = st.columns(4)
with c1:
    on_entry = st.checkbox("진입가 도달 알림", value=True)
with c2:
    on_stop  = st.checkbox("손절가 도달 알림", value=True)
with c3:
    on_tp    = st.checkbox("익절가 도달 알림", value=False)
with c4:
    toast_ui = st.checkbox("화면 알림 활성화", value=True)

st.subheader("(선택) 텔레그램 푸시")
colt1, colt2 = st.columns(2)
with colt1:
    tg_token = st.text_input("Bot Token", type="password", help="@BotFather로 발급")
with colt2:
    tg_chat  = st.text_input("Chat ID", help="@userinfobot 등으로 확인")

if "alerts_fired" not in st.session_state:
    st.session_state.alerts_fired = {"entry": False, "stop": False, "tp": False}

# 자동 새로고침으로 주기적 체크(무한 루프 X)
start = st.toggle("모니터링 시작", value=False, help="켜두는 동안 주기적으로 새로고침하여 체크합니다")

# autorefresh는 True일 때만 작동
if start:
    # 주기적 새로고침 등록
    _ = st.autorefresh(interval=int(poll_sec*1000), key="auto_refresh_key")

    # 이번 런에서 가격 체크 1회 수행
    price_now = fetch_eth_price_usd() if auto_price else current_price
    if price_now is None:
        price_now = current_price

    st.metric("현재 가격(USD)", f"${price_now:,.2f}")

    fired_msgs = []

    if on_entry and not st.session_state.alerts_fired["entry"]:
        # 기본: 롱 방향 기준 위로 터치 시, 숏은 아래로 터치 시
        cond = (price_now >= alert_entry)
        if cond:
            st.session_state.alerts_fired["entry"] = True
            fired_msgs.append(f"[ETH] 진입가 도달: {price_now:.2f} (트리거 {alert_entry:.2f})")

    if on_stop and not st.session_state.alerts_fired["stop"]:
        cond = price_now <= alert_stop
        if cond:
            st.session_state.alerts_fired["stop"] = True
            fired_msgs.append(f"[ETH] 손절가 도달: {price_now:.2f} (트리거 {alert_stop:.2f})")

    if on_tp and not st.session_state.alerts_fired["tp"]:
        cond = price_now >= alert_tp
        if cond:
            st.session_state.alerts_fired["tp"] = True
            fired_msgs.append(f"[ETH] 익절가 도달: {price_now:.2f} (트리거 {alert_tp:.2f})")

    for m in fired_msgs:
        if toast_ui:
            st.success(m)
        send_telegram(m, tg_token, tg_chat)

else:
    # 모니터링 OFF 면 상태 리셋 옵션 제공
    if st.button("알림 상태 초기화"):
        st.session_state.alerts_fired = {"entry": False, "stop": False, "tp": False}
        st.success("알림 상태가 초기화되었습니다.")

st.info("⚠️ 알림 기능은 앱이 켜져 있는 동안에만 작동합니다. 24시간 상시 푸시가 필요하면 텔레그램 연동을 사용하세요.")
