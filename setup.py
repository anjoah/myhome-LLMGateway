#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM Gateway 设置脚本
用于初始化配置和检查系统环境
"""

import os
import sys
import yaml
import json
import shutil
from pathlib import Path
import subprocess
import argparse


def check_python_version():
    """检查 Python 版本"""
    if sys.version_info < (3, 8):
        print("❌ 错误: 需要 Python 3.8 或更高版本")
        print(f"   当前版本: {sys.version}")
        sys.exit(1)
    else:
        print(f"✅ Python 版本: {sys.version}")


def check_system_resources():
    """检查系统资源"""
    try:
        import psutil
        
        # 检查内存
        memory = psutil.virtual_memory()
        memory_gb = memory.total / (1024**3)
        
        print(f"💾 系统内存: {memory_gb:.1f}GB")
        
        if memory_gb < 0.5:
            print("⚠️  警告: 内存少于512MB，可能影响性能")
        
        # 检查CPU
        cpu_count = psutil.cpu_count()
        print(f"🔧 CPU核心数: {cpu_count}")
        
        # 检查磁盘空间
        disk = psutil.disk_usage('/')
        disk_free_gb = disk.free / (1024**3)
        
        print(f"💽 可用磁盘空间: {disk_free_gb:.1f}GB")
        
        if disk_free_gb < 1:
            print("⚠️  警告: 可用磁盘空间少于1GB")
            
    except ImportError:
        print("⚠️  无法检查系统资源 (psutil 未安装)")


def install_dependencies():
    """安装 Python 依赖"""
    print("\n📦 安装 Python 依赖...")
    
    try:
        subprocess.run([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ], check=True)
        print("✅ 依赖安装完成")
    except subprocess.CalledProcessError as e:
        print(f"❌ 依赖安装失败: {e}")
        sys.exit(1)


def create_env_file():
    """创建环境变量文件"""
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if env_file.exists():
        print("ℹ️  .env 文件已存在")
        return
    
    if env_example.exists():
        shutil.copy(env_example, env_file)
        print("✅ 已创建 .env 文件")
    else:
        # 创建默认配置
        env_content = """# LLM Gateway 环境变量配置

# Flask 应用配置
FLASK_APP=app.py
FLASK_ENV=production
FLASK_DEBUG=False
FLASK_HOST=0.0.0.0
FLASK_PORT=5000

# Redis 配置
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=logs/gateway.log

# LLM 服务配置文件路径
LLM_CONFIG_FILE=config/llm_services.yaml
"""
        env_file.write_text(env_content)
        print("✅ 已创建默认 .env 文件")


def setup_logging_directory():
    """设置日志目录"""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    print("✅ 日志目录已创建")


def validate_config():
    """验证配置文件"""
    config_file = Path("config/llm_services.yaml")
    
    if not config_file.exists():
        print("❌ 配置文件不存在: config/llm_services.yaml")
        return False
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        # 检查必需的配置项
        if 'services' not in config:
            print("❌ 配置文件缺少 'services' 部分")
            return False
        
        services = config['services']
        enabled_count = 0
        
        for name, service_config in services.items():
            if service_config.get('enabled', False):
                enabled_count += 1
                
                # 检查 API 密钥
                api_key = service_config.get('api_key', '')
                if api_key.startswith('your_') or not api_key:
                    print(f"⚠️  服务 '{name}' 的API密钥需要配置")
                else:
                    print(f"✅ 服务 '{name}' 配置正常")
        
        if enabled_count == 0:
            print("⚠️  没有启用任何LLM服务")
        else:
            print(f"✅ 已启用 {enabled_count} 个LLM服务")
        
        return True
        
    except yaml.YAMLError as e:
        print(f"❌ 配置文件格式错误: {e}")
        return False
    except Exception as e:
        print(f"❌ 验证配置文件时出错: {e}")
        return False


def test_redis_connection():
    """测试 Redis 连接"""
    try:
        import redis
        
        r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
        r.ping()
        print("✅ Redis 连接正常")
        return True
    except ImportError:
        print("⚠️  redis-py 未安装，跳过Redis连接测试")
        return False
    except Exception as e:
        print(f"⚠️  Redis 连接失败: {e}")
        print("   提示: 请确保Redis服务正在运行")
        return False


def create_systemd_service():
    """创建 systemd 服务文件"""
    if os.geteuid() != 0:
        print("ℹ️  需要root权限才能创建systemd服务")
        return
    
    current_dir = Path.cwd()
    current_user = os.getenv('SUDO_USER', os.getenv('USER', 'root'))
    
    service_content = f"""[Unit]
Description=LLM Gateway
After=network.target redis.service
Wants=redis.service

[Service]
Type=simple
User={current_user}
WorkingDirectory={current_dir}
Environment=PATH={current_dir}/venv/bin
ExecStart={current_dir}/venv/bin/python app.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
"""
    
    service_file = Path("/etc/systemd/system/llm-gateway.service")
    service_file.write_text(service_content)
    
    subprocess.run(["systemctl", "daemon-reload"])
    subprocess.run(["systemctl", "enable", "llm-gateway"])
    
    print("✅ systemd 服务已创建并启用")


def show_next_steps():
    """显示后续步骤"""
    print("\n🎉 初始化完成！")
    print("\n📋 接下来的步骤:")
    print("1. 编辑配置文件: config/llm_services.yaml")
    print("   - 配置您的 API 密钥")
    print("   - 启用需要的服务")
    print("\n2. 启动服务:")
    print("   python app.py")
    print("\n3. 访问网关:")
    print("   http://localhost:5000")
    print("\n4. 查看API文档:")
    print("   http://localhost:5000/api/services")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="LLM Gateway 设置脚本")
    parser.add_argument("--install-deps", action="store_true", help="安装Python依赖")
    parser.add_argument("--create-service", action="store_true", help="创建systemd服务")
    parser.add_argument("--skip-checks", action="store_true", help="跳过系统检查")
    
    args = parser.parse_args()
    
    print("🚀 LLM Gateway 初始化脚本")
    print("=" * 50)
    
    # 基础检查
    check_python_version()
    
    if not args.skip_checks:
        check_system_resources()
    
    # 安装依赖
    if args.install_deps:
        install_dependencies()
    
    # 创建配置文件
    create_env_file()
    setup_logging_directory()
    
    # 验证配置
    print("\n🔍 验证配置...")
    validate_config()
    
    # 测试连接
    test_redis_connection()
    
    # 创建服务
    if args.create_service:
        create_systemd_service()
    
    show_next_steps()


if __name__ == "__main__":
    main()