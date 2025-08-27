#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Redis数据存储模块 - LLM Gateway
负责使用Redis存储请求和响应的token统计、时间记录等信息
"""

import os
import json
import redis
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, asdict
import hashlib
import threading


@dataclass
class RequestRecord:
    """请求记录数据类"""
    request_id: str
    service_name: str
    model: str
    endpoint: str
    request_tokens: int
    response_tokens: int
    total_tokens: int
    timestamp: float
    duration_ms: float
    status: str  # 'success', 'error', 'timeout'
    error_message: Optional[str] = None
    user_ip: Optional[str] = None
    user_agent: Optional[str] = None


class RedisStorage:
    """Redis存储管理器"""
    
    def __init__(self, host: str = 'localhost', port: int = 6379, 
                 db: int = 0, password: str = None, decode_responses: bool = True):
        """
        初始化Redis存储管理器
        
        Args:
            host: Redis服务器地址
            port: Redis端口
            db: 数据库编号
            password: Redis密码
            decode_responses: 是否自动解码响应
        """
        self.logger = logging.getLogger(__name__)
        
        try:
            # 创建Redis连接池
            self.pool = redis.ConnectionPool(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=decode_responses,
                max_connections=20,
                socket_timeout=5,
                socket_connect_timeout=5,
                retry_on_timeout=True
            )
            
            self.redis_client = redis.Redis(connection_pool=self.pool)
            
            # 测试连接
            self.redis_client.ping()
            self.logger.info(f"Redis连接成功: {host}:{port}/{db}")
            
        except Exception as e:
            self.logger.error(f"Redis连接失败: {e}")
            # 使用内存存储作为降级方案
            self.redis_client = None
            self._memory_storage = {}
            self._lock = threading.Lock()
            self.logger.warning("使用内存存储作为降级方案")
    
    def _is_redis_available(self) -> bool:
        """检查Redis是否可用"""
        if self.redis_client is None:
            return False
        
        try:
            self.redis_client.ping()
            return True
        except Exception:
            return False
    
    def _generate_request_id(self, timestamp: float, service: str) -> str:
        """生成请求ID"""
        data = f"{timestamp}-{service}-{time.time()}"
        return hashlib.md5(data.encode()).hexdigest()[:16]
    
    def save_request_record(self, record: RequestRecord) -> bool:
        """
        保存请求记录
        
        Args:
            record: 请求记录对象
        
        Returns:
            bool: 保存是否成功
        """
        try:
            record_data = asdict(record)
            record_json = json.dumps(record_data, ensure_ascii=False)
            
            if self._is_redis_available():
                # 使用Redis存储
                key = f"request:{record.request_id}"
                
                # 设置记录，过期时间30天
                self.redis_client.setex(key, 30 * 24 * 3600, record_json)
                
                # 更新统计信息
                self._update_statistics(record)
                
                # 添加到时间索引
                self._add_to_time_index(record)
                
                self.logger.debug(f"请求记录已保存到Redis: {record.request_id}")
                
            else:
                # 使用内存存储
                with self._lock:
                    self._memory_storage[f"request:{record.request_id}"] = record_data
                
                self.logger.debug(f"请求记录已保存到内存: {record.request_id}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"保存请求记录失败: {e}")
            return False
    
    def get_request_record(self, request_id: str) -> Optional[RequestRecord]:
        """
        获取请求记录
        
        Args:
            request_id: 请求ID
        
        Returns:
            RequestRecord: 请求记录对象，不存在则返回None
        """
        try:
            if self._is_redis_available():
                key = f"request:{request_id}"
                record_json = self.redis_client.get(key)
                
                if record_json:
                    record_data = json.loads(record_json)
                    return RequestRecord(**record_data)
            else:
                with self._lock:
                    record_data = self._memory_storage.get(f"request:{request_id}")
                    if record_data:
                        return RequestRecord(**record_data)
            
            return None
            
        except Exception as e:
            self.logger.error(f"获取请求记录失败: {e}")
            return None
    
    def _update_statistics(self, record: RequestRecord):
        """更新统计信息"""
        try:
            date_key = datetime.fromtimestamp(record.timestamp).strftime('%Y-%m-%d')
            hour_key = datetime.fromtimestamp(record.timestamp).strftime('%Y-%m-%d:%H')
            
            # 每日统计
            daily_stats_key = f"stats:daily:{date_key}"
            self.redis_client.hincrby(daily_stats_key, 'total_requests', 1)
            self.redis_client.hincrby(daily_stats_key, 'total_request_tokens', record.request_tokens)
            self.redis_client.hincrby(daily_stats_key, 'total_response_tokens', record.response_tokens)
            self.redis_client.expire(daily_stats_key, 365 * 24 * 3600)  # 保留1年
            
            # 每小时统计
            hourly_stats_key = f"stats:hourly:{hour_key}"
            self.redis_client.hincrby(hourly_stats_key, 'total_requests', 1)
            self.redis_client.hincrby(hourly_stats_key, 'total_request_tokens', record.request_tokens)
            self.redis_client.hincrby(hourly_stats_key, 'total_response_tokens', record.response_tokens)
            self.redis_client.expire(hourly_stats_key, 30 * 24 * 3600)  # 保留30天
            
            # 服务统计
            service_stats_key = f"stats:service:{record.service_name}:{date_key}"
            self.redis_client.hincrby(service_stats_key, 'requests', 1)
            self.redis_client.hincrby(service_stats_key, 'request_tokens', record.request_tokens)
            self.redis_client.hincrby(service_stats_key, 'response_tokens', record.response_tokens)
            self.redis_client.expire(service_stats_key, 365 * 24 * 3600)
            
            # 状态统计
            status_key = f"stats:status:{record.status}:{date_key}"
            self.redis_client.incr(status_key)
            self.redis_client.expire(status_key, 365 * 24 * 3600)
            
        except Exception as e:
            self.logger.error(f"更新统计信息失败: {e}")
    
    def _add_to_time_index(self, record: RequestRecord):
        """添加到时间索引"""
        try:
            timestamp_key = f"timeline:{datetime.fromtimestamp(record.timestamp).strftime('%Y-%m-%d:%H')}"
            self.redis_client.zadd(timestamp_key, {record.request_id: record.timestamp})
            self.redis_client.expire(timestamp_key, 30 * 24 * 3600)  # 保留30天
        except Exception as e:
            self.logger.error(f"添加时间索引失败: {e}")
    
    def get_statistics(self, date: str = None, service: str = None) -> Dict[str, Any]:
        """
        获取统计信息
        
        Args:
            date: 日期 (YYYY-MM-DD)，默认为今天
            service: 服务名称，可选
        
        Returns:
            Dict: 统计信息
        """
        if not self._is_redis_available():
            return {"error": "Redis不可用，无法获取统计信息"}
        
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        try:
            stats = {}
            
            # 整体统计
            daily_stats_key = f"stats:daily:{date}"
            daily_stats = self.redis_client.hgetall(daily_stats_key)
            
            if daily_stats:
                stats['daily'] = {
                    'date': date,
                    'total_requests': int(daily_stats.get('total_requests', 0)),
                    'total_request_tokens': int(daily_stats.get('total_request_tokens', 0)),
                    'total_response_tokens': int(daily_stats.get('total_response_tokens', 0)),
                    'total_tokens': int(daily_stats.get('total_request_tokens', 0)) + 
                                  int(daily_stats.get('total_response_tokens', 0))
                }
            
            # 服务统计
            if service:
                service_stats_key = f"stats:service:{service}:{date}"
                service_stats = self.redis_client.hgetall(service_stats_key)
                
                if service_stats:
                    stats['service'] = {
                        'name': service,
                        'date': date,
                        'requests': int(service_stats.get('requests', 0)),
                        'request_tokens': int(service_stats.get('request_tokens', 0)),
                        'response_tokens': int(service_stats.get('response_tokens', 0))
                    }
            
            # 状态统计
            status_stats = {}
            for status in ['success', 'error', 'timeout']:
                status_key = f"stats:status:{status}:{date}"
                count = self.redis_client.get(status_key)
                if count:
                    status_stats[status] = int(count)
            
            if status_stats:
                stats['status'] = status_stats
            
            return stats
            
        except Exception as e:
            self.logger.error(f"获取统计信息失败: {e}")
            return {"error": str(e)}
    
    def get_recent_requests(self, limit: int = 50, service: str = None) -> List[RequestRecord]:
        """
        获取最近的请求记录
        
        Args:
            limit: 限制数量
            service: 服务名称过滤，可选
        
        Returns:
            List[RequestRecord]: 请求记录列表
        """
        if not self._is_redis_available():
            return []
        
        try:
            # 获取最近几个小时的时间索引
            now = datetime.now()
            hours_to_check = 24  # 检查最近24小时
            
            request_ids = []
            for i in range(hours_to_check):
                hour_time = now - timedelta(hours=i)
                timeline_key = f"timeline:{hour_time.strftime('%Y-%m-%d:%H')}"
                
                # 获取该小时的请求ID（按时间倒序）
                hour_ids = self.redis_client.zrevrange(timeline_key, 0, limit)
                request_ids.extend(hour_ids)
                
                if len(request_ids) >= limit:
                    break
            
            # 获取请求记录
            records = []
            for request_id in request_ids[:limit]:
                record = self.get_request_record(request_id)
                if record and (service is None or record.service_name == service):
                    records.append(record)
            
            # 按时间倒序排序
            records.sort(key=lambda x: x.timestamp, reverse=True)
            return records[:limit]
            
        except Exception as e:
            self.logger.error(f"获取最近请求记录失败: {e}")
            return []
    
    def clean_old_data(self, days: int = 30):
        """
        清理旧数据
        
        Args:
            days: 保留天数
        """
        if not self._is_redis_available():
            return
        
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            cutoff_timestamp = cutoff_date.timestamp()
            
            # 清理时间索引中的旧数据
            for i in range(days, days + 7):  # 清理超出保留期的数据
                old_date = datetime.now() - timedelta(days=i)
                timeline_key = f"timeline:{old_date.strftime('%Y-%m-%d:%H')}"
                
                # 获取该时间段的旧请求ID
                old_request_ids = self.redis_client.zrangebyscore(
                    timeline_key, 0, cutoff_timestamp
                )
                
                # 删除旧的请求记录
                for request_id in old_request_ids:
                    self.redis_client.delete(f"request:{request_id}")
                
                # 从时间索引中移除
                if old_request_ids:
                    self.redis_client.zremrangebyscore(
                        timeline_key, 0, cutoff_timestamp
                    )
            
            self.logger.info(f"已清理 {days} 天前的旧数据")
            
        except Exception as e:
            self.logger.error(f"清理旧数据失败: {e}")
    
    def create_request_record(self, service_name: str, model: str, endpoint: str,
                            request_tokens: int, response_tokens: int, 
                            duration_ms: float, status: str = 'success',
                            error_message: str = None, user_ip: str = None,
                            user_agent: str = None) -> RequestRecord:
        """
        创建请求记录
        
        Args:
            service_name: 服务名称
            model: 模型名称
            endpoint: 端点名称
            request_tokens: 请求token数
            response_tokens: 响应token数
            duration_ms: 请求耗时（毫秒）
            status: 状态
            error_message: 错误信息
            user_ip: 用户IP
            user_agent: 用户代理
        
        Returns:
            RequestRecord: 创建的请求记录
        """
        timestamp = time.time()
        request_id = self._generate_request_id(timestamp, service_name)
        
        record = RequestRecord(
            request_id=request_id,
            service_name=service_name,
            model=model,
            endpoint=endpoint,
            request_tokens=request_tokens,
            response_tokens=response_tokens,
            total_tokens=request_tokens + response_tokens,
            timestamp=timestamp,
            duration_ms=duration_ms,
            status=status,
            error_message=error_message,
            user_ip=user_ip,
            user_agent=user_agent
        )
        
        return record


# 全局Redis存储实例
def create_redis_storage() -> RedisStorage:
    """创建Redis存储实例"""
    host = os.getenv('REDIS_HOST', 'localhost')
    port = int(os.getenv('REDIS_PORT', 6379))
    db = int(os.getenv('REDIS_DB', 0))
    password = os.getenv('REDIS_PASSWORD') or None
    
    return RedisStorage(host=host, port=port, db=db, password=password)


# 全局存储实例
redis_storage = None


def get_redis_storage() -> RedisStorage:
    """获取Redis存储单例"""
    global redis_storage
    if redis_storage is None:
        redis_storage = create_redis_storage()
    return redis_storage