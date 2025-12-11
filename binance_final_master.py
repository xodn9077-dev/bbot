# binance_final_master.py  ← 이 이름으로 저장하고 바로 실행
import ccxt
import pandas as pd
import numpy as np
import time
from datetime import datetime

# ============================= 설정 =============================
SYMBOL = 'DOGE/USDT'               # 원하는 코인 (BTC/USDT, SOL/USDT 등 다 됨)
TIMEFRAME = '5m'
LEVERAGE = 10                      # 처음엔 10배 추천
POSITION_PCT = 0.02                # 계좌의 2% 진입
MIN_VOLUME_MULTIPLIER = 2.3        # 거래량 2.3배 이상 폭발 시 진입

# ←←←←←← 여기에 너의 바이낸스 키 넣기 ←←←←←←
api_key = 'XOvwYVjAGjsnTdaJm7WdR5I8nKgBL4UON9UK3e5pTTJB9hVw5Mbor2c9rXmXfaBv'
secret_key = 'uc50np4CT7fBe744Muv3PhXeLJt680kvEJ1MijziCgXrOjgijtjexuQ5V9WjSbNT'
TESTNET = False                    # True면 데모, False면 실계좌
# ←←←←←← 끝 ←←←←←←

exchange = ccxt.binance({
    'apiKey': api_key,
    'secret': secret_key,
    'enableRateLimit': True,
    'options': {'defaultType': 'future'}
})

if TESTNET:
    # 데모/테스트넷 URL 강제 (sandbox_mode 안 쓰고 URL 오버라이드)
    exchange.urls['api']['public'] = 'https://testnet.binancefuture.com/fapi/v1'
    exchange.urls['api']['private'] = 'https://testnet.binancefuture.com/fapi/v1'
    exchange.urls['api']['fapiPublic'] = 'https://testnet.binancefuture.com/fapi/v1'
    exchange.urls['api']['fapiPrivate'] = 'https://testnet.binancefuture.com/fapi/v1'
    exchange.urls['api']['sapiPublic'] = 'https://testnet.binancefuture.com/sapi/v1'
    exchange.urls['api']['sapiPrivate'] = 'https://testnet.binancefuture.com/sapi/v1'
    print("★★★ 바이낸스 데모/테스트넷 모드 ★★★")
else:
    print("★★★ 바이낸스 실계좌 모드 ★★★")

# 5분봉 데이터 가져오기
def fetch_data():
    bars = exchange.fetch_ohlcv(SYMBOL, timeframe=TIMEFRAME, limit=100)
    df = pd.DataFrame(bars, columns=['ts', 'open', 'high', 'low', 'close', 'volume'])
    df['ts'] = pd.to_datetime(df['ts'], unit='ms')
    return df

# 거래량 폭발 감지
def volume_explosion(df):
    current_vol = df['volume'].iloc[-1]
    avg_vol = df['volume'].iloc[-21:-1].mean()
    return current_vol > avg_vol * MIN_VOLUME_MULTIPLIER

# 완벽 망치형 (롱 신호)
def is_perfect_hammer(df):
    i = -1
    o, c, h, l = df.iloc[i][['open','close','high','low']]
    body = abs(c - o)
    lower_wick = min(o, c) - l
    upper_wick = h - max(o, c)
    return lower_wick >= body * 2.5 and upper_wick <= body * 0.4 and c > o

# 완벽 슈팅스타 (숏 신호)
def is_perfect_shooting(df):
    i = -1
    o, c, h, l = df.iloc[i][['open','close','high','low']]
    body = abs(c - o)
    upper_wick = h - max(o, c)
    lower_wick = min(o, c) - l
    return upper_wick >= body * 2.5 and lower_wick <= body * 0.4 and c < o

# 메인 루프
if __name__ == '__main__':
    print(f"봇 가동 시작 - {SYMBOL} | 레버 {LEVERAGE}배 | 진입비율 {POSITION_PCT*100}%")
    
    while True:
        try:
            df = fetch_data()
            current_price = df['close'].iloc[-1]
            
            # 포지션 확인 (이미 포지션 있으면 패스)
            positions = exchange.fetch_positions([SYMBOL])
            current_pos = float(positions[0]['positionAmt'])
            
            if abs(current_pos) == 0 and volume_explosion(df):
                if is_perfect_hammer(df):
                    side = 'buy'
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] ★★★ 거래량 폭발 + 완벽 망치형 → LONG 진입 ★★★ | 가격 {current_price}")
                elif is_perfect_shooting(df):
                    side = 'sell'
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] ★★★ 거래량 폭발 + 완벽 슈팅스타 → SHORT 진입 ★★★ | 가격 {current_price}")
                else:
                    side = None
                
                if side:
                    balance = exchange.fetch_balance()['USDT']['free']
                    amount = round((balance * POSITION_PCT * LEVERAGE) / current_price, 3)
                    
                    exchange.set_leverage(LEVERAGE, SYMBOL)
                    order = exchange.create_market_order(SYMBOL, side, amount)
                    print(f"      → 주문 완료 | 수량 {amount} | 예상 진입가 {current_price}")
            
            time.sleep(15)  # 15초마다 체크
            
        except Exception as e:
            print(f"에러: {e}")
            time.sleep(10)
