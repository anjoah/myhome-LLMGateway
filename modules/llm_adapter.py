#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM服务适配器模块 - LLM Gateway
负责适配不同的LLM服务提供商API，统一请求和响应格式
"""

import json
import time
import asyncio
import logging
import requests
from typing import Dict, Any, Optional, List, Union, Tuple
from dataclasses import dataclass
import re
from abc import ABC, abstractmethod

from .config_manager import get_config_manager
from .redis_storage import get_redis_storage, RequestRecord


@dataclass
class LLMRequest:
    """LLM请求数据类"""
    messages: List[Dict[str, str]]
    model: Optional[str] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None
    stream: bool = False
    top_p: Optional[float] = None
    frequency_penalty: Optional[float] = None
    presence_penalty: Optional[float] = None
    stop: Optional[Union[str, List[str]]] = None


@dataclass
class LLMResponse:
    """LLM响应数据类"""
    id: str
    object: str
    created: int
    model: str
    choices: List[Dict[str, Any]]
    usage: Dict[str, int]
    service_name: str
    request_id: Optional[str] = None


class BaseLLMAdapter(ABC):
    """LLM适配器基类"""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.config_manager = get_config_manager()
        self.redis_storage = get_redis_storage()
        self.logger = logging.getLogger(f"{__name__}.{service_name}")
        
    @abstractmethod
    def prepare_request(self, llm_request: LLMRequest) -> Tuple[str, Dict[str, str], Dict[str, Any]]:
        """
        准备API请求
        
        Args:
            llm_request: 标准化的LLM请求
        
        Returns:
            Tuple[url, headers, payload]: 请求URL、请求头、请求体
        """
        pass
    
    @abstractmethod
    def parse_response(self, response: requests.Response, request_start_time: float) -> LLMResponse:
        """
        解析API响应
        
        Args:
            response: HTTP响应对象
            request_start_time: 请求开始时间
        
        Returns:
            LLMResponse: 标准化的LLM响应
        """
        pass
    
    def estimate_tokens(self, text: str) -> int:
        """
        估算文本的token数量（粗略估算）
        
        Args:
            text: 输入文本
        
        Returns:
            int: 估算的token数量
        """
        # 粗略估算：中文字符按1.5个token计算，英文单词按1个token计算
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        english_words = len(re.findall(r'\b[a-zA-Z]+\b', text))
        other_chars = len(text) - chinese_chars - sum(len(word) for word in re.findall(r'\b[a-zA-Z]+\b', text))
        
        return int(chinese_chars * 1.5 + english_words + other_chars * 0.5)
    
    def calculate_request_tokens(self, llm_request: LLMRequest) -> int:
        """计算请求的token数量"""
        total_tokens = 0
        
        for message in llm_request.messages:
            content = message.get('content', '')
            role = message.get('role', '')
            total_tokens += self.estimate_tokens(content + role)
        
        # 添加一些系统开销
        total_tokens += 10
        
        return total_tokens
    
    async def send_request_async(self, llm_request: LLMRequest, 
                               user_ip: str = None, user_agent: str = None) -> LLMResponse:
        """
        异步发送请求（未来扩展用）
        
        Args:
            llm_request: LLM请求
            user_ip: 用户IP
            user_agent: 用户代理
        
        Returns:
            LLMResponse: LLM响应
        """
        # 目前使用同步实现，未来可以改为真正的异步
        return self.send_request(llm_request, user_ip, user_agent)
    
    def send_request(self, llm_request: LLMRequest, 
                    user_ip: str = None, user_agent: str = None) -> LLMResponse:
        """
        发送请求到LLM服务
        
        Args:
            llm_request: LLM请求
            user_ip: 用户IP
            user_agent: 用户代理
        
        Returns:
            LLMResponse: LLM响应
        """
        request_start_time = time.time()
        request_tokens = self.calculate_request_tokens(llm_request)
        
        try:
            # 准备请求
            url, headers, payload = self.prepare_request(llm_request)
            
            # 获取配置
            config = self.config_manager.get_service_config(self.service_name)
            if not config:
                raise ValueError(f"服务 {self.service_name} 配置不可用")
            
            timeout = self.config_manager.get_limits_config().get('request_timeout', 30)
            
            # 发送HTTP请求
            response = requests.post(
                url=url,
                headers=headers,
                json=payload,
                timeout=timeout
            )
            
            # 检查响应状态
            if response.status_code != 200:
                error_msg = f"HTTP {response.status_code}: {response.text}"
                self.logger.error(f"请求失败: {error_msg}")
                
                # 记录失败的请求
                record = self.redis_storage.create_request_record(
                    service_name=self.service_name,
                    model=llm_request.model or config.get('model', 'unknown'),
                    endpoint='chat',
                    request_tokens=request_tokens,
                    response_tokens=0,
                    duration_ms=(time.time() - request_start_time) * 1000,
                    status='error',
                    error_message=error_msg,
                    user_ip=user_ip,
                    user_agent=user_agent
                )
                
                self.redis_storage.save_request_record(record)
                
                raise Exception(error_msg)
            
            # 解析响应
            llm_response = self.parse_response(response, request_start_time)
            
            # 记录成功的请求
            response_tokens = llm_response.usage.get('completion_tokens', 0)
            record = self.redis_storage.create_request_record(
                service_name=self.service_name,
                model=llm_response.model,
                endpoint='chat',
                request_tokens=request_tokens,
                response_tokens=response_tokens,
                duration_ms=(time.time() - request_start_time) * 1000,
                status='success',
                user_ip=user_ip,
                user_agent=user_agent
            )
            
            self.redis_storage.save_request_record(record)
            llm_response.request_id = record.request_id
            
            return llm_response
            
        except requests.exceptions.Timeout:
            error_msg = "请求超时"
            self.logger.error(error_msg)
            
            # 记录超时的请求
            record = self.redis_storage.create_request_record(
                service_name=self.service_name,
                model=llm_request.model or config.get('model', 'unknown'),
                endpoint='chat',
                request_tokens=request_tokens,
                response_tokens=0,
                duration_ms=(time.time() - request_start_time) * 1000,
                status='timeout',
                error_message=error_msg,
                user_ip=user_ip,
                user_agent=user_agent
            )
            
            self.redis_storage.save_request_record(record)
            raise Exception(error_msg)
            
        except Exception as e:
            error_msg = str(e)
            self.logger.error(f"发送请求失败: {error_msg}")
            
            # 记录失败的请求
            record = self.redis_storage.create_request_record(
                service_name=self.service_name,
                model=llm_request.model or config.get('model', 'unknown'),
                endpoint='chat',
                request_tokens=request_tokens,
                response_tokens=0,
                duration_ms=(time.time() - request_start_time) * 1000,
                status='error',
                error_message=error_msg,
                user_ip=user_ip,
                user_agent=user_agent
            )
            
            self.redis_storage.save_request_record(record)
            raise


class DeepSeekAdapter(BaseLLMAdapter):
    """DeepSeek API适配器"""
    
    def __init__(self):
        super().__init__('deepseek')
    
    def prepare_request(self, llm_request: LLMRequest) -> Tuple[str, Dict[str, str], Dict[str, Any]]:
        """准备DeepSeek API请求"""
        config = self.config_manager.get_service_config(self.service_name)
        
        url = self.config_manager.get_service_url(self.service_name, 'chat')
        headers = self.config_manager.get_service_headers(self.service_name)
        
        payload = {
            "model": llm_request.model or config.get('model'),
            "messages": llm_request.messages,
            "stream": llm_request.stream
        }
        
        # 添加可选参数
        if llm_request.max_tokens:
            payload["max_tokens"] = llm_request.max_tokens
        if llm_request.temperature is not None:
            payload["temperature"] = llm_request.temperature
        if llm_request.top_p is not None:
            payload["top_p"] = llm_request.top_p
        if llm_request.frequency_penalty is not None:
            payload["frequency_penalty"] = llm_request.frequency_penalty
        if llm_request.presence_penalty is not None:
            payload["presence_penalty"] = llm_request.presence_penalty
        if llm_request.stop is not None:
            payload["stop"] = llm_request.stop
        
        return url, headers, payload
    
    def parse_response(self, response: requests.Response, request_start_time: float) -> LLMResponse:
        """解析DeepSeek API响应"""
        response_data = response.json()
        
        return LLMResponse(
            id=response_data.get('id', ''),
            object=response_data.get('object', 'chat.completion'),
            created=response_data.get('created', int(time.time())),
            model=response_data.get('model', ''),
            choices=response_data.get('choices', []),
            usage=response_data.get('usage', {}),
            service_name=self.service_name
        )


class KimiAdapter(BaseLLMAdapter):
    """Kimi (月之暗面) API适配器"""
    
    def __init__(self):
        super().__init__('kimi')
    
    def prepare_request(self, llm_request: LLMRequest) -> Tuple[str, Dict[str, str], Dict[str, Any]]:
        """准备Kimi API请求"""
        config = self.config_manager.get_service_config(self.service_name)
        
        url = self.config_manager.get_service_url(self.service_name, 'chat')
        headers = self.config_manager.get_service_headers(self.service_name)
        
        payload = {
            "model": llm_request.model or config.get('model'),
            "messages": llm_request.messages,
            "stream": llm_request.stream
        }
        
        # 添加可选参数
        if llm_request.max_tokens:
            payload["max_tokens"] = llm_request.max_tokens
        if llm_request.temperature is not None:
            payload["temperature"] = llm_request.temperature
        if llm_request.top_p is not None:
            payload["top_p"] = llm_request.top_p
        if llm_request.stop is not None:
            payload["stop"] = llm_request.stop
        
        return url, headers, payload
    
    def parse_response(self, response: requests.Response, request_start_time: float) -> LLMResponse:
        """解析Kimi API响应"""
        response_data = response.json()
        
        return LLMResponse(
            id=response_data.get('id', ''),
            object=response_data.get('object', 'chat.completion'),
            created=response_data.get('created', int(time.time())),
            model=response_data.get('model', ''),
            choices=response_data.get('choices', []),
            usage=response_data.get('usage', {}),
            service_name=self.service_name
        )


class OpenAIAdapter(BaseLLMAdapter):
    """OpenAI API适配器"""
    
    def __init__(self):
        super().__init__('openai')
    
    def prepare_request(self, llm_request: LLMRequest) -> Tuple[str, Dict[str, str], Dict[str, Any]]:
        """准备OpenAI API请求"""
        config = self.config_manager.get_service_config(self.service_name)
        
        url = self.config_manager.get_service_url(self.service_name, 'chat')
        headers = self.config_manager.get_service_headers(self.service_name)
        
        payload = {
            "model": llm_request.model or config.get('model'),
            "messages": llm_request.messages,
            "stream": llm_request.stream
        }
        
        # 添加可选参数
        if llm_request.max_tokens:
            payload["max_tokens"] = llm_request.max_tokens
        if llm_request.temperature is not None:
            payload["temperature"] = llm_request.temperature
        if llm_request.top_p is not None:
            payload["top_p"] = llm_request.top_p
        if llm_request.frequency_penalty is not None:
            payload["frequency_penalty"] = llm_request.frequency_penalty
        if llm_request.presence_penalty is not None:
            payload["presence_penalty"] = llm_request.presence_penalty
        if llm_request.stop is not None:
            payload["stop"] = llm_request.stop
        
        return url, headers, payload
    
    def parse_response(self, response: requests.Response, request_start_time: float) -> LLMResponse:
        """解析OpenAI API响应"""
        response_data = response.json()
        
        return LLMResponse(
            id=response_data.get('id', ''),
            object=response_data.get('object', 'chat.completion'),
            created=response_data.get('created', int(time.time())),
            model=response_data.get('model', ''),
            choices=response_data.get('choices', []),
            usage=response_data.get('usage', {}),
            service_name=self.service_name
        )


class QwenAdapter(BaseLLMAdapter):
    """通义千问 API适配器"""
    
    def __init__(self):
        super().__init__('qwen')
    
    def prepare_request(self, llm_request: LLMRequest) -> Tuple[str, Dict[str, str], Dict[str, Any]]:
        """准备通义千问 API请求"""
        config = self.config_manager.get_service_config(self.service_name)
        
        url = self.config_manager.get_service_url(self.service_name, 'chat')
        headers = self.config_manager.get_service_headers(self.service_name)
        
        payload = {
            "model": llm_request.model or config.get('model'),
            "messages": llm_request.messages,
            "stream": llm_request.stream
        }
        
        # 添加可选参数
        if llm_request.max_tokens:
            payload["max_tokens"] = llm_request.max_tokens
        if llm_request.temperature is not None:
            payload["temperature"] = llm_request.temperature
        if llm_request.top_p is not None:
            payload["top_p"] = llm_request.top_p
        if llm_request.stop is not None:
            payload["stop"] = llm_request.stop
        
        return url, headers, payload
    
    def parse_response(self, response: requests.Response, request_start_time: float) -> LLMResponse:
        """解析通义千问 API响应"""
        response_data = response.json()
        
        return LLMResponse(
            id=response_data.get('id', ''),
            object=response_data.get('object', 'chat.completion'),
            created=response_data.get('created', int(time.time())),
            model=response_data.get('model', ''),
            choices=response_data.get('choices', []),
            usage=response_data.get('usage', {}),
            service_name=self.service_name
        )


class ZhipuAdapter(BaseLLMAdapter):
    """智谱AI API适配器"""
    
    def __init__(self):
        super().__init__('zhipu')
    
    def prepare_request(self, llm_request: LLMRequest) -> Tuple[str, Dict[str, str], Dict[str, Any]]:
        """准备智谱AI API请求"""
        config = self.config_manager.get_service_config(self.service_name)
        
        url = self.config_manager.get_service_url(self.service_name, 'chat')
        headers = self.config_manager.get_service_headers(self.service_name)
        
        payload = {
            "model": llm_request.model or config.get('model'),
            "messages": llm_request.messages,
            "stream": llm_request.stream
        }
        
        # 添加可选参数
        if llm_request.max_tokens:
            payload["max_tokens"] = llm_request.max_tokens
        if llm_request.temperature is not None:
            payload["temperature"] = llm_request.temperature
        if llm_request.top_p is not None:
            payload["top_p"] = llm_request.top_p
        if llm_request.stop is not None:
            payload["stop"] = llm_request.stop
        
        return url, headers, payload
    
    def parse_response(self, response: requests.Response, request_start_time: float) -> LLMResponse:
        """解析智谱AI API响应"""
        response_data = response.json()
        
        return LLMResponse(
            id=response_data.get('id', ''),
            object=response_data.get('object', 'chat.completion'),
            created=response_data.get('created', int(time.time())),
            model=response_data.get('model', ''),
            choices=response_data.get('choices', []),
            usage=response_data.get('usage', {}),
            service_name=self.service_name
        )


class LLMAdapterManager:
    """LLM适配器管理器"""
    
    def __init__(self):
        self.adapters = {
            'deepseek': DeepSeekAdapter(),
            'kimi': KimiAdapter(),
            'openai': OpenAIAdapter(),
            'qwen': QwenAdapter(),
            'zhipu': ZhipuAdapter()
        }
        self.config_manager = get_config_manager()
        self.logger = logging.getLogger(__name__)
    
    def get_adapter(self, service_name: str) -> Optional[BaseLLMAdapter]:
        """
        获取服务适配器
        
        Args:
            service_name: 服务名称
        
        Returns:
            BaseLLMAdapter: 适配器实例，不存在则返回None
        """
        adapter = self.adapters.get(service_name)
        if not adapter:
            self.logger.error(f"不支持的服务: {service_name}")
            return None
        
        # 验证服务配置
        if not self.config_manager.validate_service_config(service_name):
            self.logger.error(f"服务 {service_name} 配置无效")
            return None
        
        return adapter
    
    def get_available_services(self) -> List[str]:
        """获取可用的服务列表"""
        available_services = []
        
        for service_name in self.adapters.keys():
            if (service_name in self.config_manager.get_enabled_services() and
                self.config_manager.validate_service_config(service_name)):
                available_services.append(service_name)
        
        return available_services
    
    def send_request(self, service_name: str, llm_request: LLMRequest,
                    user_ip: str = None, user_agent: str = None) -> LLMResponse:
        """
        通过指定服务发送请求
        
        Args:
            service_name: 服务名称
            llm_request: LLM请求
            user_ip: 用户IP
            user_agent: 用户代理
        
        Returns:
            LLMResponse: LLM响应
        """
        adapter = self.get_adapter(service_name)
        if not adapter:
            raise ValueError(f"服务 {service_name} 不可用")
        
        return adapter.send_request(llm_request, user_ip, user_agent)
    
    def get_default_service(self) -> str:
        """获取默认服务"""
        return self.config_manager.get_default_service()


# 全局适配器管理器实例
llm_adapter_manager = LLMAdapterManager()


def get_llm_adapter_manager() -> LLMAdapterManager:
    """获取LLM适配器管理器单例"""
    return llm_adapter_manager