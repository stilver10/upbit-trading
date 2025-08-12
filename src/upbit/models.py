from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any, List
from decimal import Decimal


@dataclass
class CandleData:
    """분 캔들 데이터"""
    market: str
    candle_date_time_utc: str
    candle_date_time_kst: str
    opening_price: float
    high_price: float
    low_price: float
    trade_price: float  # 종가
    timestamp: int  # 해당 캔들에서 마지막 틱이 저장된 시각
    candle_acc_trade_price: float  # 누적 거래 금액
    candle_acc_trade_volume: float  # 누적 거래량
    unit: int  # 분 단위(유닛)


@dataclass
class TickerData:
    """현재가 정보"""
    market: str
    trade_date: str
    trade_time: str  # 최근 거래 시각(UTC) 포맷: HHmmss
    trade_date_kst: str
    trade_time_kst: str
    trade_timestamp: int  # 최근 거래 일시(UTC) 포맷: Unix Timestamp
    opening_price: float
    high_price: float
    low_price: float
    trade_price: float
    prev_closing_price: float  # 전일 종가(UTC 0시 기준)
    change: str  # 'EVEN : 보합', 'RISE : 상승', 'FALL : 하락'
    change_price: float
    change_rate: float
    signed_change_price: float
    signed_change_rate: float
    trade_volume: float
    acc_trade_price: float
    acc_trade_price_24h: float
    acc_trade_volume: float
    acc_trade_volume_24h: float
    highest_52_week_price: float
    highest_52_week_date: str
    lowest_52_week_price: float
    lowest_52_week_date: str
    timestamp: int


@dataclass
class OrderRequest:
    """주문 요청"""
    market: str
    side: str  # 'bid' (매수) or 'ask' (매도)
    ord_type: str  # 'limit', 'price', 'market', 'best'
    volume: Optional[str] = None  # 주문량 (market 매도, limit 매수/매도시 필수)
    price: Optional[str] = None   # 주문가격 (limit, price 주문시 필수)
    identifier: Optional[str] = None  # 조회용 사용자 지정값
    time_in_force: Optional[str] = None  # 'ioc', 'fok', 'post_only'
    smp_type: Optional[str] = None  # Self-Match Prevention


@dataclass
class OrderResponse:
    """주문 응답"""
    uuid: str  # 주문의 고유 아이디
    side: str
    ord_type: str
    price: Optional[str]
    state: str  # 'wait', 'watch', 'done', 'cancel'
    market: str
    created_at: str
    volume: Optional[str]
    remaining_volume: Optional[str]
    reserved_fee: str
    remaining_fee: str
    paid_fee: str
    locked: str
    executed_volume: str
    trades_count: int
    time_in_force: str  # IOC, FOK, Post Only 설정
    identifier: Optional[str] = None
    smp_type: Optional[str] = None
    prevented_volume: Optional[str] = None
    prevented_locked: Optional[str] = None


@dataclass
class Account:
    """계좌 정보"""
    currency: str
    balance: str  # NumberString으로 전달됨
    locked: str   # NumberString으로 전달됨
    avg_buy_price: str  # NumberString으로 전달됨
    avg_buy_price_modified: bool
    unit_currency: str


@dataclass
class OrderInfo:
    """주문 정보 (대기/종료 주문 조회용)"""
    uuid: str
    side: str
    ord_type: str
    price: Optional[str]
    state: str
    market: str
    created_at: str
    volume: Optional[str]
    remaining_volume: Optional[str]
    reserved_fee: str
    remaining_fee: str
    paid_fee: str
    locked: str
    executed_volume: str
    executed_funds: str
    trades_count: int
    time_in_force: str
    identifier: Optional[str] = None
    smp_type: Optional[str] = None
    prevented_volume: Optional[str] = None
    prevented_locked: Optional[str] = None

@dataclass
class APIError:
    """API 에러 정보"""
    error: Dict[str, Any]
    
    @property
    def name(self) -> str:
        return self.error.get('name', 'UnknownError')
    
    @property
    def message(self) -> str:
        return self.error.get('message', 'Unknown error occurred')


class UpbitAPIException(Exception):
    """업비트 API 예외"""
    def __init__(self, error_info: APIError):
        self.error_info = error_info
        super().__init__(f"{error_info.name}: {error_info.message}")


class RateLimitException(UpbitAPIException):
    """요청 제한 예외"""
    pass


class InsufficientFundsException(UpbitAPIException):
    """잔고 부족 예외"""
    pass


class InvalidOrderException(UpbitAPIException):
    """잘못된 주문 예외"""
    pass


class OrderNotFoundException(UpbitAPIException):
    """주문 찾기 실패 예외"""
    pass


class ValidationException(Exception):
    """데이터 검증 실패 예외"""
    pass