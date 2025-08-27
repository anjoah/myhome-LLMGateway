#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理器测试
"""

import pytest
import tempfile
import yaml
from pathlib import Path
from modules.config_manager import ConfigManager


@pytest.fixture
def temp_config_file():
    """创建临时配置文件"""
    config_data = {
        'services': {
            'test_service': {
                'name': 'Test Service',
                'base_url': 'https://api.test.com',
                'api_key': 'test-key-123',
                'model': 'test-model',
                'enabled': True,
                'headers': {
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer {api_key}'
                },
                'endpoints': {
                    'chat': '/v1/chat/completions'
                }
            }
        },
        'routing': {
            'default_service': 'test_service'
        }
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config_data, f)
        temp_file = f.name
    
    yield temp_file
    
    # 清理
    Path(temp_file).unlink()


def test_config_manager_init(temp_config_file):
    """测试配置管理器初始化"""
    manager = ConfigManager(temp_config_file)
    assert manager.config_file == Path(temp_config_file)
    assert manager.config is not None


def test_get_service_config(temp_config_file):
    """测试获取服务配置"""
    manager = ConfigManager(temp_config_file)
    
    # 获取存在的服务
    config = manager.get_service_config('test_service')
    assert config is not None
    assert config['name'] == 'Test Service'
    assert config['enabled'] is True
    
    # 获取不存在的服务
    config = manager.get_service_config('non_existent')
    assert config is None


def test_get_enabled_services(temp_config_file):
    """测试获取已启用服务"""
    manager = ConfigManager(temp_config_file)
    enabled_services = manager.get_enabled_services()
    assert 'test_service' in enabled_services


def test_validate_service_config(temp_config_file):
    """测试验证服务配置"""
    manager = ConfigManager(temp_config_file)
    
    # 有效配置
    is_valid = manager.validate_service_config('test_service')
    assert is_valid is True
    
    # 无效服务
    is_valid = manager.validate_service_config('non_existent')
    assert is_valid is False


def test_get_service_url(temp_config_file):
    """测试获取服务URL"""
    manager = ConfigManager(temp_config_file)
    
    url = manager.get_service_url('test_service', 'chat')
    assert url == 'https://api.test.com/v1/chat/completions'
    
    # 不存在的端点
    url = manager.get_service_url('test_service', 'non_existent')
    assert url is None


def test_get_service_headers(temp_config_file):
    """测试获取服务请求头"""
    manager = ConfigManager(temp_config_file)
    
    headers = manager.get_service_headers('test_service')
    assert headers['Content-Type'] == 'application/json'
    assert headers['Authorization'] == 'Bearer test-key-123'