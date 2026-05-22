# ==============================================================================
# [원리 및 기능 설명]
# 1. 뉴스 파이프라인 추가: 구글 뉴스 RSS(암호화폐 키워드)를 파싱하여 실제 실시간 기사와 링크를 수집합니다.
# 2. 뉴스 전용 갱신 제어: 사이드바에 뉴스 피드 전용 갱신 버튼을 만들어 수동으로 최신화할 수 있게 했습니다.
# 3. 레이아웃 개편: 이전 에러(trade_vol_mil_krw_prev 오타) 완벽 수정 및 파이 차트 UI 깨짐 방지 패치 적용.
# ==============================================================================

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime
from datetime import datetime, timedelta
import time
import xml.etree.ElementTree as ET  # RSS 뉴스 파싱용 라이브러리 추가

# --- 1. 환경 설정 및 API 데이터 수집 함수 ---
st.set_page_config(
    page_title="META 순환매 감지기",
    page_icon="💡",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_data(ttl=60)
def fetch_usd_krw_rate():
    try:
        url = "https://api.upbit.com/v1/forex/recent?codes=FRX.KRWUSD"
        response = requests.get(url).json()
        return float(response[0]['basePrice'])
    except:
        return 1400.0  

@st.cache_data(ttl=300)
def fetch_fear_greed_index():
    try:
        url = "https://api.alternative.me/fng/"
        response = requests.get(url).json()
        value = int(response['data'][0]['value'])
        classification = response['data'][0]['value_classification']
        return value, classification
    except:
        return 50, "Neutral"

@st.cache_data(ttl=10)
def fetch_upbit_data():
    url_market = "https://api.upbit.com/v1/market/all?isDetails=false"
    markets = requests.get(url_market).json()
    krw_markets = [m for m in markets if m['market'].startswith('KRW')]
    
    market_codes = ",".join([m['market'] for m in krw_markets])
    korean_names = {m['market']: m['korean_name'] for m in krw_markets}
    
    url_ticker = f"https://api.upbit.com/v1/ticker?markets={market_codes}"
    tickers = requests.get(url_ticker).json()
    
    df = pd.DataFrame(tickers)
    df['korean_name'] = df['market'].map(korean_names)
    df['trade_vol_mil_krw'] = df['acc_trade_price_24h'] / 1000000 
    return df

# [API] 구글 뉴스 RSS 실시간 파싱 함수
@st.cache_data(ttl=60)
def fetch_real_crypto_news():
    try:
        url = "https://news.google.com/rss/search?q=%EC%95%94%ED%98%B8%ED%99%94%ED%8F%90+OR+%EB%B9%84%ED%8A%B8%EC%BD%A4%EC%9D%B8&hl=ko&gl=KR&ceid=KR:ko"
        res = requests.get(url)
        root = ET.fromstring(res.content)
        news_items = []
        # 상위 5개 기사만 추출
        for item in root.findall('.//item')[:5]:
            title = item.find('title').text
            link = item.find('link').text
            publisher = "뉴스"
            if " - " in title:
                title, publisher = title.rsplit(" - ", 1)
            news_items.append({"title": title, "link": link, "publisher": publisher})
        return news_items
    except:
        return []

# =====================================================================
# --- 2. 메타 정의 및 초기 세션 설정 ---
# =====================================================================
# [코인등록용] 새 코인을 추가하려면:
#   1) 해당 테마 딕셔너리에 "KRW-XXX": "테마명" 한 줄 추가
#   2) 새 테마가 필요하면 카테고리 딕셔너리를 새로 만들고
#      맨 아래 META_DICT 통합부에 **새카테고리 한 줄 추가
#
# ⚠️ 중복 금지: 한 코인은 한 테마에만 속해야 함 (뒤에 정의된 게 덮어씀)
# =====================================================================
 
# [코인등록용] 대장주 — 시장 전체 방향성 기준
LEADER = {
    "KRW-BTC": "대장",
    "KRW-ETH": "대장",
}
 
# [코인등록용] L1 — 레이어1 메인넷
L1 = {
    "KRW-XRP": "L1",
    "KRW-SOL": "L1",
    "KRW-SUI": "L1",
    "KRW-ADA": "L1",
    "KRW-AVAX": "L1",
    "KRW-DOT": "L1",
    "KRW-ATOM": "L1",
    "KRW-NEAR": "L1",
    "KRW-APT": "L1",
    "KRW-TIA": "L1",
    "KRW-SEI": "L1",
    "KRW-INJ": "L1",
}
 
# [코인등록용] L2 — 레이어2 / 롤업 / 사이드체인
L2 = {
    "KRW-ARB": "L2",
    "KRW-OP": "L2",
    "KRW-POL": "L2",
    "KRW-STRK": "L2",
    "KRW-MNT": "L2",
}
 
# [코인등록용] RWA — 실물자산 토큰화
RWA = {
    "KRW-ONDO": "RWA",
    "KRW-POLYX": "RWA",
    "KRW-CTC": "RWA",
}
 
# [코인등록용] DeFi — 탈중앙 금융
DEFI = {
    "KRW-UNI": "DeFi",
    "KRW-AAVE": "DeFi",
    "KRW-MKR": "DeFi",
    "KRW-COMP": "DeFi",
    "KRW-CRV": "DeFi",
    "KRW-LDO": "DeFi",
    "KRW-PENDLE": "DeFi",
}
 
# [코인등록용] AI — 인공지능 관련 토큰
AI_TOKENS = {
    "KRW-FET": "AI",
    "KRW-WLD": "AI",
    "KRW-RENDER": "AI",
    "KRW-TAO": "AI",
    "KRW-ARKM": "AI",
}
 
# [코인등록용] Meme — 밈코인
MEME = {
    "KRW-DOGE": "Meme",
    "KRW-SHIB": "Meme",
    "KRW-PEPE": "Meme",
    "KRW-BONK": "Meme",
    "KRW-MEW": "Meme",
}
 
# [코인등록용] Gaming — 게임 / 메타버스 / NFT
GAMING = {
    "KRW-SAND": "Gaming",
    "KRW-MANA": "Gaming",
    "KRW-AXS": "Gaming",
    "KRW-GALA": "Gaming",
    "KRW-IMX": "Gaming",
}
 
# [코인등록용] DePIN — 탈중앙 물리 인프라
DEPIN = {
    "KRW-FIL": "DePIN",
    "KRW-AR": "DePIN",
    "KRW-AKT": "DePIN",
}
 
# [코인등록용] 김치 — 국내 프로젝트
KIMCHI = {
    "KRW-WEMIX": "김치",
    "KRW-KAIA": "김치",
    "KRW-XPLA": "김치",
    "KRW-META": "김치",
    "KRW-MED": "김치",
}
 
# [코인등록용] Privacy — 프라이버시 코인
PRIVACY = {
    "KRW-XMR": "Privacy",
    "KRW-ZEC": "Privacy",
}
 
# [코인등록용] Oracle — 오라클 / 데이터 피드
ORACLE = {
    "KRW-LINK": "Oracle",
    "KRW-PYTH": "Oracle",
    "KRW-BAND": "Oracle",
}
 
# ---------------------------------------------------------------------
# 🔀 최종 통합: 새 카테고리 만들었으면 여기 **연산자로 추가
# ---------------------------------------------------------------------
META_DICT = {
    **LEADER,
    **L1,
    **L2,
    **RWA,
    **DEFI,
    **AI_TOKENS,
    **MEME,
    **GAMING,
    **DEPIN,
    **KIMCHI,
    **PRIVACY,
    **ORACLE,
}
 
if 'history' not in st.session_state:
    st.session_state.history = pd.DataFrame()
 
 
# =====================================================================
# --- 2-1. RSI 헬퍼 함수 (fetch_upbit_data 등 기존 API 함수 옆에 배치) ---
# =====================================================================
 
@st.cache_data(ttl=60)  # 60초 캐시로 동일 코인 중복 호출 방지
def fetch_rsi(market, unit=10, period=14):
    """
    Wilder 14기간 RSI 계산 (SMA 기반 단순화 버전)
    market : 'KRW-BTC' 등 마켓 코드
    unit   : 캔들 단위 분 (10 = 10분봉, 60 = 1시간봉)
    period : RSI 기간 (보통 14)
    반환   : 0~100 RSI 값 (실패 시 None)
    """
    try:
        url = f"https://api.upbit.com/v1/candles/minutes/{unit}"
        params = {"market": market, "count": period + 1}  # diff 계산 위해 +1
        response = requests.get(url, params=params, timeout=3)
        candles = response.json()
 
        # 종가 추출 + 오름차순 정렬 (Upbit는 최신순이므로 뒤집기)
        closes = pd.Series([c['trade_price'] for c in candles][::-1])
 
        # 종가 변화량 → 상승/하락 분리
        diff = closes.diff().dropna()
        gains = diff.where(diff > 0, 0)
        losses = -diff.where(diff < 0, 0)
 
        avg_gain = gains.mean()
        avg_loss = losses.mean()
 
        if avg_loss == 0:
            return 100.0  # 하락 없음 = 극단적 과매수
 
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return round(rsi, 2)
    except Exception:
        return None
 
 
# =====================================================================
# --- 3. 사이드바 UI (컨트롤러, 공포지수, 코인분류표, 뉴스룸) ---
# =====================================================================
with st.sidebar:
    st.header("🛠️ 대시보드 제어 센터")
    btn_refresh = st.button("🔄 실시간 자금 이동 포착 (갱신)", use_container_width=True)
 
    st.write("---")
 
    st.subheader("📊 실시간 공포-탐욕 지수")
    fng_value, fng_class = fetch_fear_greed_index()
    if fng_value >= 75: color = "🟢"
    elif fng_value >= 55: color = "🍏"
    elif fng_value >= 45: color = "🟡"
    else: color = "🔴"
 
    st.metric(label=f"{color} 시장 심리 상태: {fng_class}", value=f"{fng_value} / 100")
    st.progress(fng_value / 100)
 
    st.write("---")
 
    # --- [신규] 코인 분류표 열람 (접이식) ---
    with st.expander("🪙 코인 분류표 (META 테마 목록)"):
        meta_summary = {}
        for market_code, theme in META_DICT.items():
            coin_ticker = market_code.replace("KRW-", "")
            meta_summary.setdefault(theme, []).append(coin_ticker)
 
        for theme, coins in meta_summary.items():
            st.markdown(f"**{theme}** ({len(coins)}개): `{'`, `'.join(coins)}`")
 
        st.caption(f"📌 총 {len(META_DICT)}개 등록 / 미등록 코인은 '기타'로 자동 분류")
        st.caption("💡 코인 추가: 코드 상단 [코인등록용] 검색 → 해당 테마에 한 줄 추가")
 
    st.write("---")
 
    # --- 실제 뉴스 피드 연동 영역 ---
    st.subheader("🔔 실시간 암호화폐 속보룸")
 
    # 뉴스 전용 새로고침 버튼 (캐시 삭제로 최신 데이터 강제 호출)
    if st.button("🔄 뉴스 피드 새로고침", key="news_btn"):
        fetch_real_crypto_news.clear()
 
    current_time_str = datetime.now().strftime("%H:%M")
    news_list = fetch_real_crypto_news()
 
    if news_list:
        for news in news_list:
            st.info(f"📰 **[{news['publisher']}]** ({current_time_str})\n\n[{news['title']}]({news['link']})")
    else:
        st.warning("뉴스를 불러올 수 없습니다.")
 
 
# =====================================================================
# --- 4. 메인 대시보드 UI ---
# =====================================================================
st.title("💡 META 순환매 감지기 (Dual Timeline Edition)")
 
usd_rate = fetch_usd_krw_rate()
st.caption(
    f"기준 환율: 1 USD = {usd_rate:,.2f} KRW | "
    f"현재 시간: {datetime.now().strftime('%H:%M:%S')} "
    f"(실시간 Upbit Forex 반영)"
)
 
# --- 세션 상태 초기화 (3채널 + BTC 상태) ---
for key in ['10m', '60m', 'custom']:
    if f'baseline_{key}' not in st.session_state: st.session_state[f'baseline_{key}'] = pd.DataFrame()
    if f'start_time_{key}' not in st.session_state: st.session_state[f'start_time_{key}'] = None
    if f'df_{key}' not in st.session_state: st.session_state[f'df_{key}'] = pd.DataFrame()

if 'current_time' not in st.session_state: st.session_state.current_time = ""
if 'btc_change_rate' not in st.session_state: st.session_state.btc_change_rate = 0.0

# --- 헬퍼 함수 ---
def make_init_df(df):
    init_df = df.copy()
    init_df.columns = [c + '_curr' if c != 'market' else c for c in init_df.columns]
    init_df['vol_delta_krw'] = 0
    return init_df

def calculate_delta(curr_df, baseline_df):
    merged = pd.merge(curr_df, baseline_df, on='market', suffixes=('_curr', '_prev'))
    merged['vol_delta_krw'] = merged['trade_vol_mil_krw_curr'] - merged['trade_vol_mil_krw_prev']
    return merged
 
 
# --- 데이터 연산 파이프라인: 시간 트리거 및 BTC 상태 캡처 ---
if btn_refresh:
    current_df = fetch_upbit_data()
    now_time = datetime.now()
    st.session_state.current_time = now_time.strftime("%H:%M:%S")

    # [대장 디커플링 감지용] BTC 현재 등락률 캡처
    btc_row = current_df[current_df['market'] == 'KRW-BTC']
    if not btc_row.empty:
        st.session_state.btc_change_rate = float(btc_row['signed_change_rate'].iloc[0])

    # [1] 10분 탭 (자동 리셋 로직)
    if st.session_state.baseline_10m.empty:
        st.session_state.baseline_10m = current_df
        st.session_state.start_time_10m = now_time
        st.session_state.df_10m = make_init_df(current_df)
    else:
        elapsed_10m = now_time - st.session_state.start_time_10m
        if elapsed_10m >= timedelta(minutes=10):
            st.toast("🔄 10분 경과: 스캘핑 추적 베이스라인 자동 리셋!")
            st.session_state.baseline_10m = current_df
            st.session_state.start_time_10m = now_time
            st.session_state.df_10m = make_init_df(current_df)
        else:
            st.session_state.df_10m = calculate_delta(current_df, st.session_state.baseline_10m)

    # [2] 1시간 탭 (자동 리셋 로직)
    if st.session_state.baseline_60m.empty:
        st.session_state.baseline_60m = current_df
        st.session_state.start_time_60m = now_time
        st.session_state.df_60m = make_init_df(current_df)
    else:
        elapsed_60m = now_time - st.session_state.start_time_60m
        if elapsed_60m >= timedelta(minutes=60):
            st.toast("🔄 1시간 경과: 스윙 추적 베이스라인 자동 리셋!")
            st.session_state.baseline_60m = current_df
            st.session_state.start_time_60m = now_time
            st.session_state.df_60m = make_init_df(current_df)
        else:
            st.session_state.df_60m = calculate_delta(current_df, st.session_state.baseline_60m)

    # [3] 사용자 지정 탭 (수동 전용 - 무한 누적)
    if not st.session_state.baseline_custom.empty:
        st.session_state.df_custom = calculate_delta(current_df, st.session_state.baseline_custom)

    st.toast(f"🎯 {st.session_state.current_time} 자금 변동 연산 완료!")
 
 
# --- 렌더링 함수: 두 탭이 동일한 UI 구조를 공유하므로 함수로 추출 ---
def render_dashboard(df, label, start_time, baseline_key):
    """
    df          : vol_delta_krw 컬럼이 있는 가공된 DataFrame
    label       : 탭 헤더에 붙을 이름표 (예: '10분 유입')
    start_time  : 베이스라인 기록 시점 (경과 분 표시용)
    baseline_key: 리셋 버튼이 조작할 세션 키 이름 (탭마다 unique key 부여용)
    """
    if df.empty or 'vol_delta_krw' not in df.columns:
        st.info(f"💡 사이드바의 [🔄 갱신] 버튼을 눌러 {label} 데이터를 활성화해 주세요.")
        return

    display_df = df.copy()

    # 1. 분당 진성 유입 속도 (Velocity) 계산
    now = datetime.now()
    if start_time is None: 
        start_time = now
        
    elapsed_min = (now - start_time).total_seconds() / 60
    elapsed_min = max(elapsed_min, 0.1)  # 0으로 나누기 방지 (최소 0.1분)
    
    display_df['velocity_krw_per_min'] = display_df['vol_delta_krw'] / elapsed_min

    # 데이터 가공: 메타 매핑, USD 환산
    display_df['Meta'] = display_df['market'].map(META_DICT).fillna("기타")
    display_df['price_usd'] = display_df['trade_price_curr'] / usd_rate
    display_df['vol_delta_usd_thousands'] = (
        (display_df['vol_delta_krw'] * 1_000_000) / usd_rate / 1_000
    )

    # 2. 비트코인 디커플링 지수 판별 및 등락률 포맷
    btc_is_down = st.session_state.btc_change_rate < 0

    def format_change_rate(row):
        chg = row['signed_change_rate_curr']
        text = f"+{chg * 100:.2f}%" if chg > 0 else f"{chg * 100:.2f}%"
        
        # BTC 하락 중 + 알트 상승 + 분당 유입 속도 10백만 원 이상 = 디커플링(세력 펌핑 의심)
        if btc_is_down and chg > 0.001 and row['velocity_krw_per_min'] > 10: 
            return f"🛡️ 역주행 {text}"
        elif chg > 0:
            return f"🔺 {text}"
        elif chg < 0:
            return f"🔻 {text}"
        return f"➖ {text}"

    display_df['등락률'] = display_df.apply(format_change_rate, axis=1)

    # 상위 10종목 추출 (기존 단순 누적액 대신 '유입 속도' 기준 정렬)
    top_coins = display_df.sort_values(
        by='velocity_krw_per_min', ascending=False
    ).head(10).reset_index(drop=True)

    # --- RSI 조회: 탭에 따라 캔들 단위 자동 매칭 ---
    # 10분 탭 → 10분봉 RSI, 1시간 탭 → 60분봉 RSI
    rsi_unit = 10 if "10분" in label else 60
    with st.spinner(f"{label} RSI({rsi_unit}분봉) 산출 중..."):
        top_coins['RSI'] = top_coins['market'].apply(
            lambda m: fetch_rsi(m, unit=rsi_unit)
        )

    # 상단 상태 메시지 + 탭 전용 리셋 버튼
    info_col, reset_col = st.columns([7, 3])
    with info_col:
        if start_time:
            st.success(
                f"📍 **{label} 추적 가동 중** | "
                f"시작: {start_time.strftime('%H:%M:%S')} | "
                f"경과: {elapsed_min:.1f}분"
            )
    with reset_col:
        if st.button(
            f"🔄 {label} 기준점 리셋",
            key=f"reset_{baseline_key}",
            use_container_width=True
        ):
            st.session_state[baseline_key] = pd.DataFrame()
            time_key = baseline_key.replace('baseline', 'start_time')
            st.session_state[time_key] = None
            st.rerun()

    # 시각화 레이아웃: 도넛 차트 + 막대 차트
    col1, col2 = st.columns(2)
    with col1:
        meta_grouped = (
            display_df[~display_df['Meta'].isin(["대장", "기타"])]
            .groupby('Meta')['vol_delta_krw'].sum().reset_index()
        )
        meta_grouped = meta_grouped[meta_grouped['vol_delta_krw'] > 0]

        if not meta_grouped.empty:
            fig_pie = px.pie(
                meta_grouped, values='vol_delta_krw', names='Meta',
                title=f'🔥 {label} 세력 자금 메타 점유율',
                hole=0.5,
                color_discrete_sequence=px.colors.qualitative.Bold
            )
            fig_pie.update_traces(textposition='inside', textinfo='percent+label')
            fig_pie.update_layout(
                margin=dict(t=50, b=0, l=0, r=0), showlegend=True,
                legend=dict(
                    orientation="h", yanchor="bottom", y=-0.1,
                    xanchor="center", x=0.5
                )
            )
            st.plotly_chart(fig_pie, use_container_width=True, key=f"pie_{baseline_key}")
        else:
            st.warning(f"💡 {label} 구간에서 유의미한 자금 유입이 감지되지 않았습니다.")

    with col2:
        fig_bar = px.bar(
            top_coins, x='korean_name_curr', y='vol_delta_usd_thousands',
            color='Meta',
            labels={'vol_delta_usd_thousands': '누적 유입 자금 (천 달러, $K)'},
            title=f'🚀 {label} 자금 유입 TOP 10 ($)'
        )
        st.plotly_chart(fig_bar, use_container_width=True, key=f"bar_{baseline_key}")

    st.write("---")
    
    # 비트코인 상태 표시 뱃지 
    btc_status = f"🔻 BTC 하락 중({st.session_state.btc_change_rate*100:.2f}%) - 🛡️ 역주행 종목 주목!" if btc_is_down else f"🔺 BTC 상승 중({st.session_state.btc_change_rate*100:.2f}%)"
    
    st.subheader(
        f"📋 {label} 자금 흐름 모니터링 보드 "
        f"({st.session_state.current_time} 기준) | 👑 {btc_status}"
    )

    # 최종 테이블 가공 (Velocity 및 누적 유입액 모두 포함)
    final_table = pd.DataFrame({
        "코인명": top_coins['korean_name_curr'],
        "메타 테마": top_coins['Meta'],
        "현재가 (KRW)": top_coins['trade_price_curr'],
        "현재가 (USD)": top_coins['price_usd'],
        "실시간 등락": top_coins['등락률'],
        "RSI": top_coins['RSI'],
        "분당 유입 속도 (백만)": top_coins['velocity_krw_per_min'],
        "유입 화력 게이지": top_coins['velocity_krw_per_min'],
        "총 누적 유입액 (백만)": top_coins['vol_delta_krw']
    })

    max_vel = (
        float(final_table["분당 유입 속도 (백만)"].max())
        if not final_table.empty else 100.0
    )

    st.dataframe(
        final_table,
        column_config={
            "현재가 (KRW)": st.column_config.NumberColumn(
                "현재가 (원)", format="%d ₩"
            ),
            "현재가 (USD)": st.column_config.NumberColumn(
                "현재가 (달러)", format="$ %.4f"
            ),
            "RSI": st.column_config.ProgressColumn(
                f"RSI ({rsi_unit}분봉)",
                help="30 이하: 과매도 🟢 / 70 이상: 과매수 🔴",
                min_value=0, max_value=100, format="%.1f"
            ),
            "분당 유입 속도 (백만)": st.column_config.NumberColumn(
                "분당 유입 (백만 원/min)", format="%d 백만/min"
            ),
            "유입 화력 게이지": st.column_config.ProgressColumn(
                "분당 화력 지수 (속도)",
                min_value=0,
                max_value=max_vel if max_vel > 0 else 100,
                format="%d"
            ),
            "총 누적 유입액 (백만)": st.column_config.NumberColumn(
                "누적 유입액 (백만 원)", format="%d 백만"
            ),
        },
        use_container_width=True, hide_index=True,
        key=f"table_{baseline_key}"
    )
 


# --- 탭 구성: 스캘핑 vs 스윙 vs 수동 추적 ---
tab1, tab2, tab3 = st.tabs([
    "⏱️ 10분 집중 추적 (자동)", 
    "⏳ 1시간 추세 추적 (자동)",
    "🎯 사용자 지정 추적 (수동)"
])

with tab1:
    st.caption("💨 10분 주기 자동 리셋. 단기 회전율과 순간 쏠림 포착 (분당 유입 속도 기준)")
    render_dashboard(st.session_state.df_10m, "10분 유입", st.session_state.start_time_10m, "baseline_10m")

with tab2:
    st.caption("🌊 1시간 주기 자동 리셋. 추세의 견고함과 누적 매집 강도 확인")
    render_dashboard(st.session_state.df_60m, "1시간 유입", st.session_state.start_time_60m, "baseline_60m")

with tab3:
    st.caption("🔒 사용자가 원하는 시점부터 무한대로 누적되는 수동 추적기")
    
    if st.session_state.baseline_custom.empty:
        st.info("💡 타겟팅할 이벤트나 뉴스가 발생했나요? 아래 버튼을 눌러 현 시점부터 자금 이동을 추적하세요.")
        if st.button("▶️ 수동 추적 기준점 설정", use_container_width=True):
            init_df = fetch_upbit_data()
            st.session_state.baseline_custom = init_df
            st.session_state.start_time_custom = datetime.now()
            st.session_state.df_custom = make_init_df(init_df)
            st.rerun()
    else:
        render_dashboard(st.session_state.df_custom, "수동 추적", st.session_state.start_time_custom, "baseline_custom")