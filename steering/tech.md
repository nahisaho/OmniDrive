# Technology Stack

**Project**: OmniDrive
**Last Updated**: 2025-11-18
**Version**: 1.1 (Phase 1 Complete)
**Status**: ✅ Core stack validated

---

## Overview

This document defines the approved technology stack for OmniDrive. All development MUST use these technologies unless explicitly approved via Phase -1 Gate (Article VIII: Anti-Abstraction).

**Phase 1 Status**: All core technologies validated with 118 passing tests (81.71% coverage).

---

## Primary Technologies

### Programming Languages

| Language   | Version | Usage                        | Notes                                           |
| ---------- | ------- | ---------------------------- | ----------------------------------------------- |
| Python     | 3.12+   | Primary application language | Type hints (PEP 695/698), asyncio, performance+ |
| SQL        | -       | Database queries             | Via SQLAlchemy 2.0+ ORM                         |
| Bash/Shell | -       | Scripting, automation        | Docker, CI/CD scripts                           |

### Runtime Environment

- **Python**: 3.12+ (Latest stable)
- **Package Manager**: pip 24.0+ / uv (高速インストーラー)
- **Dependency Management**: pyproject.toml (PEP 621)
- **Virtual Environment**: venv / conda

---

## Python Application Stack

### CLI Framework

**Primary Framework**: Typer

| Technology | Version | Purpose                             |
| ---------- | ------- | ----------------------------------- |
| Typer      | 0.15+   | CLI構築 (Article II: CLI Mandate)   |
| Rich       | 13.0+   | ターミナル出力（プログレスバー等）  |
| Click      | 8.0+    | Typerの基盤（間接依存）             |

### Validation & Models

| Library     | Version | Purpose                          |
| ----------- | ------- | -------------------------------- |
| Pydantic    | 2.10+   | データ検証、型安全性             |
| SQLAlchemy  | 2.0+    | ORM、マイグレーション            |
| Alembic     | 1.13+   | データベースマイグレーション     |
| Marshmallow | 3.20+   | シリアライゼーション（オプション）|

### Async & Concurrency

| Technology | Version  | Purpose                           |
| ---------- | -------- | --------------------------------- |
| asyncio    | Built-in | 非同期I/O (EventBus, LLM呼び出し) |
| aiohttp    | 3.9+     | 非同期HTTPクライアント            |
| aiodns     | 3.2+     | 非同期DNS解決                     |

---

## Database Stack

### Primary Database

**Database**: SQLite (dev) / PostgreSQL (prod)

| Technology | Version     | Purpose                            |
| ---------- | ----------- | ---------------------------------- |
| SQLite     | 3.45+       | ローカル開発、テスト               |
| PostgreSQL | 15+         | 本番環境                           |
| SQLAlchemy | 2.0+        | ORM (async対応)                    |
| Alembic    | 1.13+       | マイグレーション                   |
| aiosqlite  | 0.20+       | SQLite非同期ドライバー             |
| asyncpg    | 0.29+       | PostgreSQL非同期ドライバー         |

### Vector Database

| Technology | Version | Purpose                              |
| ---------- | ------- | ------------------------------------ |
| LanceDB    | 0.17+   | ベクトル検索 (RAG記憶システム)      |
| FAISS      | -       | 代替ベクトル検索 (オプション)        |

### Database Schema Example

```python
# SQLAlchemy 2.0 スキーマ例
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, DateTime
from datetime import datetime

class Base(DeclarativeBase):
    pass

class Task(Base):
    __tablename__ = "tasks"
    
    task_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    description: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
```

### Caching Layer

| Technology   | Version | Purpose                       |
| ------------ | ------- | ----------------------------- |
| functools    | Built-in| @lru_cache デコレーター       |
| cachetools   | 5.0+    | 高度なキャッシング戦略        |

---

## LLM & AI Stack

### LLM Integration

**Primary Integration**: LiteLLM + Ollama (ADR-003, Migrated)

| Technology | Version | Purpose                                  | Status |
| ---------- | ------- | ---------------------------------------- | ------ |
| LiteLLM    | 1.77+   | 統一LLMインターフェイス (100+ providers) | ✅ Implemented |
| Ollama     | 0.1.0+  | ローカルLLM実行 (デフォルト)             | ✅ Default |
| OpenAI SDK | 1.57+   | OpenAI直接アクセス (オプション)          | ⏳ Optional |
| Anthropic SDK | 0.39+ | Anthropic直接アクセス (オプション)      | ⏳ Optional |

**Phase 1 Default Model**: `ollama/llama3.2` (cost-free, offline)

**対応LLMプロバイダー**:
- ✅ Ollama (llama3.2, codellama, mistral) - **DEFAULT**
- ⏳ OpenAI (gpt-4, gpt-4-turbo, gpt-3.5-turbo) - Optional
- ⏳ Anthropic (claude-3-opus, claude-3-sonnet, claude-3-haiku) - Optional
- ⏳ Azure OpenAI - Optional
- ⏳ Google (Gemini Pro) - Optional

### Embedding & RAG

| Technology | Version | Purpose                          | Status |
| ---------- | ------- | -------------------------------- | ------ |
| SimpleRAG (Keyword) | Built-in | キーワードベース記憶 (Phase 1) | ✅ Implemented |
| LanceDB    | 0.17+   | ベクトルストア (Phase 2)         | ⏳ Planned |
| sentence-transformers | 3.3+ | ローカル埋め込み(Phase 2)    | ⏳ Planned |

**Phase 1 Implementation**: Keyword-based recall (no embeddings API)
- Algorithm: Keyword overlap + exact substring matching
- Benefits: Fast (<10ms), offline, zero cost
- Coverage: 100% (20 integration tests passing)

**Phase 2 Upgrade**: GraphRAG with LanceDB vector store

---

## Testing Stack

### Test Frameworks

| Technology     | Version | Purpose                                | Status |
| -------------- | ------- | -------------------------------------- | ------ |
| pytest         | 9.0+    | メインテストフレームワーク             | ✅ 118 tests passing |
| pytest-asyncio | 0.24+   | 非同期テストサポート                   | ✅ Validated |
| pytest-cov     | 6.0+    | カバレッジ測定                         | ✅ 81.71% coverage |
| pytest-mock    | 3.14+   | モック機能                             | ✅ Used in unit tests |

**Phase 1 Test Results**:
- Unit tests: 90/90 passing (100%)
- Integration tests: 28/55 running (100% pass rate, Docker tests pending)
- Overall coverage: 81.71% (exceeds 80% target)

### Testing Libraries

| Library           | Version | Purpose                        |
| ----------------- | ------- | ------------------------------ |
| Playwright        | 1.51+   | E2Eテスト (ブラウザ自動化)     |
| httpx             | 0.28+   | 非同期HTTPテスト               |
| testcontainers    | 4.9+    | Dockerコンテナテスト環境       |
| pytest-docker     | 3.1+    | Docker Compose統合             |

### Test Databases

- **Integration Tests**: 実PostgreSQL (Docker container)
- **Unit Tests**: モックリポジトリレイヤー
- **E2E Tests**: 専用テストデータベース

**Docker Compose** for test services:

```yaml
services:
  test-db:
    image: postgres:15-alpine
    environment:
      POSTGRES_PASSWORD: test
      POSTGRES_DB: omnidrive_test
    ports:
      - '5432:5432'
```

**Constitutional Compliance (Article IX)**:

- 統合テストは実データベース使用必須
- 統合テストは実Docker使用必須
- モックはLLM APIのみ（コスト・レート制限対策）

---

## Runtime & Sandbox Stack

### Sandbox Execution

**Primary Runtime**: Docker (ADR-004)

| Technology | Version | Purpose                          |
| ---------- | ------- | -------------------------------- |
| Docker     | 7.1+    | SDK for Python                   |
| Docker Engine | 20.10+ | コンテナランタイム            |

**サンドボックスイメージ**:
- `python:3.12-slim` - Python実行環境
- `node:20-alpine` - Node.js実行環境 (オプション)
- `ubuntu:22.04` - 汎用Linux環境

### Tool Integration

| Technology | Version | Purpose                          |
| ---------- | ------- | -------------------------------- |
| Playwright | 1.51+   | ブラウザ自動化                   |
| pandas     | 2.2+    | データ分析ツール                 |
| numpy      | 2.2+    | 数値計算                         |
| matplotlib | 3.9+    | グラフ描画                       |

---

## Build & Development Tools

### Build Tools

| Tool       | Version | Purpose                      |
| ---------- | ------- | ---------------------------- |
| setuptools | 75.0+   | Pythonパッケージビルド       |
| wheel      | 0.45+   | ディストリビューション       |
| build      | 1.2+    | PEP 517準拠ビルドツール      |

### Code Quality

| Tool    | Version | Purpose                        |
| ------- | ------- | ------------------------------ |
| ruff    | 0.8+    | 高速linter & formatter         |
| mypy    | 1.13+   | 型チェック                     |
| black   | 24.0+   | コードフォーマッター (optional) |
| isort   | 5.13+   | import整理                     |
| pre-commit | 4.0+ | Git hooks                      |

**ruff Configuration** (`pyproject.toml`):

```toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP"]
ignore = ["E501"]  # Line too long (handled by formatter)

[tool.mypy]
python_version = "3.12"
strict = true
```

---

## CI/CD Stack

### CI/CD Platform

| Technology         | Version | Purpose                           |
| ------------------ | ------- | --------------------------------- |
| {{CI_CD_PLATFORM}} | -       | Continuous Integration/Deployment |
| GitHub Actions     | -       | CI/CD workflows                   |
| GitLab CI          | -       | Alternative CI/CD                 |

### Deployment

| Technology     | Version | Purpose                        |
| -------------- | ------- | ------------------------------ |
| Docker         | 24.0+   | Containerization               |
| Docker Compose | 2.0+    | Multi-container apps (dev)     |
| Kubernetes     | 1.28+   | Container orchestration (prod) |

---

## Cloud Infrastructure

### Cloud Provider

**Primary Provider**: {{CLOUD_PROVIDER}}

| Service              | Purpose             |
| -------------------- | ------------------- |
| {{COMPUTE_SERVICE}}  | Application hosting |
| {{DATABASE_SERVICE}} | Managed database    |
| {{STORAGE_SERVICE}}  | Object storage      |
| {{CACHE_SERVICE}}    | Managed Redis       |

### Infrastructure as Code

| Technology   | Version     | Purpose                     |
| ------------ | ----------- | --------------------------- |
| {{IAC_TOOL}} | {{VERSION}} | Infrastructure provisioning |
| Terraform    | 1.6+        | Cloud infrastructure        |
| Bicep        | Latest      | Azure infrastructure        |

---

## Monitoring & Observability

### Logging

| Technology       | Version     | Purpose                       |
| ---------------- | ----------- | ----------------------------- |
| {{LOGGING_TOOL}} | {{VERSION}} | Log aggregation               |
| Winston          | 3.0+        | Application logging (Node.js) |
| Pino             | 8.0+        | Fast logging (alternative)    |

**Log Format**: JSON

```typescript
// Example log entry
{
  "timestamp": "2025-11-16T10:00:00Z",
  "level": "info",
  "message": "User logged in",
  "context": {
    "userId": "uuid",
    "ip": "192.168.1.1"
  },
  "traceId": "trace-id"
}
```

### Monitoring

| Technology          | Version     | Purpose                |
| ------------------- | ----------- | ---------------------- |
| {{MONITORING_TOOL}} | {{VERSION}} | Application monitoring |
| Prometheus          | 2.0+        | Metrics collection     |
| Grafana             | 10.0+       | Metrics visualization  |

### Tracing

| Technology       | Version     | Purpose             |
| ---------------- | ----------- | ------------------- |
| {{TRACING_TOOL}} | {{VERSION}} | Distributed tracing |
| OpenTelemetry    | Latest      | Tracing standard    |
| Jaeger           | 1.50+       | Tracing backend     |

### Error Tracking

| Technology | Version | Purpose                      |
| ---------- | ------- | ---------------------------- |
| Sentry     | Latest  | Error tracking and reporting |

---

## Documentation Tools

### API Documentation

| Tool               | Version | Purpose                |
| ------------------ | ------- | ---------------------- |
| OpenAPI/Swagger    | 3.0+    | REST API documentation |
| GraphQL Playground | -       | GraphQL API explorer   |
| Postman            | Latest  | API testing and docs   |

### Code Documentation

| Tool      | Version | Purpose                  |
| --------- | ------- | ------------------------ |
| TSDoc     | -       | TypeScript documentation |
| JSDoc     | -       | JavaScript documentation |
| Storybook | 7.0+    | Component documentation  |

---

## Development Tools

### Code Editors

- **Recommended**: Visual Studio Code
- **Extensions**:
  - ESLint
  - Prettier
  - TypeScript
  - Prisma
  - Tailwind CSS IntelliSense

### Database Tools

| Tool          | Version  | Purpose               |
| ------------- | -------- | --------------------- |
| Prisma Studio | Built-in | Database GUI          |
| pgAdmin       | 4.0+     | PostgreSQL admin      |
| TablePlus     | Latest   | Multi-database client |

### API Testing

| Tool     | Version | Purpose                  |
| -------- | ------- | ------------------------ |
| Postman  | Latest  | API testing              |
| Insomnia | Latest  | REST/GraphQL client      |
| curl     | -       | Command-line API testing |

---

## Security Tools

### Security Scanning

| Tool      | Version  | Purpose                           |
| --------- | -------- | --------------------------------- |
| npm audit | Built-in | Dependency vulnerability scanning |
| Snyk      | Latest   | Continuous security monitoring    |
| OWASP ZAP | Latest   | Security testing                  |

### Secrets Management

| Tool                | Version     | Purpose                    |
| ------------------- | ----------- | -------------------------- |
| {{SECRETS_TOOL}}    | {{VERSION}} | Secrets management         |
| .env files          | -           | Local development secrets  |
| AWS Secrets Manager | -           | Production secrets (AWS)   |
| Azure Key Vault     | -           | Production secrets (Azure) |

---

## Package Management

### Dependency Management

```toml
# pyproject.toml structure
[project]
name = "omnidrive"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "typer>=0.15.1",
    "pydantic>=2.10.4",
    "litellm>=1.77.0",
    "lancedb>=0.17.0",
    "sqlalchemy>=2.0.36",
    "docker>=7.1.0",
    "playwright>=1.51.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.24.0",
    "pytest-cov>=6.0.0",
    "ruff>=0.8.0",
    "mypy>=1.13.0",
]

[project.scripts]
omnidrive = "omnidrive.cli:app"
```

### Version Pinning

- **Minimum Versions**: `>=` for一般依存関係
- **Exact Versions**: `==` for критические依存関係 (LLM SDK等)
- **Lock Files**: Commit `uv.lock` / `requirements.lock`

---

## Framework-Specific Configurations

### Python Configuration

**pyproject.toml完全版**:

```toml
[project]
name = "omnidrive"
version = "0.1.0"
description = "高性能自律型AIエージェントシステム"
requires-python = ">=3.12"

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
asyncio_mode = "auto"

[tool.coverage.run]
source = ["omnidrive"]
omit = ["*/tests/*", "*/migrations/*"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.mypy]
python_version = "3.12"
strict = true
warn_return_any = true
warn_unused_configs = true
```

---

## Anti-Abstraction Policy (Article VIII)

**CRITICAL**: Use framework APIs directly. Do NOT create custom abstraction layers.

### ✅ Allowed

```python
# LiteLLMを直接使用
import litellm
response = await litellm.acompletion(
    model="gpt-4",
    messages=[...]
)

# SQLAlchemyを直接使用
from sqlalchemy import select
result = await session.execute(select(Task).where(Task.id == task_id))

# Dockerクライアントを直接使用
import docker
client = docker.from_env()
container = client.containers.run("python:3.12-slim", ...)
```

### ❌ Prohibited (Without Phase -1 Gate Approval)

```python
# ❌ カスタムデータベースラッパー
class MyDatabase:
    async def find(self, id: str):  # SQLAlchemyをラップ
        ...

# ❌ カスタムLLMラッパー
class MyLLM:
    async def complete(self, prompt: str):  # LiteLLMをラップ
        ...
```

**Exception**: Multi-framework support or justified architectural need requires Phase -1 Gate approval with:

1. Multi-framework justification
2. Team expertise analysis
3. Migration path documentation
4. Approval from @system-architect + @software-developer

---

## Technology Selection Criteria

When evaluating new technologies:

1. **Community Support**: Active maintenance, large community
2. **Documentation**: Comprehensive, up-to-date
3. **Type Safety**: TypeScript support preferred
4. **Performance**: Benchmarked performance metrics
5. **Security**: Regular security updates
6. **License**: Compatible with project (MIT, Apache 2.0 preferred)
7. **Team Expertise**: Team familiarity with technology
8. **Constitutional Alignment**: Supports Library-First, Test-First principles

---

## Deprecated Technologies

| Technology | Deprecated Date | Replacement | Migration Deadline |
| ---------- | --------------- | ----------- | ------------------ |
| [Old Tech] | [Date]          | [New Tech]  | [Date]             |

---

## Changelog

### Version 1.1 (Planned)

- [Planned technology updates]

---

**Last Updated**: 2025-11-17
**Maintained By**: {{MAINTAINER}}
