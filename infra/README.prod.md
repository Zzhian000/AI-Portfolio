# 经问生产部署说明

## 1. 准备配置

```powershell
Copy-Item .env.production.example .env.production
```

必须修改：

- `APP_DOMAIN`
- `POSTGRES_PASSWORD`
- `REDIS_PASSWORD`
- `SESSION_SECRET`
- `APP_ENCRYPTION_KEY`
- `BACKUP_DIR`
- 智谱与阿里云凭据

生成应用密钥：

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

`SESSION_SECRET` 与 `APP_ENCRYPTION_KEY` 必须分别生成，不能复用。

## 2. 启动生产栈

```powershell
docker compose `
  --env-file .env.production `
  -f infra/docker-compose.prod.yml `
  up -d --build
```

生产栈包含：

- Caddy：80/443 与自动 HTTPS
- React/Nginx：前端
- FastAPI：后端
- PostgreSQL：业务数据库
- Redis：会话、验证码与短信限流
- migrate：启动前执行 Alembic
- backup：每日 PostgreSQL 备份
- maintenance：清理过期验证码、撤销会话和匿名事件
- monitor：健康检查与可选 Webhook 告警

API 的 8000 端口只在 Docker 内网开放。

## 3. 健康检查

```powershell
curl https://你的域名/api/v1/health/ready
```

生产环境不公开 `/docs` 和 `/openapi.json`。

## 4. 备份与恢复

备份目录由 `BACKUP_DIR` 指定，建议挂载独立磁盘。

手动恢复：

```sh
docker run --rm \
  --network career-evidence-agent-prod_default \
  -e POSTGRES_HOST=postgres \
  -e POSTGRES_DB=career \
  -e POSTGRES_USER=career \
  -e PGPASSWORD="$POSTGRES_PASSWORD" \
  -e BACKUP_FILE=/backups/你的备份.dump \
  -v "$BACKUP_DIR:/backups:ro" \
  -v "$PWD/infra/restore-postgres.sh:/restore.sh:ro" \
  postgres:16-alpine sh /restore.sh
```

恢复后重新运行健康检查，并在隔离环境验证数据。

## 5. 告警

在 `.env.production` 设置：

```text
ALERT_WEBHOOK_URL=你的通用Webhook地址
```

监控服务会在健康检查连续失败达到阈值后发送 JSON 告警，并支持冷却时间，避免重复通知。

## 6. 更新与回滚

更新：

```powershell
git pull
docker compose --env-file .env.production -f infra/docker-compose.prod.yml up -d --build
```

回滚前先确认数据库迁移兼容性并保留当次备份。应用镜像与 Git tag 应保持一一对应。
