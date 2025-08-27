#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日志记录模块 - LLM Gateway
统一管理应用程序的日志记录功能
"""

import os
import logging
import logging.handlers
from pathlib import Path
from datetime import datetime
import colorlog
import sys
from typing import Optional, Dict, Any


class GatewayLogger:
    """网关日志管理器"""
    
    def __init__(self, log_level: str = 'INFO', log_file: str = None, 
                 max_bytes: int = 10 * 1024 * 1024, backup_count: int = 5):
        """
        初始化日志管理器
        
        Args:
            log_level: 日志级别
            log_file: 日志文件路径
            max_bytes: 单个日志文件最大大小（字节）
            backup_count: 日志文件备份数量
        """
        self.log_level = getattr(logging, log_level.upper(), logging.INFO)
        self.log_file = log_file
        self.max_bytes = max_bytes
        self.backup_count = backup_count
        
        self._setup_logging()
    
    def _setup_logging(self):
        """设置日志配置"""
        # 创建根日志器
        self.logger = logging.getLogger()
        self.logger.setLevel(self.log_level)
        
        # 清除现有处理器
        for handler in self.logger.handlers[:]:
            self.logger.removeHandler(handler)
        
        # 设置日志格式
        log_format = (
            '%(asctime)s | %(levelname)-8s | %(name)-20s | '
            '%(funcName)-15s | %(lineno)-4d | %(message)s'
        )
        
        # 控制台彩色日志处理器
        console_handler = colorlog.StreamHandler(sys.stdout)
        console_handler.setLevel(self.log_level)
        
        color_formatter = colorlog.ColoredFormatter(
            '%(log_color)s%(asctime)s | %(levelname)-8s%(reset)s | '
            '%(cyan)s%(name)-20s%(reset)s | '
            '%(blue)s%(funcName)-15s%(reset)s | '
            '%(yellow)s%(lineno)-4d%(reset)s | '
            '%(log_color)s%(message)s%(reset)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            log_colors={
                'DEBUG': 'white',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'red,bg_white',
            }
        )
        
        console_handler.setFormatter(color_formatter)
        self.logger.addHandler(console_handler)
        
        # 文件日志处理器
        if self.log_file:
            # 确保日志目录存在
            log_path = Path(self.log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.handlers.RotatingFileHandler(
                self.log_file,
                maxBytes=self.max_bytes,
                backupCount=self.backup_count,
                encoding='utf-8'
            )
            file_handler.setLevel(self.log_level)
            
            file_formatter = logging.Formatter(log_format, datefmt='%Y-%m-%d %H:%M:%S')
            file_handler.setFormatter(file_formatter)
            self.logger.addHandler(file_handler)
    
    def get_logger(self, name: str = None) -> logging.Logger:
        """
        获取日志器
        
        Args:
            name: 日志器名称
        
        Returns:
            logging.Logger: 日志器实例
        """
        if name:
            return logging.getLogger(name)
        return self.logger


class RequestLogger:
    """请求日志记录器"""
    
    def __init__(self):
        self.logger = logging.getLogger('request')
    
    def log_request(self, method: str, path: str, user_ip: str = None, 
                   user_agent: str = None, request_id: str = None):
        """记录请求信息"""
        extra_info = []
        if user_ip:
            extra_info.append(f"IP: {user_ip}")
        if user_agent:
            extra_info.append(f"UA: {user_agent[:50]}...")
        if request_id:
            extra_info.append(f"ID: {request_id}")
        
        extra = " | ".join(extra_info) if extra_info else ""
        message = f"{method} {path}"
        if extra:
            message += f" | {extra}"
        
        self.logger.info(message)
    
    def log_response(self, status_code: int, duration_ms: float, 
                    request_id: str = None, service: str = None):
        """记录响应信息"""
        extra_info = []
        if request_id:
            extra_info.append(f"ID: {request_id}")
        if service:
            extra_info.append(f"Service: {service}")
        
        extra = " | ".join(extra_info) if extra_info else ""
        message = f"Status: {status_code} | Duration: {duration_ms:.2f}ms"
        if extra:
            message += f" | {extra}"
        
        if status_code >= 400:
            self.logger.error(message)
        elif status_code >= 300:
            self.logger.warning(message)
        else:
            self.logger.info(message)
    
    def log_error(self, error: Exception, request_id: str = None, 
                 service: str = None, context: Dict[str, Any] = None):
        """记录错误信息"""
        extra_info = []
        if request_id:
            extra_info.append(f"ID: {request_id}")
        if service:
            extra_info.append(f"Service: {service}")
        if context:
            for key, value in context.items():
                extra_info.append(f"{key}: {value}")
        
        extra = " | ".join(extra_info) if extra_info else ""
        message = f"Error: {str(error)}"
        if extra:
            message += f" | {extra}"
        
        self.logger.error(message, exc_info=True)


class PerformanceLogger:
    """性能日志记录器"""
    
    def __init__(self):
        self.logger = logging.getLogger('performance')
    
    def log_slow_request(self, duration_ms: float, threshold_ms: float = 5000,
                        service: str = None, endpoint: str = None, 
                        request_id: str = None):
        """记录慢请求"""
        if duration_ms > threshold_ms:
            extra_info = []
            if request_id:
                extra_info.append(f"ID: {request_id}")
            if service:
                extra_info.append(f"Service: {service}")
            if endpoint:
                extra_info.append(f"Endpoint: {endpoint}")
            
            extra = " | ".join(extra_info) if extra_info else ""
            message = f"Slow Request: {duration_ms:.2f}ms (threshold: {threshold_ms}ms)"
            if extra:
                message += f" | {extra}"
            
            self.logger.warning(message)
    
    def log_token_usage(self, service: str, model: str, request_tokens: int, 
                       response_tokens: int, request_id: str = None):
        """记录token使用情况"""
        total_tokens = request_tokens + response_tokens
        
        extra_info = []
        if request_id:
            extra_info.append(f"ID: {request_id}")
        
        extra = " | ".join(extra_info) if extra_info else ""
        message = (f"Token Usage - Service: {service} | Model: {model} | "
                  f"Request: {request_tokens} | Response: {response_tokens} | "
                  f"Total: {total_tokens}")
        if extra:
            message += f" | {extra}"
        
        self.logger.info(message)


# 全局日志器实例
_gateway_logger: Optional[GatewayLogger] = None
_request_logger: Optional[RequestLogger] = None
_performance_logger: Optional[PerformanceLogger] = None


def setup_logging(log_level: str = None, log_file: str = None) -> GatewayLogger:
    """
    设置全局日志配置
    
    Args:
        log_level: 日志级别
        log_file: 日志文件路径
    
    Returns:
        GatewayLogger: 日志管理器实例
    """
    global _gateway_logger
    
    # 从环境变量获取默认值
    if log_level is None:
        log_level = os.getenv('LOG_LEVEL', 'INFO')
    
    if log_file is None:
        log_file = os.getenv('LOG_FILE', 'logs/gateway.log')
    
    _gateway_logger = GatewayLogger(log_level=log_level, log_file=log_file)
    return _gateway_logger


def get_logger(name: str = None) -> logging.Logger:
    """获取日志器"""
    if _gateway_logger is None:
        setup_logging()
    return _gateway_logger.get_logger(name)


def get_request_logger() -> RequestLogger:
    """获取请求日志记录器"""
    global _request_logger
    if _request_logger is None:
        _request_logger = RequestLogger()
    return _request_logger


def get_performance_logger() -> PerformanceLogger:
    """获取性能日志记录器"""
    global _performance_logger
    if _performance_logger is None:
        _performance_logger = PerformanceLogger()
    return _performance_logger