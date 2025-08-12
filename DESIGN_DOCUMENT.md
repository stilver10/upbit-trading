# 업비트 자동거래 시스템 설계 문서
> 버전: 1.0  
> 작성일: 2025-08-12  
> 최종 수정: 2025-08-12  

## 📋 목차
1. [프로젝트 개요](#1-프로젝트-개요)
2. [시스템 아키텍처](#2-시스템-아키텍처)
3. [모듈 상세 설계](#3-모듈-상세-설계)
4. [데이터 구조](#4-데이터-구조)
5. [API 설계](#5-api-설계)
6. [설정 파일 구조](#6-설정-파일-구조)
7. [보안 및 안전장치](#7-보안-및-안전장치)
8. [개발 가이드라인](#8-개발-가이드라인)
9. [배포 및 운영](#9-배포-및-운영)
10. [확장성 계획](#10-확장성-계획)

---

## 1. 프로젝트 개요

### 1.1 프로젝트 목적
- **주목적**: 업비트 거래소를 통한 비트코인 자동거래
- **대상**: 비전공자도 쉽게 사용할 수 있는 시스템
- **핵심가치**: 설정 기반 전략 변경, 모듈화, 안전성

### 1.2 핵심 기능
- ✅ 다양한 거래 전략 지원 (DCA, RSI, 볼린저밴드, 이동평균 등)
- ✅ YAML 기반 쉬운 설정 변경
- ✅ 실시간 모니터링 대시보드
- ✅ 안전장치 (손실 제한, 거래량 제한)
- ✅ 백테스팅 기능
- ✅ 거래 내역 로깅 및 분석

### 1.3 기술 스택
```yaml
Backend: Python 3.9+
API Framework: FastAPI
Database: SQLite (개발), PostgreSQL (운영)
Configuration: YAML
Frontend: React + TypeScript
WebSocket: Socket.IO
Containerization: Docker
```

---

## 2. 시스템 아키텍처

### 2.1 전체 시스템 구조
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Web Dashboard │    │   Config Files  │    │   Upbit API     │
│   (React)       │    │   (YAML)        │    │   (REST/WS)     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │ HTTP/WebSocket        │ File I/O              │ HTTPS/WS
         ▼                       ▼                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Core Trading Engine                        │
│  ┌───────────────┐  ┌─────────────┐  ┌─────────────────────┐   │
│  │   Strategy    │  │ Indicators  │  │   Risk Management   │   │
│  │   Manager     │  │  Library    │  │                     │   │
│  └───────────────┘  └─────────────┘  └─────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   SQLite DB     │    │   Log Files     │    │   Notifications │
│   (Trade Data)  │    │   (Debug/Info)  │    │   (Telegram)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### 2.2 디렉토리 구조
```
upbit-trader/
├── README.md
├── DESIGN_DOCUMENT.md          # 이 문서
├── docker-compose.yml
├── requirements.txt
├── .env.template
│
├── config/                     # 설정 파일들
│   ├── trading.yaml           # 메인 거래 설정
│   ├── api.yaml               # API 키 설정
│   ├── strategies/            # 전략별 설정
│   │   ├── dca.yaml
│   │   ├── rsi.yaml
│   │   └── custom.yaml
│   └── indicators/            # 지표 기본 설정
│       ├── rsi.yaml
│       ├── bollinger.yaml
│       └── sma.yaml
│
├── src/                       # 소스 코드
│   ├── __init__.py
│   ├── main.py               # 애플리케이션 진입점
│   │
│   ├── core/                 # 핵심 엔진
│   │   ├── __init__.py
│   │   ├── engine.py         # 메인 거래 엔진
│   │   ├── scheduler.py      # 작업 스케줄러
│   │   └── config_manager.py # 설정 관리
│   │
│   ├── upbit/                # 업비트 API 연동
│   │   ├── __init__.py
│   │   ├── client.py         # REST API 클라이언트
│   │   ├── websocket.py      # WebSocket 연결
│   │   └── models.py         # 데이터 모델
│   │
│   ├── indicators/           # 기술적 지표 라이브러리
│   │   ├── __init__.py
│   │   ├── base.py          # 지표 베이스 클래스
│   │   ├── trend/           # 추세 지표
│   │   │   ├── __init__.py
│   │   │   ├── sma.py       # 단순이동평균
│   │   │   ├── ema.py       # 지수이동평균
│   │   │   └── macd.py      # MACD
│   │   ├── momentum/        # 모멘텀 지표
│   │   │   ├── __init__.py
│   │   │   ├── rsi.py       # RSI
│   │   │   └── stochastic.py # 스토캐스틱
│   │   └── volatility/      # 변동성 지표
│   │       ├── __init__.py
│   │       ├── bollinger.py # 볼린저밴드
│   │       └── atr.py       # ATR
│   │
│   ├── strategies/          # 거래 전략
│   │   ├── __init__.py
│   │   ├── base.py         # 전략 베이스 클래스
│   │   ├── dca.py          # 분할매수 전략
│   │   ├── rsi_strategy.py # RSI 기반 전략
│   │   └── combined.py     # 복합 전략
│   │
│   ├── risk/               # 리스크 관리
│   │   ├── __init__.py
│   │   ├── position_manager.py  # 포지션 관리
│   │   └── risk_checker.py      # 리스크 체크
│   │
│   ├── data/               # 데이터 처리
│   │   ├── __init__.py
│   │   ├── database.py     # 데이터베이스 연결
│   │   ├── models.py       # ORM 모델
│   │   └── price_feed.py   # 가격 데이터 수집
│   │
│   ├── api/                # FastAPI 웹 서버
│   │   ├── __init__.py
│   │   ├── app.py          # FastAPI 앱
│   │   ├── routes/         # API 라우트
│   │   │   ├── trading.py
│   │   │   ├── config.py
│   │   │   └── monitoring.py
│   │   └── websocket.py    # WebSocket 핸들러
│   │
│   └── utils/              # 유틸리티
│       ├── __init__.py
│       ├── logger.py       # 로깅 설정
│       ├── notifications.py # 알림 시스템
│       └── helpers.py      # 헬퍼 함수들
│
├── web/                    # 프론트엔드 (React)
│   ├── package.json
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── utils/
│   └── public/
│
├── logs/                   # 로그 파일들
│   ├── trading.log
│   ├── error.log
│   └── debug.log
│
├── data/                   # 데이터 파일들
│   ├── database.db
│   └── backtest/
│
└── tests/                  # 테스트 코드
    ├── unit/
    ├── integration/
    └── fixtures/
```

---

## 3. 모듈 상세 설계

### 3.1 Core Engine (core/)
#### engine.py - 메인 거래 엔진
```python
class TradingEngine:
    def __init__(self):
        self.config = ConfigManager()
        self.upbit_client = UpbitClient()
        self.strategy_manager = StrategyManager()
        self.risk_manager = RiskManager()
        self.is_running = False
    
    async def start(self):
        """거래 시작"""
        pass
    
    async def stop(self):
        """거래 중단"""
        pass
    
    async def execute_strategy(self):
        """전략 실행"""
        pass
```

#### config_manager.py - 설정 관리
```python
class ConfigManager:
    def __init__(self):
        self.trading_config = None
        self.strategy_configs = {}
        self.indicator_configs = {}
    
    def load_configs(self):
        """모든 설정 파일 로드"""
        pass
    
    def reload_config(self, config_type: str):
        """특정 설정 리로드"""
        pass
    
    def validate_config(self, config: dict) -> bool:
        """설정 유효성 검증"""
        pass
```

### 3.2 Indicators Library (indicators/)
#### base.py - 지표 베이스 클래스
```python
from abc import ABC, abstractmethod
from typing import List, Dict, Any
import pandas as pd

class BaseIndicator(ABC):
    def __init__(self, period: int = 14):
        self.period = period
        self.cache = {}
    
    @abstractmethod
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """지표 계산 (서브클래스에서 구현)"""
        pass
    
    def get_signal(self, data: pd.DataFrame) -> Dict[str, Any]:
        """매매 신호 생성"""
        pass
```

#### rsi.py - RSI 지표 예시
```python
class RSI(BaseIndicator):
    def __init__(self, period: int = 14, oversold: float = 30, overbought: float = 70):
        super().__init__(period)
        self.oversold = oversold
        self.overbought = overbought
    
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """RSI 계산"""
        # RSI 계산 로직
        pass
    
    def get_signal(self, data: pd.DataFrame) -> Dict[str, Any]:
        rsi_values = self.calculate(data)
        current_rsi = rsi_values.iloc[-1]
        
        return {
            'indicator': 'RSI',
            'value': current_rsi,
            'signal': 'BUY' if current_rsi < self.oversold else 'SELL' if current_rsi > self.overbought else 'HOLD',
            'strength': abs(current_rsi - 50) / 50  # 신호 강도
        }
```

### 3.3 Strategies (strategies/)
#### base.py - 전략 베이스 클래스
```python
from abc import ABC, abstractmethod
from typing import Dict, List, Any

class BaseStrategy(ABC):
    def __init__(self, name: str, config: Dict[str, Any]):
        self.name = name
        self.config = config
        self.indicators = []
        self.position = None
        self.setup_indicators()
    
    @abstractmethod
    def setup_indicators(self):
        """사용할 지표들 설정"""
        pass
    
    @abstractmethod
    def should_buy(self, market_data: Dict[str, Any]) -> bool:
        """매수 신호 판단"""
        pass
    
    @abstractmethod
    def should_sell(self, market_data: Dict[str, Any]) -> bool:
        """매도 신호 판단"""
        pass
    
    def execute(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """전략 실행"""
        pass
```

---

## 4. 데이터 구조

### 4.1 데이터베이스 스키마
```sql
-- 거래 내역
CREATE TABLE trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME NOT NULL,
    market VARCHAR(10) NOT NULL,  -- 'KRW-BTC'
    side VARCHAR(4) NOT NULL,     -- 'BUY' or 'SELL'
    price DECIMAL(20,8) NOT NULL,
    volume DECIMAL(20,8) NOT NULL,
    fee DECIMAL(20,8) NOT NULL,
    strategy VARCHAR(50),
    order_id VARCHAR(100),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 가격 데이터 (캔들)
CREATE TABLE price_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    market VARCHAR(10) NOT NULL,
    timestamp DATETIME NOT NULL,
    open_price DECIMAL(20,8) NOT NULL,
    high_price DECIMAL(20,8) NOT NULL,
    low_price DECIMAL(20,8) NOT NULL,
    close_price DECIMAL(20,8) NOT NULL,
    volume DECIMAL(20,8) NOT NULL,
    timeframe VARCHAR(5) NOT NULL,  -- '1m', '5m', '1h', '1d'
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(market, timestamp, timeframe)
);

-- 전략 실행 로그
CREATE TABLE strategy_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME NOT NULL,
    strategy VARCHAR(50) NOT NULL,
    action VARCHAR(20) NOT NULL,  -- 'BUY', 'SELL', 'HOLD', 'ERROR'
    price DECIMAL(20,8),
    indicators TEXT,  -- JSON 형태의 지표 값들
    reason TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 포트폴리오 상태
CREATE TABLE portfolio (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME NOT NULL,
    market VARCHAR(10) NOT NULL,
    balance DECIMAL(20,8) NOT NULL,
    avg_buy_price DECIMAL(20,8),
    total_value DECIMAL(20,8) NOT NULL,
    profit_loss DECIMAL(20,8),
    profit_rate DECIMAL(10,4),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### 4.2 핵심 데이터 모델
```python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any

@dataclass
class MarketData:
    market: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float

@dataclass
class TradeOrder:
    market: str
    side: str  # 'BUY' or 'SELL'
    ord_type: str  # 'limit', 'market'
    price: Optional[float] = None
    volume: Optional[float] = None

@dataclass
class TradeResult:
    success: bool
    order_id: Optional[str] = None
    message: str = ""
    executed_price: Optional[float] = None
    executed_volume: Optional[float] = None

@dataclass
class StrategySignal:
    action: str  # 'BUY', 'SELL', 'HOLD'
    confidence: float  # 0.0 ~ 1.0
    price: Optional[float] = None
    volume: Optional[float] = None
    indicators: Dict[str, Any] = None
    reason: str = ""
```

---

## 5. API 설계

### 5.1 REST API 엔드포인트
```python
# FastAPI 라우트 설계

# 거래 관련
POST   /api/trading/start          # 거래 시작
POST   /api/trading/stop           # 거래 중단  
GET    /api/trading/status         # 거래 상태 조회
GET    /api/trading/history        # 거래 내역 조회

# 설정 관리
GET    /api/config/trading         # 거래 설정 조회
PUT    /api/config/trading         # 거래 설정 수정
GET    /api/config/strategies      # 전략 목록 조회
GET    /api/config/strategies/{id} # 특정 전략 설정 조회
PUT    /api/config/strategies/{id} # 전략 설정 수정

# 모니터링
GET    /api/monitoring/portfolio   # 포트폴리오 현황
GET    /api/monitoring/performance # 수익률 분석
GET    /api/monitoring/indicators  # 지표 현재값

# 백테스팅
POST   /api/backtest/run          # 백테스팅 실행
GET    /api/backtest/results/{id}  # 백테스팅 결과 조회

# 시장 데이터
GET    /api/market/price/{market}  # 현재가 조회
GET    /api/market/candles/{market} # 캔들 데이터 조회
```

### 5.2 WebSocket 이벤트
```python
# 실시간 이벤트
{
    "event": "price_update",
    "data": {
        "market": "KRW-BTC",
        "price": 45000000,
        "timestamp": "2025-08-12T10:30:00Z"
    }
}

{
    "event": "trade_executed", 
    "data": {
        "side": "BUY",
        "price": 45000000,
        "volume": 0.001,
        "strategy": "rsi_strategy"
    }
}

{
    "event": "strategy_signal",
    "data": {
        "strategy": "rsi_strategy",
        "signal": "BUY",
        "confidence": 0.85,
        "indicators": {
            "rsi": 25.3,
            "bb_position": "lower"
        }
    }
}
```

---

## 6. 설정 파일 구조

### 6.1 메인 거래 설정 (config/trading.yaml)
```yaml
# 기본 거래 설정
trading:
  market: "KRW-BTC"
  budget: 1000000        # 총 거래 예산 (원)
  active_strategy: "rsi_bollinger"  # 활성 전략
  
  # 주문 설정
  order:
    type: "market"       # market, limit
    amount_percent: 10   # 예산 대비 1회 주문 비율 (%)
    
  # 시간 설정  
  schedule:
    check_interval: 60   # 신호 체크 간격 (초)
    trading_hours:
      start: "09:00"
      end: "23:30"
    exclude_weekends: false

# 리스크 관리
risk_management:
  max_loss_percent: 5    # 최대 손실률 (%)
  max_daily_trades: 10   # 일일 최대 거래 횟수
  stop_loss_percent: 2   # 스탑로스 (%)
  take_profit_percent: 5 # 익절 (%)
  
  # 안전장치
  emergency_stop:
    consecutive_losses: 3  # 연속 손실 횟수
    daily_loss_limit: 100000  # 일일 손실 한도

# 알림 설정
notifications:
  telegram:
    enabled: true
    bot_token: "${TELEGRAM_BOT_TOKEN}"
    chat_id: "${TELEGRAM_CHAT_ID}"
    events:
      - trade_executed
      - emergency_stop
      - daily_summary
  
  email:
    enabled: false
    smtp_server: "smtp.gmail.com"
    smtp_port: 587
```

### 6.2 전략 설정 예시 (config/strategies/rsi_bollinger.yaml)
```yaml
strategy:
  name: "RSI + Bollinger Bands Strategy"
  description: "RSI 과매도/과매수 구간과 볼린저밴드 이탈을 이용한 전략"
  
  # 사용 지표
  indicators:
    rsi:
      period: 14
      oversold: 30
      overbought: 70
    
    bollinger_bands:
      period: 20
      std_deviation: 2
      
    sma_50:
      period: 50
  
  # 매수 조건
  buy_conditions:
    - "rsi < oversold"
    - "close < bb_lower"
    - "close > sma_50"  # 상승 추세에서만
  
  buy_logic: "all"  # all: 모든 조건, any: 하나라도
  
  # 매도 조건  
  sell_conditions:
    - "rsi > overbought"
    - "close > bb_upper"
  
  sell_logic: "any"
  
  # 전략 파라미터
  parameters:
    min_volume: 1000000      # 최소 거래량
    price_change_threshold: 0.5  # 최소 가격 변동률 (%)
```

### 6.3 지표 설정 (config/indicators/rsi.yaml)
```yaml
rsi:
  default_config:
    period: 14
    oversold: 30
    overbought: 70
  
  # 다양한 프리셋
  presets:
    conservative:
      oversold: 25
      overbought: 75
      
    aggressive:  
      oversold: 35
      overbought: 65
      
    scalping:
      period: 9
      oversold: 20
      overbought: 80
  
  # 지표 설명
  description: "Relative Strength Index - 가격 모멘텀 측정 지표"
  interpretation:
    oversold: "과매도 구간, 매수 신호 가능성"
    overbought: "과매수 구간, 매도 신호 가능성"
    divergence: "가격과 RSI 다이버전스 확인 필요"
```

---

## 7. 보안 및 안전장치

### 7.1 API 키 보안
```yaml
# .env 파일
UPBIT_ACCESS_KEY=your_access_key_here
UPBIT_SECRET_KEY=your_secret_key_here
TELEGRAM_BOT_TOKEN=your_telegram_token
TELEGRAM_CHAT_ID=your_chat_id

# config/api.yaml
upbit:
  access_key: "${UPBIT_ACCESS_KEY}"
  secret_key: "${UPBIT_SECRET_KEY}"
  server_url: "https://api.upbit.com"
  
  # 권한 제한
  permissions:
    read: true
    trade: true
    withdraw: false  # 출금 권한은 절대 사용하지 않음
```

### 7.2 거래 안전장치
```python
class SafetyChecker:
    def __init__(self, config):
        self.max_loss_percent = config['risk_management']['max_loss_percent']
        self.max_daily_trades = config['risk_management']['max_daily_trades']
        self.daily_trades_count = 0
        self.daily_loss = 0
    
    def can_trade(self, trade_amount: float) -> tuple[bool, str]:
        """거래 가능 여부 확인"""
        
        # 일일 거래 횟수 체크
        if self.daily_trades_count >= self.max_daily_trades:
            return False, "일일 최대 거래 횟수 초과"
        
        # 손실률 체크
        if self.daily_loss >= trade_amount * (self.max_loss_percent / 100):
            return False, "일일 최대 손실률 초과"
        
        # 거래 시간 체크
        if not self.is_trading_hours():
            return False, "거래 시간 외"
            
        return True, "거래 가능"
    
    def is_trading_hours(self) -> bool:
        """거래 시간 확인"""
        # 거래 시간 로직
        pass
```

### 7.3 데이터 검증
```python
def validate_order(order: TradeOrder) -> bool:
    """주문 데이터 유효성 검증"""
    
    # 필수 필드 확인
    if not order.market or not order.side:
        return False
    
    # 가격/수량 범위 확인
    if order.price and order.price <= 0:
        return False
        
    if order.volume and order.volume <= 0:
        return False
    
    # 시장별 최소 주문 금액 확인
    min_order_amount = get_min_order_amount(order.market)
    if order.price * order.volume < min_order_amount:
        return False
        
    return True
```

---

## 8. 개발 가이드라인

### 8.1 코드 스타일
```python
# 1. 타입 힌트 필수 사용
def calculate_rsi(prices: List[float], period: int = 14) -> List[float]:
    pass

# 2. 독스트링 작성
def execute_trade(order: TradeOrder) -> TradeResult:
    """
    거래 주문을 실행합니다.
    
    Args:
        order: 거래 주문 정보
        
    Returns:
        거래 실행 결과
        
    Raises:
        APIError: API 호출 실패시
        ValidationError: 주문 정보 검증 실패시
    """
    pass

# 3. 로깅 활용
import logging
logger = logging.getLogger(__name__)

def risky_operation():
    try:
        # 위험한 작업
        logger.info("거래 주문 실행 시작")
        result = execute_order()
        logger.info(f"거래 성공: {result}")
        return result
    except Exception as e:
        logger.error(f"거래 실패: {e}")
        raise
```

### 8.2 테스트 가이드라인
```python
# tests/unit/indicators/test_rsi.py
import pytest
from src.indicators.momentum.rsi import RSI

class TestRSI:
    def setup_method(self):
        self.rsi = RSI(period=14)
    
    def test_calculate_rsi(self):
        # 테스트 데이터
        prices = [100, 102, 98, 105, 103, ...]
        
        # RSI 계산
        rsi_values = self.rsi.calculate(prices)
        
        # 검증
        assert len(rsi_values) == len(prices) - 13  # period-1 만큼 적음
        assert 0 <= rsi_values[-1] <= 100  # RSI 범위 확인
    
    def test_buy_signal(self):
        # 과매도 상황에서 매수 신호 확인
        oversold_data = create_oversold_scenario()
        signal = self.rsi.get_signal(oversold_data)
        assert signal['signal'] == 'BUY'
```

### 8.3 에러 핸들링
```python
# 커스텀 예외 정의
class TradingError(Exception):
    """거래 관련 기본 예외"""
    pass

class InsufficientFundsError(TradingError):
    """잔고 부족 예외"""
    pass

class APIError(TradingError):
    """API 호출 실패 예외"""
    pass

# 에러 핸들링 패턴
async def execute_strategy():
    try:
        signal = await strategy.get_signal()
        if signal.action == 'BUY':
            result = await trader.buy(signal.price, signal.volume)
            
    except InsufficientFundsError:
        logger.warning("잔고 부족으로 거래 건너뜀")
        await notify_user("잔고가 부족합니다")
        
    except APIError as e:
        logger.error(f"API 오류 발생: {e}")
        await asyncio.sleep(10)  # 재시도 전 대기
        
    except Exception as e:
        logger.critical(f"예상치 못한 오류: {e}")
        await emergency_stop()
```

---

## 9. 배포 및 운영

### 9.1 Docker 구성
```dockerfile
# Dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY src/ src/
COPY config/ config/

CMD ["python", "-m", "src.main"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  trading-bot:
    build: .
    environment:
      - UPBIT_ACCESS_KEY=${UPBIT_ACCESS_KEY}
      - UPBIT_SECRET_KEY=${UPBIT_SECRET_KEY}
    volumes:
      - ./config:/app/config
      - ./logs:/app/logs
      - ./data:/app/data
    restart: unless-stopped
  
  web-dashboard:
    build: ./web
    ports:
      - "3000:3000"
    depends_on:
      - trading-bot
```

### 9.2 모니터링 및 로깅
```python
# 로깅 설정
import logging
import logging.handlers

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.handlers.RotatingFileHandler(
                'logs/trading.log',
                maxBytes=10*1024*1024,  # 10MB
                backupCount=5
            ),
            logging.StreamHandler()
        ]
    )
```

### 9.3 헬스 체크
```python
# API 헬스 체크 엔드포인트
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "trading_active": engine.is_running,
        "upbit_connection": await check_upbit_connection()
    }
```

---

## 10. 확장성 계획

### 10.1 다중 거래소 지원
```python
# 거래소 추상화
class ExchangeInterface(ABC):
    @abstractmethod
    async def get_balance(self) -> Dict[str, float]:
        pass
    
    @abstractmethod  
    async def place_order(self, order: TradeOrder) -> TradeResult:
        pass

class UpbitExchange(ExchangeInterface):
    # 업비트 구현
    pass

class BinanceExchange(ExchangeInterface):
    # 바이낸스 구현 (향후)
    pass
```

### 10.2 고급 전략 지원
```python
# ML 기반 전략 인터페이스
class MLStrategy(BaseStrategy):
    def __init__(self, model_path: str):
        self.model = load_model(model_path)
    
    def should_buy(self, market_data) -> bool:
        features = self.extract_features(market_data)
        prediction = self.model.predict(features)
        return prediction > 0.7
```

### 10.3 멀티 코인 거래
```yaml
# 멀티 코인 설정 예시
trading:
  markets:
    - symbol: "KRW-BTC"
      strategy: "rsi_bollinger" 
      budget_percent: 50
      
    - symbol: "KRW-ETH"
      strategy: "dca"
      budget_percent: 30
      
    - symbol: "KRW-ADA"
      strategy: "macd_cross"
      budget_percent: 20
```

---

## 📚 참고 자료

### 업비트 API 문서
- REST API: https://docs.upbit.com/reference
- WebSocket API: https://docs.upbit.com/reference/websocket-ticker

### 기술적 지표 참고
- TA-Lib: https://github.com/mrjbq7/ta-lib
- Pandas-TA: https://github.com/twopirllc/pandas-ta

### 보안 가이드
- 암호화폐 거래 보안 가이드
- API 키 관리 모범 사례

---

*이 문서는 프로젝트 진행에 따라 지속적으로 업데이트됩니다.*