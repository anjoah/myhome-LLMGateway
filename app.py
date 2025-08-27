#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM Gateway 主应用程序
家用LLM智能网关 - 统一管理多个LLM服务的请求转发网关

功能特性:
- 支持多个LLM服务提供商 (DeepSeek, Kimi, ChatGPT, 通义千问, 智谱AI)
- 统一的API接口
- Redis数据存储和统计
- 请求日志记录
- 无身份验证访问
- 低资源消耗，适合ARM架构部署
"""

import os
import time
import json
import traceback
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
from dotenv import load_dotenv
import psutil
import threading

# 导入自定义模块
from modules.config_manager import get_config_manager
from modules.redis_storage import get_redis_storage
from modules.llm_adapter import get_llm_adapter_manager, LLMRequest
from modules.logger import setup_logging, get_logger, get_request_logger, get_performance_logger

# 加载环境变量
load_dotenv()

# 创建Flask应用
app = Flask(__name__)

# 配置CORS，允许跨域请求
CORS(app, resources={
    r"/*": {
        "origins": "*",
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})

# 设置日志
setup_logging()
logger = get_logger(__name__)
request_logger = get_request_logger()
performance_logger = get_performance_logger()

# 获取核心组件
config_manager = get_config_manager()
redis_storage = get_redis_storage()
llm_adapter_manager = get_llm_adapter_manager()

# 应用信息
APP_INFO = {
    "name": "LLM Gateway",
    "version": "1.0.0",
    "description": "家用LLM智能网关 - 统一管理多个LLM服务的请求转发网关",
    "author": "LLM Gateway Team",
    "features": [
        "多LLM服务提供商支持",
        "统一API接口",
        "Redis数据存储",
        "请求统计和监控", 
        "无身份验证访问",
        "ARM架构优化"
    ]
}


def get_client_info(request):
    """获取客户端信息"""
    user_ip = request.headers.get('X-Forwarded-For', 
                                 request.headers.get('X-Real-IP', 
                                                   request.remote_addr))
    user_agent = request.headers.get('User-Agent', '')
    return user_ip, user_agent


@app.before_request
def before_request():
    """请求前处理"""
    request.start_time = time.time()
    
    # 记录请求信息
    user_ip, user_agent = get_client_info(request)
    request_logger.log_request(
        method=request.method,
        path=request.path,
        user_ip=user_ip,
        user_agent=user_agent
    )


@app.after_request
def after_request(response):
    """请求后处理"""
    # 计算请求耗时
    duration_ms = (time.time() - request.start_time) * 1000
    
    # 记录响应信息
    request_logger.log_response(
        status_code=response.status_code,
        duration_ms=duration_ms
    )
    
    # 记录慢请求
    performance_logger.log_slow_request(duration_ms)
    
    return response


@app.errorhandler(Exception)
def handle_exception(e):
    """全局异常处理"""
    user_ip, user_agent = get_client_info(request)
    
    # 记录错误
    request_logger.log_error(
        error=e,
        context={
            "path": request.path,
            "method": request.method,
            "user_ip": user_ip
        }
    )
    
    # 返回错误响应
    if hasattr(e, 'code') and hasattr(e, 'name'):
        # HTTP异常
        return jsonify({
            "error": {
                "type": e.name,
                "message": str(e.description),
                "code": e.code
            }
        }), e.code
    else:
        # 其他异常
        return jsonify({
            "error": {
                "type": "InternalServerError",
                "message": "内部服务器错误",
                "details": str(e) if app.debug else None
            }
        }), 500


# ==================== 首页和系统信息 ====================

@app.route('/')
def index():
    """首页 - 显示网关信息和管理面板"""
    
    # 获取系统状态
    enabled_services = config_manager.get_enabled_services()
    available_services = llm_adapter_manager.get_available_services()
    
    # 获取今日统计
    today = datetime.now().strftime('%Y-%m-%d')
    today_stats = redis_storage.get_statistics(date=today)
    
    # 系统资源使用情况
    memory_info = psutil.virtual_memory()
    cpu_percent = psutil.cpu_percent(interval=1)
    
    # HTML模板
    template = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ app_info.name }}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background-color: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; }
        .header { text-align: center; margin-bottom: 40px; }
        .card { background: white; padding: 20px; margin: 20px 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .status-good { color: #28a745; }
        .status-warning { color: #ffc107; }
        .status-error { color: #dc3545; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }
        .service-list { list-style: none; padding: 0; }
        .service-list li { padding: 8px; border-left: 4px solid #007bff; margin: 5px 0; background: #f8f9fa; }
        .stats-table { width: 100%; border-collapse: collapse; }
        .stats-table th, .stats-table td { padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }
        .api-section { margin-top: 40px; }
        .endpoint { background: #e9ecef; padding: 10px; margin: 5px 0; border-radius: 4px; font-family: monospace; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{{ app_info.name }}</h1>
            <p>{{ app_info.description }}</p>
            <p><strong>版本:</strong> {{ app_info.version }}</p>
        </div>
        
        <div class="grid">
            <!-- 系统状态 -->
            <div class="card">
                <h3>系统状态</h3>
                <p><strong>CPU使用率:</strong> {{ cpu_percent }}%</p>
                <p><strong>内存使用:</strong> {{ memory_used_mb }}MB / {{ memory_total_mb }}MB ({{ memory_percent }}%)</p>
                <p><strong>Redis连接:</strong> 
                    {% if redis_available %}
                        <span class="status-good">✓ 正常</span>
                    {% else %}
                        <span class="status-warning">⚠ 使用内存存储</span>
                    {% endif %}
                </p>
            </div>
            
            <!-- 服务状态 -->
            <div class="card">
                <h3>LLM服务状态</h3>
                <p><strong>已启用服务 ({{ enabled_services|length }}):</strong></p>
                <ul class="service-list">
                    {% for service in enabled_services %}
                    <li>
                        {% if service in available_services %}
                            <span class="status-good">✓</span>
                        {% else %}
                            <span class="status-error">✗</span>
                        {% endif %}
                        {{ service }}
                    </li>
                    {% endfor %}
                </ul>
            </div>
            
            <!-- 今日统计 -->
            <div class="card">
                <h3>今日统计 ({{ today }})</h3>
                {% if today_stats.daily %}
                <table class="stats-table">
                    <tr><th>总请求数</th><td>{{ today_stats.daily.total_requests }}</td></tr>
                    <tr><th>请求Tokens</th><td>{{ today_stats.daily.total_request_tokens }}</td></tr>
                    <tr><th>响应Tokens</th><td>{{ today_stats.daily.total_response_tokens }}</td></tr>
                    <tr><th>总Tokens</th><td>{{ today_stats.daily.total_tokens }}</td></tr>
                </table>
                {% else %}
                <p>暂无数据</p>
                {% endif %}
            </div>
        </div>
        
        <!-- API接口文档 -->
        <div class="api-section card">
            <h3>API接口</h3>
            <h4>聊天完成接口</h4>
            <div class="endpoint">POST /v1/chat/completions</div>
            <div class="endpoint">POST /chat/{service_name}</div>
            
            <h4>管理接口</h4>
            <div class="endpoint">GET /api/services - 获取可用服务列表</div>
            <div class="endpoint">GET /api/stats - 获取统计信息</div>
            <div class="endpoint">GET /api/stats/{date} - 获取指定日期统计</div>
            <div class="endpoint">GET /api/health - 健康检查</div>
        </div>
        
        <div class="card">
            <h3>功能特性</h3>
            <ul>
                {% for feature in app_info.features %}
                <li>{{ feature }}</li>
                {% endfor %}
            </ul>
        </div>
    </div>
</body>
</html>
    '''
    
    return render_template_string(template, 
        app_info=APP_INFO,
        enabled_services=enabled_services,
        available_services=available_services,
        today=today,
        today_stats=today_stats,
        cpu_percent=cpu_percent,
        memory_used_mb=round(memory_info.used / 1024 / 1024),
        memory_total_mb=round(memory_info.total / 1024 / 1024),
        memory_percent=round(memory_info.percent, 1),
        redis_available=redis_storage._is_redis_available()
    )


@app.route('/api/health')
def health_check():
    """健康检查接口"""
    
    # 检查各个组件状态
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": APP_INFO["version"],
        "components": {
            "redis": {
                "status": "healthy" if redis_storage._is_redis_available() else "degraded",
                "message": "Redis连接正常" if redis_storage._is_redis_available() else "使用内存存储"
            },
            "config": {
                "status": "healthy",
                "enabled_services": len(config_manager.get_enabled_services()),
                "available_services": len(llm_adapter_manager.get_available_services())
            }
        },
        "system": {
            "cpu_percent": psutil.cpu_percent(),
            "memory_percent": psutil.virtual_memory().percent,
            "uptime_seconds": time.time() - psutil.boot_time()
        }
    }
    
    # 如果有组件不健康，整体状态为degraded
    for component in health_status["components"].values():
        if component["status"] != "healthy":
            health_status["status"] = "degraded"
            break
    
    status_code = 200 if health_status["status"] == "healthy" else 503
    return jsonify(health_status), status_code


# ==================== LLM API接口 ====================

@app.route('/v1/chat/completions', methods=['POST'])
def chat_completions():
    """标准OpenAI兼容的聊天完成接口"""
    
    try:
        # 解析请求数据
        data = request.get_json()
        if not data:
            return jsonify({"error": {"message": "请求体不能为空", "type": "invalid_request"}}), 400
        
        # 获取用户信息
        user_ip, user_agent = get_client_info(request)
        
        # 创建LLM请求对象
        llm_request = LLMRequest(
            messages=data.get('messages', []),
            model=data.get('model'),
            max_tokens=data.get('max_tokens'),
            temperature=data.get('temperature'),
            stream=data.get('stream', False),
            top_p=data.get('top_p'),
            frequency_penalty=data.get('frequency_penalty'),
            presence_penalty=data.get('presence_penalty'),
            stop=data.get('stop')
        )
        
        # 验证必需参数
        if not llm_request.messages:
            return jsonify({"error": {"message": "messages参数是必需的", "type": "invalid_request"}}), 400
        
        # 选择服务
        service_name = data.get('service') or llm_adapter_manager.get_default_service()
        if not service_name:
            return jsonify({"error": {"message": "没有可用的LLM服务", "type": "service_unavailable"}}), 503
        
        # 发送请求
        response = llm_adapter_manager.send_request(service_name, llm_request, user_ip, user_agent)
        
        # 记录token使用情况
        usage = response.usage
        performance_logger.log_token_usage(
            service=service_name,
            model=response.model,
            request_tokens=usage.get('prompt_tokens', 0),
            response_tokens=usage.get('completion_tokens', 0),
            request_id=response.request_id
        )
        
        # 构建响应
        response_data = {
            "id": response.id,
            "object": response.object,
            "created": response.created,
            "model": response.model,
            "choices": response.choices,
            "usage": response.usage,
            "service_name": response.service_name
        }
        
        if response.request_id:
            response_data["request_id"] = response.request_id
        
        return jsonify(response_data)
        
    except ValueError as e:
        return jsonify({"error": {"message": str(e), "type": "invalid_request"}}), 400
    except Exception as e:
        logger.error(f"聊天完成接口错误: {e}", exc_info=True)
        return jsonify({"error": {"message": "处理请求时发生错误", "type": "internal_error"}}), 500


@app.route('/chat/<service_name>', methods=['POST'])
def chat_with_service(service_name):
    """指定服务的聊天接口"""
    
    try:
        # 检查服务是否可用
        if service_name not in llm_adapter_manager.get_available_services():
            return jsonify({"error": {"message": f"服务 '{service_name}' 不可用", "type": "service_unavailable"}}), 404
        
        # 解析请求数据并添加服务参数
        data = request.get_json()
        if not data:
            return jsonify({"error": {"message": "请求体不能为空", "type": "invalid_request"}}), 400
        
        data['service'] = service_name
        
        # 转发到标准接口
        return chat_completions()
        
    except Exception as e:
        logger.error(f"服务聊天接口错误: {e}", exc_info=True)
        return jsonify({"error": {"message": "处理请求时发生错误", "type": "internal_error"}}), 500


# ==================== 管理API接口 ====================

@app.route('/api/services')
def get_services():
    """获取可用服务列表"""
    
    try:
        enabled_services = config_manager.get_enabled_services()
        available_services = llm_adapter_manager.get_available_services()
        
        services_info = []
        for service_name in enabled_services:
            config = config_manager.get_service_config(service_name)
            if config:
                service_info = {
                    "name": service_name,
                    "display_name": config.get("name", service_name),
                    "model": config.get("model"),
                    "available": service_name in available_services,
                    "base_url": config.get("base_url"),
                    "max_tokens": config.get("max_tokens"),
                }
                services_info.append(service_info)
        
        return jsonify({
            "services": services_info,
            "default_service": config_manager.get_default_service(),
            "total_enabled": len(enabled_services),
            "total_available": len(available_services)
        })
        
    except Exception as e:
        logger.error(f"获取服务列表错误: {e}", exc_info=True)
        return jsonify({"error": {"message": "获取服务列表失败", "type": "internal_error"}}), 500


@app.route('/api/stats')
@app.route('/api/stats/<date>')
def get_statistics(date=None):
    """获取统计信息"""
    
    try:
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        # 验证日期格式
        try:
            datetime.strptime(date, '%Y-%m-%d')
        except ValueError:
            return jsonify({"error": {"message": "日期格式错误，应为YYYY-MM-DD", "type": "invalid_request"}}), 400
        
        stats = redis_storage.get_statistics(date=date)
        
        # 添加服务统计
        enabled_services = config_manager.get_enabled_services()
        service_stats = {}
        
        for service_name in enabled_services:
            service_stat = redis_storage.get_statistics(date=date, service=service_name)
            if 'service' in service_stat:
                service_stats[service_name] = service_stat['service']
        
        if service_stats:
            stats['services'] = service_stats
        
        return jsonify(stats)
        
    except Exception as e:
        logger.error(f"获取统计信息错误: {e}", exc_info=True)
        return jsonify({"error": {"message": "获取统计信息失败", "type": "internal_error"}}), 500


@app.route('/api/requests')
def get_recent_requests():
    """获取最近的请求记录"""
    
    try:
        limit = min(int(request.args.get('limit', 50)), 100)  # 最多100条
        service = request.args.get('service')
        
        records = redis_storage.get_recent_requests(limit=limit, service=service)
        
        # 转换为JSON可序列化的格式
        records_data = []
        for record in records:
            record_data = {
                "request_id": record.request_id,
                "service_name": record.service_name,
                "model": record.model,
                "endpoint": record.endpoint,
                "request_tokens": record.request_tokens,
                "response_tokens": record.response_tokens,
                "total_tokens": record.total_tokens,
                "timestamp": record.timestamp,
                "duration_ms": record.duration_ms,
                "status": record.status,
                "error_message": record.error_message,
                "user_ip": record.user_ip
            }
            records_data.append(record_data)
        
        return jsonify({
            "requests": records_data,
            "total": len(records_data),
            "limit": limit,
            "service_filter": service
        })
        
    except ValueError as e:
        return jsonify({"error": {"message": str(e), "type": "invalid_request"}}), 400
    except Exception as e:
        logger.error(f"获取请求记录错误: {e}", exc_info=True)
        return jsonify({"error": {"message": "获取请求记录失败", "type": "internal_error"}}), 500


# ==================== 应用启动 ====================

def cleanup_old_data():
    """定期清理旧数据"""
    def cleanup_task():
        while True:
            try:
                # 每天清理一次，保留30天数据
                redis_storage.clean_old_data(days=30)
                logger.info("旧数据清理完成")
                time.sleep(24 * 3600)  # 24小时后再次执行
            except Exception as e:
                logger.error(f"清理旧数据失败: {e}")
                time.sleep(3600)  # 发生错误后1小时重试
    
    cleanup_thread = threading.Thread(target=cleanup_task, daemon=True)
    cleanup_thread.start()


if __name__ == '__main__':
    # 获取环境变量配置
    host = os.getenv('FLASK_HOST', '0.0.0.0')
    port = int(os.getenv('FLASK_PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    
    logger.info(f"启动 {APP_INFO['name']} v{APP_INFO['version']}")
    logger.info(f"监听地址: {host}:{port}")
    logger.info(f"调试模式: {debug}")
    logger.info(f"已启用服务: {', '.join(config_manager.get_enabled_services())}")
    logger.info(f"可用服务: {', '.join(llm_adapter_manager.get_available_services())}")
    
    # 启动数据清理任务
    cleanup_old_data()
    
    # 启动Flask应用
    app.run(
        host=host,
        port=port,
        debug=debug,
        threaded=True  # 启用多线程支持
    )