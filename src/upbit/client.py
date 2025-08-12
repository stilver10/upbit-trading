import os
import jwt
import uuid
import hashlib
import json
from datetime import datetime
from urllib.parse import urlencode
from typing import List, Dict, Optional, Any
import aiohttp
import asyncio
from decimal import Decimal
import time

from .models import (
    CandleData, TickerData, OrderRequest, OrderResponse, 
    Account, OrderInfo, APIError, UpbitAPIException,
    RateLimitException, InsufficientFundsException,
    InvalidOrderException, OrderNotFoundException
)


class UpbitClient:
    """업비트 API 클라이언트"""
    
    def __init__(self, access_key: str = None, secret_key: str = None):
        self.access_key = access_key or os.getenv('UPBIT_ACCESS_KEY')
        self.secret_key = secret_key or os.getenv('UPBIT_SECRET_KEY')
        self.server_url = "https://api.upbit.com"
        
        if not self.access_key or not self.secret_key:
            raise ValueError("API 키가 설정되지 않았습니다. 환경변수나 매개변수로 제공해주세요.")
        
        # 세션 및 요청 제한 관리
        self.session = None
        self.last_request_time = {}  # 엔드포인트별 마지막 요청 시간
        self.request_counts = {}     # 엔드포인트별 요청 횟수
    
    async def __aenter__(self):
        """비동기 컨텍스트 매니저 진입"""
        if not self.session:
            self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """비동기 컨텍스트 매니저 종료"""
        if self.session:
            await self.session.close()
    
    def _create_jwt_token(self, query: Dict[str, Any] = None) -> str:
        """JWT 토큰 생성"""
        payload = {
            'access_key': self.access_key,
            'nonce': str(uuid.uuid4()),
        }
        
        if query:
            m = hashlib.sha512()
            m.update(urlencode(query, doseq=True).encode('utf-8'))
            query_hash = m.hexdigest()
            payload['query_hash'] = query_hash
            payload['query_hash_alg'] = 'SHA512'
        
        jwt_token = jwt.encode(payload, self.secret_key, algorithm='HS256')
        return f'Bearer {jwt_token}'
    
    async def _rate_limit_check(self, endpoint_type: str):
        """요청 제한 확인 및 대기"""
        current_time = time.time()
        
        # 업비트 공식 가이드 기준 요청 제한 설정
        limits = {
            'order': {'max_requests': 8, 'time_window': 1},           # 주문: 초당 8회
            'cancel_bulk': {'max_requests': 1, 'time_window': 2},     # 전체 취소: 2초당 1회
            'exchange': {'max_requests': 30, 'time_window': 1},       # 기타 거래 API: 초당 30회
            'quotation': {'max_requests': 10, 'time_window': 1},      # 시세 API: 초당 10회
            'private': {'max_requests': 30, 'time_window': 1}         # 기타 인증 API: 초당 30회
        }
        
        limit_info = limits.get(endpoint_type, limits['quotation'])
        
        if endpoint_type not in self.request_counts:
            self.request_counts[endpoint_type] = []
        
        # 시간 윈도우 외의 요청 기록 제거
        self.request_counts[endpoint_type] = [
            req_time for req_time in self.request_counts[endpoint_type]
            if current_time - req_time < limit_info['time_window']
        ]
        
        # 요청 제한 확인
        if len(self.request_counts[endpoint_type]) >= limit_info['max_requests']:
            sleep_time = limit_info['time_window'] - (current_time - self.request_counts[endpoint_type][0])
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)
        
        # 현재 요청 기록 추가
        self.request_counts[endpoint_type].append(current_time)

    async def _request(self, method: str, endpoint: str, params: Dict[str, Any] = None, 
                      auth: bool = False, endpoint_type: str = 'general') -> Dict[str, Any]:
        """HTTP 요청 실행"""
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        # 요청 제한 확인
        await self._rate_limit_check(endpoint_type)
        
        url = f"{self.server_url}{endpoint}"
        headers = {'Content-Type': 'application/json; charset=utf-8'}
        
        if auth:
            headers['Authorization'] = self._create_jwt_token(params)
        
        try:
            if method.upper() == 'GET':
                async with self.session.get(url, headers=headers, params=params) as response:
                    data = await response.json()
            elif method.upper() == 'POST':
                async with self.session.post(url, headers=headers, json=params) as response:
                    data = await response.json()
            elif method.upper() == 'DELETE':
                async with self.session.delete(url, headers=headers, params=params) as response:
                    data = await response.json()
            else:
                raise ValueError(f"지원하지 않는 HTTP 메서드: {method}")
            
            # 에러 응답 처리
            if response.status != 200:
                error_info = APIError(data)
                
                # 특정 예외 타입으로 변환
                if error_info.name == 'too_many_requests':
                    raise RateLimitException(error_info)
                elif 'insufficient' in error_info.name.lower():
                    raise InsufficientFundsException(error_info)
                elif 'order' in error_info.name.lower() and 'not_found' in error_info.name.lower():
                    raise OrderNotFoundException(error_info)
                elif 'validation' in error_info.name.lower():
                    raise InvalidOrderException(error_info)
                else:
                    raise UpbitAPIException(error_info)
            
            return data
            
        except aiohttp.ClientError as e:
            raise UpbitAPIException(APIError({'error': {'name': 'NetworkError', 'message': str(e)}}))
    
    # ===========================================
    # 공개 API (인증 불필요)
    # ===========================================
    
    async def get_market_all(self) -> List[Dict[str, Any]]:
        """마켓 코드 조회"""
        return await self._request('GET', '/v1/market/all')
    
    async def get_minutes_candles(self, unit: int, market: str, to: Optional[datetime] = None, 
                                 count: int = 200) -> List[CandleData]:
        """분(Minute) 캔들"""
        if count <= 200:
            params = {
                'market': market,
                'count': count
            }
            if to:
                params['to'] = to.strftime('%Y-%m-%dT%H:%M:%SZ')
            
            data = await self._request('GET', f'/v1/candles/minutes/{unit}', params, endpoint_type='quotation')
            return [CandleData(**candle) for candle in data]
        else:
            # 200개 초과시 나누어서 요청
            all_candles = []
            current_to = to
            remaining_count = count
            
            while remaining_count > 0:
                batch_count = min(remaining_count, 200)
                params = {
                    'market': market,
                    'count': batch_count
                }
                if current_to:
                    params['to'] = current_to.strftime('%Y-%m-%dT%H:%M:%SZ')
                
                batch_data = await self._request('GET', f'/v1/candles/minutes/{unit}', params, endpoint_type='quotation')
                batch_candles = [CandleData(**candle) for candle in batch_data]
                
                if not batch_candles:
                    break
                    
                all_candles.extend(batch_candles)
                remaining_count -= len(batch_candles)
                
                # 다음 배치를 위한 시작 시간 설정 (가장 오래된 캔들 시간)
                if batch_candles:
                    last_candle_time = datetime.fromisoformat(batch_candles[-1].candle_date_time_utc.replace('Z', '+00:00'))
                    current_to = last_candle_time
            
            return all_candles

    async def get_days_candles(self, market: str, to: Optional[datetime] = None,
                              count: int = 200, converting_price_unit: Optional[str] = None) -> List[CandleData]:
        """일(Day) 캔들"""
        if count <= 200:
            params = {
                'market': market,
                'count': count
            }
            if to:
                params['to'] = to.strftime('%Y-%m-%d')
            if converting_price_unit:
                params['convertingPriceUnit'] = converting_price_unit
            
            data = await self._request('GET', '/v1/candles/days', params, endpoint_type='quotation')
            return [CandleData(**candle) for candle in data]
        else:
            # 200개 초과시 나누어서 요청
            all_candles = []
            current_to = to
            remaining_count = count
            
            while remaining_count > 0:
                batch_count = min(remaining_count, 200)
                params = {
                    'market': market,
                    'count': batch_count
                }
                if current_to:
                    params['to'] = current_to.strftime('%Y-%m-%d')
                if converting_price_unit:
                    params['convertingPriceUnit'] = converting_price_unit
                
                batch_data = await self._request('GET', '/v1/candles/days', params, endpoint_type='quotation')
                batch_candles = [CandleData(**candle) for candle in batch_data]
                
                if not batch_candles:
                    break
                    
                all_candles.extend(batch_candles)
                remaining_count -= len(batch_candles)
                
                # 다음 배치를 위한 시작 날짜 설정
                if batch_candles:
                    last_candle_date = datetime.fromisoformat(batch_candles[-1].candle_date_time_utc.replace('Z', '+00:00'))
                    current_to = last_candle_date
            
            return all_candles

    async def get_weeks_candles(self, market: str, to: Optional[datetime] = None, count: int = 200) -> List[CandleData]:
        """주(Week) 캔들"""
        if count <= 200:
            params = {
                'market': market,
                'count': count
            }
            if to:
                params['to'] = to.strftime('%Y-%m-%d')
            
            data = await self._request('GET', '/v1/candles/weeks', params, endpoint_type='quotation')
            return [CandleData(**candle) for candle in data]
        else:
            # 200개 초과시 나누어서 요청
            all_candles = []
            current_to = to
            remaining_count = count
            
            while remaining_count > 0:
                batch_count = min(remaining_count, 200)
                params = {
                    'market': market,
                    'count': batch_count
                }
                if current_to:
                    params['to'] = current_to.strftime('%Y-%m-%d')
                
                batch_data = await self._request('GET', '/v1/candles/weeks', params, endpoint_type='quotation')
                batch_candles = [CandleData(**candle) for candle in batch_data]
                
                if not batch_candles:
                    break
                    
                all_candles.extend(batch_candles)
                remaining_count -= len(batch_candles)
                
                # 다음 배치를 위한 시작 날짜 설정
                if batch_candles:
                    last_candle_date = datetime.fromisoformat(batch_candles[-1].candle_date_time_utc.replace('Z', '+00:00'))
                    current_to = last_candle_date
            
            return all_candles

    async def get_months_candles(self, market: str, to: Optional[datetime] = None, count: int = 200) -> List[CandleData]:
        """월(Month) 캔들"""
        if count <= 200:
            params = {
                'market': market,
                'count': count
            }
            if to:
                params['to'] = to.strftime('%Y-%m')
            
            data = await self._request('GET', '/v1/candles/months', params, endpoint_type='quotation')
            return [CandleData(**candle) for candle in data]
        else:
            # 200개 초과시 나누어서 요청
            all_candles = []
            current_to = to
            remaining_count = count
            
            while remaining_count > 0:
                batch_count = min(remaining_count, 200)
                params = {
                    'market': market,
                    'count': batch_count
                }
                if current_to:
                    params['to'] = current_to.strftime('%Y-%m')
                
                batch_data = await self._request('GET', '/v1/candles/months', params, endpoint_type='quotation')
                batch_candles = [CandleData(**candle) for candle in batch_data]
                
                if not batch_candles:
                    break
                    
                all_candles.extend(batch_candles)
                remaining_count -= len(batch_candles)
                
                # 다음 배치를 위한 시작 날짜 설정
                if batch_candles:
                    last_candle_date = datetime.fromisoformat(batch_candles[-1].candle_date_time_utc.replace('Z', '+00:00'))
                    current_to = last_candle_date
            
            return all_candles
    
    async def get_ticker(self, markets: List[str]) -> List[TickerData]:
        """현재가 정보"""
        
        params = {'markets': markets}
        data = await self._request('GET', '/v1/ticker', params, endpoint_type='quotation')
        return [TickerData(**ticker) for ticker in data]

    async def get_trades_ticks(self, market: str, to: Optional[str] = None, count: Optional[int] = None,
                              cursor: Optional[str] = None, days_ago: Optional[int] = None) -> List[Dict[str, Any]]:
        """최근 체결 내역
        days_ago: 최근 체결 날짜 기준 7일 이내의 이전 데이터 조회 가능. 비워서 요청 시 가장 최근 체결 날짜 반환. (범위: 1 ~ 7)
        """
        params = {
            'market': market
        }
        if to:
            params['to'] = to
        if count:
            params['count'] = count
        if cursor:
            params['cursor'] = cursor
        if days_ago:
            params['daysAgo'] = days_ago
        
        return await self._request('GET', '/v1/trades/ticks', params, endpoint_type='quotation')
    
    # ===========================================
    # 인증이 필요한 API
    # ===========================================
    
    async def get_accounts(self) -> List[Account]:
        """전체 계좌 조회"""
        data = await self._request('GET', '/v1/accounts', auth=True, endpoint_type='exchange')
        return [Account(**account) for account in data]
    
    async def get_orders_chance(self, market: str) -> Dict[str, Any]:
        """주문 가능 정보"""
        params = {'market': market}
        return await self._request('GET', '/v1/orders/chance', params, auth=True, endpoint_type='exchange')
    
    async def get_order(self, uuid: str = None, identifier: str = None) -> OrderInfo:
        """개별 주문 조회"""
        if not uuid and not identifier:
            raise ValueError("uuid 또는 identifier 중 하나는 필수입니다.")
        
        params = {}
        if uuid:
            params['uuid'] = uuid
        if identifier:
            params['identifier'] = identifier
        
        data = await self._request('GET', '/v1/order', params, auth=True, endpoint_type='exchange')
        return OrderInfo(**data)
    
    # async def get_orders(self, market: str = None, uuids: List[str] = None, 
    #                     identifiers: List[str] = None, state: str = 'wait',
    #                     states: List[str] = None, page: int = 1, limit: int = 100,
    #                     order_by: str = 'desc') -> List[OrderInfo]:
    #     """주문 리스트 조회"""
    #     params = {
    #         'state': state,
    #         'page': page,
    #         'limit': min(limit, 100),
    #         'order_by': order_by
    #     }
        
    #     if market:
    #         params['market'] = market
    #     if uuids:
    #         params['uuids'] = uuids
    #     if identifiers:
    #         params['identifiers'] = identifiers
    #     if states:
    #         params['states'] = states
        
    #     data = await self._request('GET', '/v1/orders', params, auth=True, endpoint_type='private')
    #     return [OrderInfo(**order) for order in data]
    
    async def cancel_order(self, uuid: str = None, identifier: str = None) -> OrderInfo:
        """주문 취소"""
        if not uuid and not identifier:
            raise ValueError("uuid 또는 identifier 중 하나는 필수입니다.")
        
        params = {}
        if uuid:
            params['uuid'] = uuid
        if identifier:
            params['identifier'] = identifier

        data = await self._request('DELETE', '/v1/order', params, auth=True, endpoint_type='order')
        return OrderInfo(**data)
    
    async def place_order(self, order: OrderRequest) -> OrderResponse:
        """주문하기"""
        params = {
            'market': order.market,
            'side': order.side,
            'ord_type': order.ord_type
        }
        
        if order.volume:
            params['volume'] = order.volume
        if order.price:
            params['price'] = order.price
        if order.identifier:
            params['identifier'] = order.identifier
        if order.time_in_force:
            params['time_in_force'] = order.time_in_force
        if order.smp_type:
            params['smp_type'] = order.smp_type
        
        data = await self._request('POST', '/v1/orders', params, auth=True, endpoint_type='order')
        return OrderResponse(**data)
    
    # ===========================================
    # 편의 메서드
    # ===========================================
    
    async def buy_market_order(self, market: str, price: str) -> OrderResponse:
        """시장가 매수 주문"""
        order = OrderRequest(
            market=market,
            side='bid',
            ord_type='price',
            price=price
        )
        return await self.place_order(order)
    
    async def sell_market_order(self, market: str, volume: str) -> OrderResponse:
        """시장가 매도 주문"""
        order = OrderRequest(
            market=market,
            side='ask',
            ord_type='market',
            volume=volume
        )
        return await self.place_order(order)
    
    async def buy_limit_order(self, market: str, volume: str, price: str, 
                             identifier: Optional[str] = None, time_in_force: Optional[str] = None) -> OrderResponse:
        """지정가 매수 주문"""
        order = OrderRequest(
            market=market,
            side='bid',
            ord_type='limit',
            volume=volume,
            price=price,
            identifier=identifier,
            time_in_force=time_in_force
        )
        return await self.place_order(order)
    
    async def sell_limit_order(self, market: str, volume: str, price: str,
                              identifier: Optional[str] = None, time_in_force: Optional[str] = None) -> OrderResponse:
        """지정가 매도 주문"""
        order = OrderRequest(
            market=market,
            side='ask',
            ord_type='limit',
            volume=volume,
            price=price,
            identifier=identifier,
            time_in_force=time_in_force
        )
        return await self.place_order(order)
    
    async def get_balance(self, currency: str = 'KRW') -> Optional[Account]:
        """특정 통화의 잔고 조회"""
        accounts = await self.get_accounts()
        for account in accounts:
            if account.currency == currency:
                return account
        return None
    
    async def get_current_price(self, market: str) -> float:
        """현재가 조회"""
        ticker_data = await self.get_ticker([market])
        if ticker_data:
            return ticker_data[0].trade_price
        return 0.0
    
    async def close(self):
        """클라이언트 정리"""
        if self.session:
            await self.session.close()