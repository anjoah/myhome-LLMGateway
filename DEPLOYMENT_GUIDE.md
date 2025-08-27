# LLM Gateway 部署指南

## 📦 项目概述

LLM Gateway 是一个轻量级、高性能的LLM服务统一网关，支持多个主流LLM服务提供商，提供统一的OpenAI兼容API接口。

### 核心特性
- 🎯 **多服务支持**: DeepSeek、Kimi、ChatGPT、通义千问、智谱AI
- ⚡ **高性能**: 专为ARM架构和低资源环境优化
- 📊 **完整监控**: Redis存储，详细统计和日志
- 🔒 **无身份验证**: 适合家庭内网使用
- 🚀 **易部署**: 支持一键安装、Docker、手动部署

## 🎯 适用场景

### ✅ 推荐使用场景
- 家庭/小型团队的AI服务统一管理
- 多个LLM服务的成本和使用量统一监控
- 需要在ARM设备（如树莓派）上运行LLM网关
- 内网环境下的AI服务代理和负载均衡
- 开发测试环境的LLM API统一接口

### ❌ 不适合的场景
- 大规模企业生产环境（建议使用专业的API网关）
- 需要复杂身份验证和权限控制的场景
- 对安全性有严格要求的公网部署

## 🚀 快速部署

### 方法一：一键自动安装（推荐）

```bash
# 1. 下载项目
git clone https://github.com/your-username/llm-gateway.git
cd llm-gateway

# 2. 运行自动安装脚本
sudo bash install.sh

# 安装完成后，服务会自动启动
# 访问: http://your-server-ip/
```

**自动安装包含:**
- ✅ 系统依赖安装（Python、Redis、Nginx）
- ✅ 应用部署和配置
- ✅ 系统服务设置（Supervisor、systemd）
- ✅ 防火墙配置
- ✅ 日志轮转设置

### 方法二：Docker快速部署

```bash
# 1. 下载项目
git clone https://github.com/your-username/llm-gateway.git
cd llm-gateway

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 文件

# 3. 启动服务
docker-compose up -d

# 4. 查看状态
docker-compose ps
docker-compose logs -f
```

## ⚙️ 配置说明

### 1. 基础配置 (.env)
```bash
# Flask配置
FLASK_HOST=0.0.0.0          # 监听地址
FLASK_PORT=5000             # 服务端口
FLASK_ENV=production        # 运行环境
FLASK_DEBUG=False           # 调试模式

# Redis配置  
REDIS_HOST=localhost        # Redis主机
REDIS_PORT=6379            # Redis端口
REDIS_DB=0                 # 数据库编号

# 日志配置
LOG_LEVEL=INFO             # 日志级别
LOG_FILE=logs/gateway.log  # 日志文件
```

### 2. LLM服务配置 (config/llm_services.yaml)

**关键配置项:**
```yaml
services:
  deepseek:
    api_key: "sk-your-deepseek-api-key"    # 必须配置
    enabled: true                          # 启用服务
    
  kimi:
    api_key: "sk-your-kimi-api-key"        # 必须配置  
    enabled: true                          # 启用服务

routing:
  default_service: "deepseek"              # 默认服务
  
limits:
  requests_per_minute: 60                  # 速率限制
  request_timeout: 30                      # 请求超时
```

**获取API密钥:**
- DeepSeek: https://platform.deepseek.com/
- Kimi: https://platform.moonshot.cn/  
- OpenAI: https://platform.openai.com/
- 通义千问: https://dashscope.aliyun.com/
- 智谱AI: https://open.bigmodel.cn/

## 🔧 部署后配置

### 1. 配置API密钥
```bash
# 编辑LLM服务配置
sudo nano /opt/llm-gateway/config/llm_services.yaml

# 配置完成后重启服务
llm-gateway restart
```

### 2. 验证部署
```bash
# 检查服务状态
llm-gateway status

# 测试API接口
curl http://localhost/api/health

# 查看服务列表
curl http://localhost/api/services
```

### 3. 测试聊天接口
```bash
curl -X POST http://localhost/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "Hello!"}],
    "service": "deepseek"
  }'
```

## 📊 监控和维护

### 1. 管理命令
```bash
llm-gateway start       # 启动服务
llm-gateway stop        # 停止服务  
llm-gateway restart     # 重启服务
llm-gateway status      # 查看状态
llm-gateway logs        # 查看日志
llm-gateway config      # 编辑配置
```

### 2. 日志查看
```bash
# 实时日志
tail -f /var/log/llm-gateway/app.log

# 错误日志
grep ERROR /var/log/llm-gateway/app.log

# 今日统计
curl http://localhost/api/stats
```

### 3. 性能监控
- **Web界面**: http://your-server-ip/
- **健康检查**: http://your-server-ip/api/health  
- **使用统计**: http://your-server-ip/api/stats

## 🚨 故障排除

### 常见问题及解决方案

#### 1. 服务无法启动
```bash
# 检查端口占用
sudo netstat -tlnp | grep :5000

# 杀死占用进程
sudo fuser -k 5000/tcp

# 重启服务
llm-gateway restart
```

#### 2. Redis连接失败
```bash  
# 检查Redis状态
systemctl status redis-server

# 启动Redis
systemctl start redis-server

# 测试连接
redis-cli ping
```

#### 3. API密钥错误
```bash
# 检查配置文件
cat /opt/llm-gateway/config/llm_services.yaml

# 验证密钥格式（应以sk-开头）
# 重启应用配置
llm-gateway restart
```

#### 4. 内存不足
```bash
# 检查内存使用
free -h

# 优化Redis内存限制
echo 'maxmemory 64mb' >> /etc/redis/redis.conf
systemctl restart redis-server
```

## 🔒 安全建议

### 网络安全
```bash
# 配置防火墙（仅允许内网访问）
ufw allow from 192.168.0.0/16 to any port 80
ufw allow from 10.0.0.0/8 to any port 80
ufw deny 80

# 使用Nginx限制访问
# 在 /etc/nginx/sites-available/llm-gateway 中添加:
# allow 192.168.0.0/16;
# allow 10.0.0.0/8;
# deny all;
```

### 数据安全
```bash  
# 定期备份Redis数据
redis-cli BGSAVE

# 设置日志轮转
# 已在install.sh中自动配置

# 清理旧数据（自动执行，也可手动）
redis-cli FLUSHDB  # 清空所有数据
```

## 📈 性能优化

### ARM设备优化
```bash
# 减少内存使用
echo 'maxmemory 64mb' >> /etc/redis/redis.conf
echo 'maxmemory-policy allkeys-lru' >> /etc/redis/redis.conf

# 调整日志级别
# 在.env中设置: LOG_LEVEL=WARNING
```

### 高并发优化  
```bash
# 增加连接数限制
echo 'net.core.somaxconn = 1024' >> /etc/sysctl.conf
sysctl -p

# 使用Nginx负载均衡（多实例）
# 修改 /etc/nginx/sites-available/llm-gateway
```

## 📋 维护清单

### 日常维护
- [ ] 检查服务状态 (`llm-gateway status`)
- [ ] 查看错误日志 (`grep ERROR /var/log/llm-gateway/app.log`)
- [ ] 监控系统资源 (`htop`, `free -h`)
- [ ] 检查磁盘空间 (`df -h`)

### 周期维护  
- [ ] 清理旧日志文件（logrotate自动处理）
- [ ] 检查API密钥是否过期
- [ ] 更新系统安全补丁 (`apt update && apt upgrade`)
- [ ] 备份配置文件

### 扩展升级
- [ ] 添加新的LLM服务支持
- [ ] 升级到新版本 (`llm-gateway update`)
- [ ] 调整配置参数优化性能

## 🆘 获取帮助

如遇到问题，请按以下顺序寻求帮助:

1. **查看文档**: README.md 和本部署指南
2. **检查日志**: `/var/log/llm-gateway/app.log`
3. **搜索问题**: GitHub Issues 页面
4. **提交问题**: 提供详细的错误信息和环境信息

**问题反馈模板:**
```
环境信息:
- 操作系统: Ubuntu 20.04 LTS
- 架构: aarch64  
- 内存: 1GB
- 部署方式: 一键安装脚本

问题描述:
[详细描述问题和复现步骤]

错误日志:
[粘贴相关错误日志]
```

---

🎉 **祝您使用愉快！如有问题，欢迎反馈交流。**