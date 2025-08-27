#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块 - LLM Gateway
负责管理各个LLM服务提供商的配置信息，包括API密钥、端点等
"""

import os
import yaml
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path
import threading
import time


class ConfigManager:
    """配置管理器类，负责加载和管理LLM服务配置"""
    
    def __init__(self, config_file: str = None):
        """
        初始化配置管理器
        
        Args:
            config_file: 配置文件路径，默认为 config/llm_services.yaml
        """
        self.logger = logging.getLogger(__name__)
        
        # 设置默认配置文件路径
        if config_file is None:
            base_dir = Path(__file__).parent.parent
            config_file = base_dir / "config" / "llm_services.yaml"
        
        self.config_file = Path(config_file)
        self.config = {}
        self.last_modified = 0
        self._lock = threading.Lock()
        
        # 加载配置
        self.reload_config()
        
    def reload_config(self) -> bool:
        """
        重新加载配置文件
        
        Returns:
            bool: 加载是否成功
        """
        try:
            if not self.config_file.exists():
                self.logger.error(f"配置文件不存在: {self.config_file}")
                return False
                
            # 检查文件修改时间
            current_modified = self.config_file.stat().st_mtime
            
            with self._lock:
                if current_modified <= self.last_modified and self.config:
                    return True  # 配置未更改
                
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.config = yaml.safe_load(f) or {}
                
                self.last_modified = current_modified
                self.logger.info(f"配置文件已重新加载: {self.config_file}")
                
            return True
            
        except Exception as e:
            self.logger.error(f"加载配置文件失败: {e}")
            return False
    
    def get_service_config(self, service_name: str) -> Optional[Dict[str, Any]]:
        """
        获取指定服务的配置信息
        
        Args:
            service_name: 服务名称 (如 'deepseek', 'kimi', 'openai')
        
        Returns:
            Dict: 服务配置字典，如果服务不存在或未启用则返回 None
        """
        self.reload_config()  # 检查配置是否需要重新加载
        
        services = self.config.get('services', {})
        service_config = services.get(service_name)
        
        if not service_config:
            self.logger.warning(f"服务 '{service_name}' 配置不存在")
            return None
            
        if not service_config.get('enabled', False):
            self.logger.warning(f"服务 '{service_name}' 未启用")
            return None
            
        return service_config.copy()
    
    def get_enabled_services(self) -> List[str]:
        """
        获取所有已启用的服务列表
        
        Returns:
            List[str]: 已启用的服务名称列表
        """
        self.reload_config()
        
        services = self.config.get('services', {})
        enabled_services = []
        
        for service_name, config in services.items():
            if config.get('enabled', False):
                enabled_services.append(service_name)
        
        return enabled_services
    
    def get_default_service(self) -> str:
        """
        获取默认服务名称
        
        Returns:
            str: 默认服务名称
        """
        self.reload_config()
        
        routing_config = self.config.get('routing', {})
        default_service = routing_config.get('default_service', 'deepseek')
        
        # 确保默认服务是启用的
        if default_service not in self.get_enabled_services():
            enabled_services = self.get_enabled_services()
            if enabled_services:
                default_service = enabled_services[0]
                self.logger.warning(f"默认服务未启用，使用第一个可用服务: {default_service}")
            else:
                self.logger.error("没有启用的服务")
                return None
        
        return default_service
    
    def get_routing_config(self) -> Dict[str, Any]:
        """
        获取路由配置
        
        Returns:
            Dict: 路由配置字典
        """
        self.reload_config()
        return self.config.get('routing', {})
    
    def get_limits_config(self) -> Dict[str, Any]:
        """
        获取限制配置
        
        Returns:
            Dict: 限制配置字典
        """
        self.reload_config()
        return self.config.get('limits', {})
    
    def update_service_api_key(self, service_name: str, api_key: str) -> bool:
        """
        更新指定服务的API密钥
        
        Args:
            service_name: 服务名称
            api_key: 新的API密钥
        
        Returns:
            bool: 更新是否成功
        """
        try:
            with self._lock:
                if 'services' not in self.config:
                    self.config['services'] = {}
                
                if service_name not in self.config['services']:
                    self.logger.error(f"服务 '{service_name}' 不存在")
                    return False
                
                self.config['services'][service_name]['api_key'] = api_key
                
                # 保存到文件
                with open(self.config_file, 'w', encoding='utf-8') as f:
                    yaml.dump(self.config, f, default_flow_style=False, 
                             ensure_ascii=False, indent=2)
                
                self.logger.info(f"已更新服务 '{service_name}' 的API密钥")
                return True
                
        except Exception as e:
            self.logger.error(f"更新API密钥失败: {e}")
            return False
    
    def validate_service_config(self, service_name: str) -> bool:
        """
        验证服务配置的完整性
        
        Args:
            service_name: 服务名称
        
        Returns:
            bool: 配置是否有效
        """
        config = self.get_service_config(service_name)
        if not config:
            return False
        
        required_fields = ['name', 'base_url', 'api_key', 'endpoints']
        
        for field in required_fields:
            if not config.get(field):
                self.logger.error(f"服务 '{service_name}' 缺少必需字段: {field}")
                return False
        
        # 检查API密钥是否为默认值
        api_key = config.get('api_key', '')
        if api_key.startswith('your_') or api_key == '':
            self.logger.warning(f"服务 '{service_name}' 的API密钥可能未正确配置")
            return False
        
        return True
    
    def get_service_url(self, service_name: str, endpoint: str) -> Optional[str]:
        """
        构建服务的完整URL
        
        Args:
            service_name: 服务名称
            endpoint: 端点名称 (如 'chat', 'models')
        
        Returns:
            str: 完整的URL，如果构建失败则返回 None
        """
        config = self.get_service_config(service_name)
        if not config:
            return None
        
        base_url = config.get('base_url', '').rstrip('/')
        endpoints = config.get('endpoints', {})
        endpoint_path = endpoints.get(endpoint)
        
        if not endpoint_path:
            self.logger.error(f"服务 '{service_name}' 不支持端点 '{endpoint}'")
            return None
        
        return f"{base_url}{endpoint_path}"
    
    def get_service_headers(self, service_name: str) -> Dict[str, str]:
        """
        获取服务的请求头
        
        Args:
            service_name: 服务名称
        
        Returns:
            Dict: 处理后的请求头字典
        """
        config = self.get_service_config(service_name)
        if not config:
            return {}
        
        headers = config.get('headers', {}).copy()
        api_key = config.get('api_key', '')
        
        # 替换请求头中的API密钥占位符
        for key, value in headers.items():
            if isinstance(value, str) and '{api_key}' in value:
                headers[key] = value.format(api_key=api_key)
        
        return headers


# 全局配置管理器实例
config_manager = ConfigManager()


def get_config_manager() -> ConfigManager:
    """获取配置管理器单例"""
    return config_manager