# LLM Gateway - 家用LLM智能网关

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.3+-green.svg)](https://flask.palletsprojects.com)
[![Redis](https://img.shields.io/badge/Redis-7+-red.svg)](https://redis.io)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> 一个轻量级、高性能的LLM服务统一网关，专为家庭和小型团队设计。支持多个主流LLM服务提供商，提供统一的API接口，并具备完整的请求统计和监控功能。

## 📋 目录

- [功能特性](#功能特性)
- [支持的服务](#支持的服务)
- [系统要求](#系统要求)
- [快速开始](#快速开始)
- [安装部署](#安装部署)
- [配置说明](#配置说明)
- [API文档](#api文档)
- [使用示例](#使用示例)
- [监控和统计](#监控和统计)
- [故障排除](#故障排除)
- [开发指南](#开发指南)
- [贡献指南](#贡献指南)
- [许可证](#许可证)

## 🌟 功能特性

### 核心功能
- 🔄 **统一API接口** - 兼容OpenAI API格式，无需修改现有代码
- 🎯 **多服务支持** - 支持DeepSeek、Kimi、ChatGPT、通义千问、智谱AI等
- 📊 **请求统计** - 完整的token使用量统计和请求监控
- 🚀 **高性能** - 专为低资源环境优化，支持ARM架构
- 🔒 **无身份验证** - 家庭内网使用，无需复杂的身份验证机制
- 📝 **详细日志** - 彩色日志输出，便于调试和监控

### 技术特性
- ⚡ **轻量级** - 内存占用少于64MB，适合资源受限环境
- 🔧 **易部署** - 支持Docker、systemd多种部署方式
- 📈 **可扩展** - 模块化设计，易于添加新的LLM服务
- 💾 **数据持久化** - Redis存储，支持内存降级
- 🔄 **负载均衡** - 支持多种负载均衡策略
- ⏰ **自动重试** - 内置重试机制和错误处理

## 🎯 支持的服务

| 服务提供商 | 模型 | 状态 | 说明 |
|------------|------|------|------|
| DeepSeek | deepseek-chat | ✅ 支持 | 高性价比，推荐 |
| Kimi (月之暗面) | moonshot-v1-8k | ✅ 支持 | 长文本处理 |
| OpenAI | gpt-3.5-turbo, gpt-4 | ✅ 支持 | 标准OpenAI API |
| 通义千问 | qwen-turbo | ✅ 支持 | 阿里云服务 |
| 智谱AI | glm-4 | ✅ 支持 | 国产化选择 |

> 💡 **提示**: 更多服务正在开发中，欢迎提交Issue或PR添加新的服务支持。

## 💻 系统要求

### 最低要求
- **操作系统**: Ubuntu 18.04+ / Debian 10+
- **架构**: x86_64, aarch64 (ARM64)
- **内存**: 256MB RAM (推荐512MB+)
- **存储**: 1GB 可用空间
- **网络**: 互联网连接（用于访问LLM API）

### 推荐配置
- **CPU**: 2核心以上
- **内存**: 1GB RAM
- **存储**: 5GB 可用空间（用于日志和缓存）

### 软件依赖
- Python 3.8+
- Redis 6.0+
- Nginx (可选，用于反向代理)

## 🚀 快速开始

### 方法一：一键安装脚本（推荐）

```bash
# 克隆项目
git clone https://github.com/your-username/llm-gateway.git
cd llm-gateway

# 运行安装脚本
sudo bash install.sh
```

### 方法二：Docker 部署

```bash
# 克隆项目
git clone https://github.com/your-username/llm-gateway.git
cd llm-gateway

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，配置必要参数

# 启动服务
docker-compose up -d
```

### 方法三：手动安装

```bash
# 克隆项目
git clone https://github.com/your-username/llm-gateway.git
cd llm-gateway

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 初始化配置
python setup.py --install-deps

# 配置服务（见配置说明章节）
cp .env.example .env
vim config/llm_services.yaml

# 启动服务
python app.py
```

## 📦 安装部署

### 自动安装脚本

安装脚本 `install.sh` 会自动完成以下操作：

1. **系统检测** - 检测操作系统、架构和资源
2. **依赖安装** - 安装Python、Redis、Nginx等系统依赖
3. **用户创建** - 创建专用的 `llm-gateway` 用户
4. **服务配置** - 配置Redis、Supervisor、Nginx
5. **防火墙设置** - 配置必要的防火墙规则
6. **服务启动** - 启动所有相关服务

```bash
# 查看安装脚本帮助
bash install.sh --help

# 运行完整安装
sudo bash install.sh
```

### Docker 部署

Docker方式部署适合开发和测试环境：

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 手动部署

适合需要自定义配置的高级用户：

```bash
# 1. 创建用户和目录
sudo useradd -r -s /bin/bash -d /opt/llm-gateway -m llm-gateway
sudo mkdir -p /var/log/llm-gateway
sudo chown llm-gateway:llm-gateway /var/log/llm-gateway

# 2. 安装应用
cd /opt/llm-gateway
git clone https://github.com/your-username/llm-gateway.git .
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. 配置服务（参考 install.sh 中的配置部分）
# ...

# 4. 启动服务
systemctl start redis-server
systemctl start llm-gateway
systemctl start nginx
```

## ⚙️ 配置说明

### 环境变量配置 (.env)

```bash
# Flask 应用配置
FLASK_APP=app.py
FLASK_ENV=production           # 生产环境使用 production
FLASK_DEBUG=False              # 生产环境设为 False
FLASK_HOST=0.0.0.0            # 监听所有接口
FLASK_PORT=5000               # 应用端口

# Redis 配置
REDIS_HOST=localhost          # Redis 主机
REDIS_PORT=6379              # Redis 端口
REDIS_DB=0                   # Redis 数据库编号
REDIS_PASSWORD=              # Redis 密码（如果有）

# 日志配置
LOG_LEVEL=INFO               # 日志级别: DEBUG, INFO, WARNING, ERROR
LOG_FILE=logs/gateway.log    # 日志文件路径

# LLM 服务配置文件路径
LLM_CONFIG_FILE=config/llm_services.yaml
```

### LLM服务配置 (config/llm_services.yaml)

这是最重要的配置文件，包含所有LLM服务的详细配置：

```yaml
services:
  # DeepSeek 配置示例
  deepseek:
    name: "DeepSeek"
    base_url: "https://api.deepseek.com"
    api_key: "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"  # 替换为实际密钥
    model: "deepseek-chat"
    max_tokens: 4096
    temperature: 0.7
    enabled: true                    # 设为 true 启用服务
    headers:
      Content-Type: "application/json"
      Authorization: "Bearer {api_key}"
    endpoints:
      chat: "/v1/chat/completions"
      models: "/v1/models"

  # Kimi 配置示例
  kimi:
    name: "Kimi"
    base_url: "https://api.moonshot.cn"
    api_key: "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"  # 替换为实际密钥
    model: "moonshot-v1-8k"
    max_tokens: 8192
    temperature: 0.7
    enabled: true
    headers:
      Content-Type: "application/json"
      Authorization: "Bearer {api_key}"
    endpoints:
      chat: "/v1/chat/completions"
      models: "/v1/models"

# 路由配置
routing:
  default_service: "deepseek"    # 默认使用的服务
  load_balancing: "round_robin"  # 负载均衡策略
  retry:
    max_attempts: 3              # 最大重试次数
    delay_seconds: 1             # 重试延迟
    backoff_factor: 2            # 退避因子

# 限制配置
limits:
  requests_per_minute: 60        # 每分钟请求限制
  max_request_tokens: 4096       # 单次请求最大token数
  request_timeout: 30            # 请求超时时间（秒）
```

### API密钥获取

各服务的API密钥获取方法：

1. **DeepSeek**: [https://platform.deepseek.com/](https://platform.deepseek.com/)
2. **Kimi**: [https://platform.moonshot.cn/](https://platform.moonshot.cn/)
3. **OpenAI**: [https://platform.openai.com/](https://platform.openai.com/)
4. **通义千问**: [https://dashscope.aliyun.com/](https://dashscope.aliyun.com/)
5. **智谱AI**: [https://open.bigmodel.cn/](https://open.bigmodel.cn/)

## 📖 API文档

### 标准聊天接口

#### POST /v1/chat/completions

兼容OpenAI API的标准接口，支持所有OpenAI参数。

**请求体**:
```json
{
  "model": "deepseek-chat",
  "messages": [
    {
      "role": "system",
      "content": "你是一个有用的AI助手。"
    },
    {
      "role": "user", 
      "content": "你好！"
    }
  ],
  "max_tokens": 1000,
  "temperature": 0.7,
  "service": "deepseek"
}
```

**响应**:
```json
{
  "id": "chatcmpl-123",
  "object": "chat.completion",
  "created": 1677652288,
  "model": "deepseek-chat",
  "service_name": "deepseek",
  "request_id": "req_abc123",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant",
      "content": "你好！我是AI助手，很高兴为您服务！"
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 20,
    "completion_tokens": 12,
    "total_tokens": 32
  }
}
```

#### POST /chat/{service_name}

直接指定服务的聊天接口。

```bash
# 使用DeepSeek服务
curl -X POST http://localhost:5000/chat/deepseek \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "Hello!"}]
  }'

# 使用Kimi服务
curl -X POST http://localhost:5000/chat/kimi \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "你好!"}]
  }'
```

### 管理接口

#### GET /api/services

获取所有可用服务信息。

**响应**:
```json
{
  "services": [
    {
      "name": "deepseek",
      "display_name": "DeepSeek",
      "model": "deepseek-chat",
      "available": true,
      "base_url": "https://api.deepseek.com",
      "max_tokens": 4096
    }
  ],
  "default_service": "deepseek",
  "total_enabled": 2,
  "total_available": 2
}
```

#### GET /api/stats[/{date}]

获取统计信息。

```bash
# 获取今日统计
curl http://localhost:5000/api/stats

# 获取指定日期统计
curl http://localhost:5000/api/stats/2024-01-15
```

**响应**:
```json
{
  "daily": {
    "date": "2024-01-15",
    "total_requests": 150,
    "total_request_tokens": 12000,
    "total_response_tokens": 8000,
    "total_tokens": 20000
  },
  "services": {
    "deepseek": {
      "requests": 100,
      "request_tokens": 8000,
      "response_tokens": 5000
    },
    "kimi": {
      "requests": 50,
      "request_tokens": 4000,
      "response_tokens": 3000
    }
  },
  "status": {
    "success": 145,
    "error": 3,
    "timeout": 2
  }
}
```

#### GET /api/requests

获取最近的请求记录。

**参数**:
- `limit`: 限制数量 (默认50，最大100)
- `service`: 服务过滤 (可选)

```bash
# 获取最近50条记录
curl http://localhost:5000/api/requests

# 获取最近20条DeepSeek记录
curl "http://localhost:5000/api/requests?limit=20&service=deepseek"
```

#### GET /api/health

健康检查接口。

**响应**:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "1.0.0",
  "components": {
    "redis": {
      "status": "healthy",
      "message": "Redis连接正常"
    },
    "config": {
      "status": "healthy", 
      "enabled_services": 2,
      "available_services": 2
    }
  },
  "system": {
    "cpu_percent": 15.5,
    "memory_percent": 45.2,
    "uptime_seconds": 86400
  }
}
```

## 💡 使用示例

### Python 客户端示例

```python
import requests
import json

# 配置
BASE_URL = "http://localhost:5000"

# 使用标准接口
def chat_completion(messages, service="deepseek"):
    url = f"{BASE_URL}/v1/chat/completions"
    payload = {
        "messages": messages,
        "service": service,
        "max_tokens": 1000,
        "temperature": 0.7
    }
    
    response = requests.post(url, json=payload)
    return response.json()

# 示例对话
messages = [
    {"role": "system", "content": "你是一个有用的AI助手。"},
    {"role": "user", "content": "请解释什么是机器学习？"}
]

result = chat_completion(messages)
print(result["choices"][0]["message"]["content"])
```

### JavaScript/Node.js 示例

```javascript
const axios = require('axios');

const BASE_URL = 'http://localhost:5000';

async function chatCompletion(messages, service = 'deepseek') {
  try {
    const response = await axios.post(`${BASE_URL}/v1/chat/completions`, {
      messages: messages,
      service: service,
      max_tokens: 1000,
      temperature: 0.7
    });
    
    return response.data;
  } catch (error) {
    console.error('Error:', error.response?.data || error.message);
    throw error;
  }
}

// 使用示例
const messages = [
  { role: 'system', content: '你是一个有用的AI助手。' },
  { role: 'user', content: '今天天气怎么样？' }
];

chatCompletion(messages)
  .then(result => {
    console.log(result.choices[0].message.content);
  })
  .catch(console.error);
```

### Curl 示例

```bash
# 基础聊天请求
curl -X POST http://localhost:5000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "Hello!"}
    ],
    "service": "deepseek",
    "max_tokens": 100
  }'

# 使用不同的服务
curl -X POST http://localhost:5000/chat/kimi \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "你好！"}
    ],
    "temperature": 0.8
  }'

# 获取服务列表
curl http://localhost:5000/api/services | jq .

# 获取统计信息
curl http://localhost:5000/api/stats | jq .

# 健康检查
curl http://localhost:5000/api/health | jq .
```

## 📊 监控和统计

### Web管理界面

访问 `http://localhost:5000/` 查看管理界面，包含：

1. **系统状态** - CPU、内存、Redis连接状态
2. **服务状态** - 各LLM服务的可用性
3. **实时统计** - 今日请求量、token使用量
4. **API文档** - 接口说明和使用方法

### 日志监控

```bash
# 查看应用日志
tail -f /var/log/llm-gateway/app.log

# 查看错误日志  
grep ERROR /var/log/llm-gateway/app.log

# 使用管理脚本查看日志
llm-gateway logs
```

### 性能监控

```bash
# 查看系统资源使用
htop

# 查看Redis状态
redis-cli info

# 查看服务状态
llm-gateway status
```

### 统计数据

系统会自动记录以下统计信息：

- **请求统计**: 总请求数、成功/失败数、平均响应时间
- **Token统计**: 请求token数、响应token数、总消耗
- **服务统计**: 各服务的使用情况和性能数据
- **时间统计**: 按小时、天、月的使用趋势

## 🔧 故障排除

### 常见问题

#### 1. 服务启动失败

**问题**: 应用无法启动或端口占用

**解决方法**:
```bash
# 检查端口占用
sudo netstat -tlnp | grep :5000

# 停止占用端口的进程
sudo fuser -k 5000/tcp

# 重启服务
llm-gateway restart
```

#### 2. Redis连接失败

**问题**: Redis连接错误或超时

**解决方法**:
```bash
# 检查Redis状态
systemctl status redis-server

# 启动Redis
systemctl start redis-server

# 测试连接
redis-cli ping
```

#### 3. API密钥错误

**问题**: LLM服务返回401或403错误

**解决方法**:
```bash
# 检查配置文件
vim /opt/llm-gateway/config/llm_services.yaml

# 验证API密钥格式
# DeepSeek: sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
# Kimi: sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
# OpenAI: sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# 重启服务应用配置
llm-gateway restart
```

#### 4. 内存不足

**问题**: 系统内存占用过高

**解决方法**:
```bash
# 检查内存使用
free -h

# 优化Redis配置
vim /etc/redis/redis.conf
# 设置: maxmemory 64mb

# 清理旧数据
redis-cli FLUSHDB

# 重启服务
systemctl restart redis-server
```

### 日志分析

#### 错误日志关键字

- `ERROR` - 应用错误
- `CRITICAL` - 严重错误
- `HTTP 4xx/5xx` - API请求错误
- `timeout` - 超时错误
- `connection` - 连接问题

#### 常用日志命令

```bash
# 查看最近的错误
grep -i error /var/log/llm-gateway/app.log | tail -20

# 查看API错误
grep "HTTP [45]" /var/log/llm-gateway/app.log

# 查看今天的日志
grep "$(date +%Y-%m-%d)" /var/log/llm-gateway/app.log

# 实时监控日志
tail -f /var/log/llm-gateway/app.log | grep -i error
```

### 性能优化

#### 1. 内存优化

```bash
# 优化Redis配置
echo 'maxmemory 128mb' >> /etc/redis/redis.conf
echo 'maxmemory-policy allkeys-lru' >> /etc/redis/redis.conf

# 设置系统交换
sudo swapon /swapfile  # 如果有交换文件
```

#### 2. 网络优化

```bash
# 优化网络参数
echo 'net.core.somaxconn = 1024' >> /etc/sysctl.conf
echo 'net.ipv4.tcp_max_syn_backlog = 2048' >> /etc/sysctl.conf
sysctl -p
```

#### 3. 应用优化

```python
# 在 .env 中调整参数
REDIS_CONNECTION_POOL_MAX=10
REQUEST_TIMEOUT=30
LOG_LEVEL=WARNING  # 减少日志输出
```

## 🛠️ 开发指南

### 项目结构

```
llm-gateway/
├── app.py                    # Flask 主应用
├── requirements.txt          # Python 依赖
├── .env.example             # 环境变量示例
├── config/
│   └── llm_services.yaml    # LLM 服务配置
├── modules/
│   ├── __init__.py
│   ├── config_manager.py    # 配置管理
│   ├── redis_storage.py     # Redis 存储
│   ├── llm_adapter.py       # LLM 适配器
│   └── logger.py            # 日志管理
├── logs/                    # 日志目录
├── static/                  # 静态文件
├── templates/               # HTML 模板
├── tests/                   # 测试文件
├── docker/                  # Docker 配置
├── install.sh               # 安装脚本
├── setup.py                 # 初始化脚本
├── Dockerfile              # Docker 镜像
├── docker-compose.yml      # Docker Compose
└── README.md               # 说明文档
```

### 添加新的LLM服务

1. **在配置文件中添加服务**:

```yaml
# config/llm_services.yaml
services:
  new_service:
    name: "新服务"
    base_url: "https://api.example.com"
    api_key: "your_api_key"
    model: "default-model"
    enabled: true
    headers:
      Content-Type: "application/json"
      Authorization: "Bearer {api_key}"
    endpoints:
      chat: "/v1/chat/completions"
```

2. **创建适配器类**:

```python
# modules/llm_adapter.py
class NewServiceAdapter(BaseLLMAdapter):
    def __init__(self):
        super().__init__('new_service')
    
    def prepare_request(self, llm_request: LLMRequest) -> Tuple[str, Dict[str, str], Dict[str, Any]]:
        # 实现请求准备逻辑
        pass
    
    def parse_response(self, response: requests.Response, request_start_time: float) -> LLMResponse:
        # 实现响应解析逻辑
        pass

# 在 LLMAdapterManager 中注册
class LLMAdapterManager:
    def __init__(self):
        self.adapters = {
            # ... 现有适配器
            'new_service': NewServiceAdapter(),
        }
```

### 本地开发

```bash
# 克隆项目
git clone https://github.com/your-username/llm-gateway.git
cd llm-gateway

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装开发依赖
pip install -r requirements.txt
pip install pytest black flake8

# 运行测试
pytest tests/

# 代码格式化
black modules/ app.py

# 代码检查
flake8 modules/ app.py

# 启动开发服务器
python app.py
```

### 测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_config_manager.py

# 生成测试覆盖率报告
pytest --cov=modules --cov-report=html
```

### 扩展功能

#### 1. 添加新的负载均衡策略

```python
# modules/llm_adapter.py
def weighted_round_robin(services, weights):
    """加权轮询负载均衡"""
    # 实现逻辑
    pass
```

#### 2. 添加缓存机制

```python
# modules/cache.py
class ResponseCache:
    """响应缓存管理"""
    
    def get(self, key):
        """获取缓存"""
        pass
    
    def set(self, key, value, ttl=3600):
        """设置缓存"""
        pass
```

#### 3. 添加限流功能

```python
# modules/rate_limiter.py
class RateLimiter:
    """请求限流器"""
    
    def is_allowed(self, client_id, limit, window):
        """检查是否允许请求"""
        pass
```

## 🤝 贡献指南

我们欢迎所有形式的贡献！请参考以下指南：

### 报告Bug

1. 确认问题不在已知问题列表中
2. 提供详细的错误信息和日志
3. 说明复现步骤和环境信息

### 功能建议

1. 在Issues中描述新功能的需求
2. 说明功能的使用场景和价值
3. 提供可能的实现方案

### 代码贡献

1. Fork 项目并创建分支
2. 编写代码和测试
3. 确保代码通过所有测试
4. 提交Pull Request

### 开发规范

- 代码风格遵循PEP 8
- 提交信息使用中文，格式清晰
- 为新功能编写测试用例
- 更新相关文档

## 📄 许可证

本项目基于 MIT 许可证开源。详见 [LICENSE](LICENSE) 文件。

## 🙏 致谢

- [Flask](https://flask.palletsprojects.com/) - Web框架
- [Redis](https://redis.io/) - 数据存储
- [OpenAI](https://openai.com/) - API标准参考
- 所有贡献者和用户的支持

## 📞 支持

如果您在使用过程中遇到问题：

1. 查看本文档的故障排除章节
2. 搜索已有的Issues
3. 提交新的Issue描述问题
4. 加入讨论组获取帮助

---

⭐ **如果这个项目对您有帮助，请给我们一个Star！**