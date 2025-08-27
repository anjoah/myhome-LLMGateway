#!/bin/bash
# LLM Gateway 安装脚本
# 适用于 Ubuntu/Debian 系统，特别优化 ARM 架构

set -e  # 遇到错误时退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

# 检查是否为 root 用户
check_root() {
    if [[ $EUID -eq 0 ]]; then
        log_warn "不建议以 root 用户运行，建议创建专用用户"
        read -p "是否继续？(y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
}

# 检测系统信息
detect_system() {
    log_step "检测系统信息..."
    
    # 检测操作系统
    if [[ -f /etc/os-release ]]; then
        . /etc/os-release
        OS=$ID
        OS_VERSION=$VERSION_ID
    else
        log_error "无法检测操作系统"
        exit 1
    fi
    
    # 检测架构
    ARCH=$(uname -m)
    
    # 检测内存
    MEMORY_KB=$(grep MemTotal /proc/meminfo | awk '{print $2}')
    MEMORY_MB=$((MEMORY_KB / 1024))
    
    # 检测CPU核数
    CPU_CORES=$(nproc)
    
    log_info "操作系统: $OS $OS_VERSION"
    log_info "架构: $ARCH"
    log_info "内存: ${MEMORY_MB}MB"
    log_info "CPU核数: $CPU_CORES"
    
    # 检查系统要求
    if [[ "$OS" != "ubuntu" ]] && [[ "$OS" != "debian" ]]; then
        log_warn "未测试的操作系统: $OS"
    fi
    
    if [[ $MEMORY_MB -lt 256 ]]; then
        log_warn "内存可能不足: ${MEMORY_MB}MB (建议至少256MB)"
    fi
}

# 更新系统包
update_system() {
    log_step "更新系统包..."
    
    sudo apt update
    sudo apt upgrade -y
    
    log_info "系统包更新完成"
}

# 安装系统依赖
install_system_deps() {
    log_step "安装系统依赖..."
    
    # 基础依赖包
    PACKAGES=(
        "python3"
        "python3-pip"
        "python3-venv"
        "python3-dev"
        "build-essential"
        "curl"
        "wget"
        "git"
        "supervisor"
        "nginx"
        "redis-server"
        "htop"
        "vim"
    )
    
    log_info "安装包: ${PACKAGES[*]}"
    sudo apt install -y "${PACKAGES[@]}"
    
    log_info "系统依赖安装完成"
}

# 创建用户和目录
setup_user_and_dirs() {
    log_step "设置用户和目录..."
    
    # 创建专用用户（如果不存在）
    if ! id "llm-gateway" &>/dev/null; then
        sudo useradd -r -s /bin/bash -d /opt/llm-gateway -m llm-gateway
        log_info "创建用户: llm-gateway"
    else
        log_info "用户已存在: llm-gateway"
    fi
    
    # 创建目录结构
    sudo mkdir -p /opt/llm-gateway
    sudo mkdir -p /var/log/llm-gateway
    sudo mkdir -p /etc/llm-gateway
    
    # 设置权限
    sudo chown -R llm-gateway:llm-gateway /opt/llm-gateway
    sudo chown -R llm-gateway:llm-gateway /var/log/llm-gateway
    sudo chown -R llm-gateway:llm-gateway /etc/llm-gateway
    
    log_info "用户和目录设置完成"
}

# 安装 Python 依赖
install_python_deps() {
    log_step "安装 Python 依赖..."
    
    # 切换到应用目录
    cd /opt/llm-gateway
    
    # 创建虚拟环境
    sudo -u llm-gateway python3 -m venv venv
    
    # 激活虚拟环境并安装依赖
    sudo -u llm-gateway bash -c "
        source venv/bin/activate
        pip install --upgrade pip
        pip install -r requirements.txt
    "
    
    log_info "Python 依赖安装完成"
}

# 复制应用文件
copy_application_files() {
    log_step "复制应用文件..."
    
    # 获取脚本所在目录
    SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
    
    # 复制应用文件
    sudo cp -r "$SCRIPT_DIR"/* /opt/llm-gateway/
    
    # 设置权限
    sudo chown -R llm-gateway:llm-gateway /opt/llm-gateway
    
    # 创建环境变量文件
    if [[ ! -f /opt/llm-gateway/.env ]]; then
        sudo -u llm-gateway cp /opt/llm-gateway/.env.example /opt/llm-gateway/.env
        log_info "创建环境变量文件: /opt/llm-gateway/.env"
    else
        log_info "环境变量文件已存在"
    fi
    
    log_info "应用文件复制完成"
}

# 配置 Redis
configure_redis() {
    log_step "配置 Redis..."
    
    # Redis 配置优化（针对低内存环境）
    sudo tee /etc/redis/redis.conf > /dev/null <<EOF
# Basic settings
bind 127.0.0.1
port 6379
timeout 0
tcp-keepalive 60

# Memory optimization for ARM/low-memory systems
maxmemory 64mb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
save 60 10000

# Logging
loglevel notice
logfile /var/log/redis/redis-server.log

# Security
protected-mode yes

# Performance optimization for ARM
tcp-backlog 128
databases 1
EOF
    
    # 启动并启用 Redis
    sudo systemctl enable redis-server
    sudo systemctl restart redis-server
    
    log_info "Redis 配置完成"
}

# 配置 Supervisor
configure_supervisor() {
    log_step "配置 Supervisor..."
    
    # 创建 Supervisor 配置文件
    sudo tee /etc/supervisor/conf.d/llm-gateway.conf > /dev/null <<EOF
[program:llm-gateway]
command=/opt/llm-gateway/venv/bin/python app.py
directory=/opt/llm-gateway
user=llm-gateway
autostart=true
autorestart=true
startretries=3
redirect_stderr=true
stdout_logfile=/var/log/llm-gateway/app.log
stdout_logfile_maxbytes=10MB
stdout_logfile_backups=5
environment=PATH="/opt/llm-gateway/venv/bin"

[program:llm-gateway-worker]
command=/opt/llm-gateway/venv/bin/python -c "
import time
import logging
from modules.redis_storage import get_redis_storage
from modules.logger import setup_logging

setup_logging()
logger = logging.getLogger('cleanup_worker')
redis_storage = get_redis_storage()

while True:
    try:
        redis_storage.clean_old_data(days=30)
        logger.info('数据清理完成')
        time.sleep(24 * 3600)  # 24小时执行一次
    except Exception as e:
        logger.error(f'数据清理失败: {e}')
        time.sleep(3600)  # 错误后1小时重试
"
directory=/opt/llm-gateway
user=llm-gateway
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/llm-gateway/worker.log
stdout_logfile_maxbytes=10MB
stdout_logfile_backups=5
environment=PATH="/opt/llm-gateway/venv/bin"
EOF
    
    # 重新加载 Supervisor 配置
    sudo supervisorctl reread
    sudo supervisorctl update
    
    log_info "Supervisor 配置完成"
}

# 配置 Nginx
configure_nginx() {
    log_step "配置 Nginx..."
    
    # 创建 Nginx 配置文件
    sudo tee /etc/nginx/sites-available/llm-gateway > /dev/null <<EOF
server {
    listen 80;
    server_name _;
    
    # 日志配置
    access_log /var/log/nginx/llm-gateway.access.log;
    error_log /var/log/nginx/llm-gateway.error.log;
    
    # 客户端最大请求体大小
    client_max_body_size 10M;
    
    # 代理配置
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        # 超时配置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        # 缓冲配置
        proxy_buffering on;
        proxy_buffer_size 8k;
        proxy_buffers 16 8k;
    }
    
    # 静态文件配置
    location /static/ {
        alias /opt/llm-gateway/static/;
        expires 1d;
        add_header Cache-Control "public, immutable";
    }
    
    # 健康检查
    location /health {
        access_log off;
        return 200 "healthy\\n";
        add_header Content-Type text/plain;
    }
}
EOF
    
    # 启用站点
    sudo ln -sf /etc/nginx/sites-available/llm-gateway /etc/nginx/sites-enabled/
    sudo rm -f /etc/nginx/sites-enabled/default
    
    # 测试配置
    sudo nginx -t
    
    # 重启 Nginx
    sudo systemctl enable nginx
    sudo systemctl restart nginx
    
    log_info "Nginx 配置完成"
}

# 创建管理脚本
create_management_scripts() {
    log_step "创建管理脚本..."
    
    # 创建启动脚本
    sudo tee /usr/local/bin/llm-gateway > /dev/null <<'EOF'
#!/bin/bash
# LLM Gateway 管理脚本

case "$1" in
    start)
        echo "启动 LLM Gateway..."
        sudo supervisorctl start llm-gateway:*
        sudo systemctl start nginx
        ;;
    stop)
        echo "停止 LLM Gateway..."
        sudo supervisorctl stop llm-gateway:*
        sudo systemctl stop nginx
        ;;
    restart)
        echo "重启 LLM Gateway..."
        sudo supervisorctl restart llm-gateway:*
        sudo systemctl restart nginx
        ;;
    status)
        echo "=== LLM Gateway 状态 ==="
        sudo supervisorctl status llm-gateway:*
        echo ""
        echo "=== Nginx 状态 ==="
        sudo systemctl status nginx --no-pager -l
        echo ""
        echo "=== Redis 状态 ==="
        sudo systemctl status redis-server --no-pager -l
        ;;
    logs)
        echo "=== 应用日志 ==="
        sudo tail -f /var/log/llm-gateway/app.log
        ;;
    config)
        echo "编辑配置文件..."
        sudo -u llm-gateway nano /opt/llm-gateway/.env
        ;;
    update)
        echo "更新 LLM Gateway..."
        cd /opt/llm-gateway
        sudo -u llm-gateway git pull
        sudo -u llm-gateway bash -c "source venv/bin/activate && pip install -r requirements.txt"
        sudo supervisorctl restart llm-gateway:*
        ;;
    *)
        echo "用法: $0 {start|stop|restart|status|logs|config|update}"
        exit 1
        ;;
esac
EOF
    
    sudo chmod +x /usr/local/bin/llm-gateway
    
    log_info "管理脚本创建完成"
    log_info "使用方法: llm-gateway {start|stop|restart|status|logs|config|update}"
}

# 配置防火墙
configure_firewall() {
    log_step "配置防火墙..."
    
    if command -v ufw >/dev/null 2>&1; then
        sudo ufw allow 22/tcp
        sudo ufw allow 80/tcp
        sudo ufw allow 443/tcp
        echo "y" | sudo ufw enable
        log_info "UFW 防火墙配置完成"
    else
        log_warn "UFW 未安装，跳过防火墙配置"
    fi
}

# 启动服务
start_services() {
    log_step "启动服务..."
    
    # 启动 Redis
    sudo systemctl start redis-server
    
    # 启动应用
    sudo supervisorctl start llm-gateway:*
    
    # 启动 Nginx
    sudo systemctl start nginx
    
    log_info "所有服务启动完成"
}

# 验证安装
verify_installation() {
    log_step "验证安装..."
    
    # 等待服务启动
    sleep 5
    
    # 检查服务状态
    echo "=== 服务状态 ==="
    sudo supervisorctl status llm-gateway:*
    sudo systemctl status redis-server --no-pager -l
    sudo systemctl status nginx --no-pager -l
    
    echo ""
    echo "=== 连接测试 ==="
    
    # 测试健康检查
    if curl -s http://localhost/api/health > /dev/null; then
        log_info "✓ 健康检查通过"
    else
        log_error "✗ 健康检查失败"
    fi
    
    # 测试首页
    if curl -s http://localhost/ > /dev/null; then
        log_info "✓ 首页访问正常"
    else
        log_error "✗ 首页访问失败"
    fi
    
    # 获取本机IP
    LOCAL_IP=$(hostname -I | awk '{print $1}')
    
    echo ""
    log_info "=== 安装完成 ==="
    log_info "本地访问: http://localhost/"
    log_info "网络访问: http://$LOCAL_IP/"
    log_info "配置文件: /opt/llm-gateway/.env"
    log_info "日志文件: /var/log/llm-gateway/"
    log_info "管理命令: llm-gateway {start|stop|restart|status|logs|config}"
    echo ""
    log_warn "请编辑 /opt/llm-gateway/.env 和 /opt/llm-gateway/config/llm_services.yaml"
    log_warn "配置您的 API 密钥，然后重启服务: llm-gateway restart"
}

# 主函数
main() {
    echo "========================================"
    echo "       LLM Gateway 安装脚本"
    echo "========================================"
    echo ""
    
    check_root
    detect_system
    
    echo ""
    log_info "开始安装 LLM Gateway..."
    
    update_system
    install_system_deps
    setup_user_and_dirs
    copy_application_files
    install_python_deps
    configure_redis
    configure_supervisor
    configure_nginx
    create_management_scripts
    configure_firewall
    start_services
    verify_installation
    
    echo ""
    log_info "🎉 LLM Gateway 安装完成！"
}

# 运行主函数
main "$@"