# 服务器部署（Linux + systemd）

把 skill 部署到一台 7×24 常开的 Linux 服务器，彻底摆脱"本地电脑必须开机"的限制，每天准点推送。

> macOS 本地部署请用项目根目录的 `install.sh`，不需要看这里。

---

## 适用场景

- 有一台常开的 Linux 服务器（云主机 / 公司内网机器）
- 希望推送不受个人电脑开关机、睡眠影响

---

## 中国大陆服务器（无代理）

如果服务器在中国大陆且**无法配置出海代理**，需要在 `.env` 里加两行，让数据源走国内可访问的地址：

```bash
HF_ENDPOINT=https://hf-mirror.com    # HuggingFace 走国内镜像
TECH_DIGEST_MODE=daily               # 跳过被墙的 Anthropic，只保留 HF + GitHub
```

各服务在中国大陆的可达性：

| 服务 | 用途 | 可达 | 处理方式 |
|---|---|---|---|
| 飞书 API | 发卡片/收回调 | ✅ | 直连 |
| DeepSeek API | LLM 重排/摘要 | ✅ | 直连 |
| GitHub Trending | 数据源 | ⚠️ 多数可达 | 直连 |
| HuggingFace | 数据源 | ❌ | 走 `hf-mirror.com` 镜像 |
| Anthropic | 数据源 | ❌ | 设 `TECH_DIGEST_MODE=daily` 跳过 |

> 如果服务器能配代理，则改为填 `TECH_DIGEST_PROXY=http://...`，三个数据源全部保留，无需镜像。

---

## 部署步骤

```bash
# 1. 装环境
sudo apt update && sudo apt install -y python3 python3-pip git

# 2. 拉代码
git clone https://github.com/YOUR_USERNAME/tech-digest-skill
cd tech-digest-skill

# 3. 配置凭证
cp .env.example .env
vim .env          # 填飞书 + LLM 凭证；中国大陆服务器加上面两行

# 4. 一键部署
sudo bash deploy/install-server.sh
```

`install-server.sh` 会自动：
1. 安装 Python 依赖
2. 创建数据目录 `~/.tech-digest/`
3. 把 systemd 服务文件填好路径后装到 `/etc/systemd/system/`
4. 启动并设为开机自启

---

## 部署后会有两个服务

| 服务 | 作用 | 类型 |
|---|---|---|
| `techdigest-longconn.service` | 回调接收器，记录用户点击 | 常驻，崩溃自动重启 |
| `techdigest-daily.timer` | 每天 09:00 触发推送 | 定时器 |

---

## 常用运维命令

```bash
# 看回调接收器状态
systemctl status techdigest-longconn

# 看下次推送时间
systemctl list-timers techdigest-daily

# 实时看日志
journalctl -u techdigest-longconn -f

# 手动触发一次推送（测试）
sudo systemctl start techdigest-daily.service

# 改完 .env 后重启服务生效
sudo systemctl restart techdigest-longconn
```

---

## 改推送时间

编辑 `/etc/systemd/system/techdigest-daily.timer`，修改 `OnCalendar` 那一行：

```ini
OnCalendar=*-*-* 18:30:00     # 改成每天 18:30
```

然后重新加载：

```bash
sudo systemctl daemon-reload
sudo systemctl restart techdigest-daily.timer
```

---

## 卸载

```bash
sudo systemctl disable --now techdigest-longconn.service techdigest-daily.timer
sudo rm /etc/systemd/system/techdigest-longconn.service \
        /etc/systemd/system/techdigest-daily.service \
        /etc/systemd/system/techdigest-daily.timer
sudo systemctl daemon-reload
```
