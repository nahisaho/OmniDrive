# Project Structure

**Project**: OmniDrive
**Last Updated**: 2025-11-18
**Version**: 1.1 (Phase 1 Complete)
**Status**: ✅ Core architecture implemented

---

## Architecture Pattern

**Primary Pattern**: Event-Driven Architecture with Pub/Sub (EventBus)

> OmniDriveは、イベント駆動アーキテクチャ（Event-Driven Architecture）を採用し、
> EventBusによるPub/Subパターンでコンポーネント間を疎結合に保つ。
> 参照プロダクト（OpenHands）の実績あるパターンを踏襲し、
> 非同期処理とイベントソーシングで高い拡張性を実現する。

---

## Directory Organization

### Root Structure

```
OmniDrive/
├── omnidrive/            # ✅ Pythonパッケージ (Library-First)
│   ├── __init__.py       # ✅ Package init
│   ├── cli.py            # ✅ CLI実装 (Article II: CLI Mandate)
│   ├── core/             # ✅ コアシステム
│   │   ├── event_bus.py  # ✅ EventBus (Pub/Sub, 100% coverage)
│   │   └── models.py     # ✅ Pydantic models (89% coverage)
│   ├── agents/           # ✅ エージェント実装
│   │   ├── base_agent.py # ✅ BaseAgent (100% coverage)
│   │   └── code_agent.py # ✅ CodeAgent (100% coverage)
│   ├── runtime/          # ✅ ランタイム
│   │   └── docker_runtime.py # ✅ DockerRuntime (100% coverage)
│   ├── memory/           # ✅ 記憶システム
│   │   └── memory_system.py  # ✅ SimpleRAG (100% coverage)
│   ├── llm/              # ✅ LLM統合
│   │   └── llm_adapter.py    # ✅ LiteLLM wrapper (100% coverage)
│   ├── tools/            # ⏳ Phase 2 (MCP統合)
│   ├── state/            # ⏳ Phase 2 (StateTracker)
│   └── db/               # ⏳ Phase 2 (SQLAlchemy)
├── tests/                # ✅ テストスイート (118 passing)
│   ├── unit/             # ✅ 90 tests (100% passing)
│   ├── integration/      # 🔄 55 tests (28 passing, 27 Docker-dependent)
│   └── e2e/              # ⏳ Phase 2
├── References/           # 📚 参照プロジェクト
│   ├── OpenHands/        # Event-driven architecture
│   └── OpenManus/        # MCP server patterns
├── storage/              # ✅ SDD artifacts
│   ├── specs/            # Requirements, design docs
│   ├── changes/          # Delta specifications
│   └── features/         # Feature tracking
├── steering/             # ✅ プロジェクトメモリ (this directory)
│   ├── structure.md      # ✅ This file (updated)
│   ├── tech.md           # ✅ Technology stack
│   ├── product.md        # ✅ Product context
│   └── rules/
│       └── constitution.md # ✅ 9 Constitutional Articles
├── templates/            # ⏳ Document templates
├── pyproject.toml        # ✅ Python project config
├── README.md             # ✅ Project overview
├── CHANGELOG.md          # ✅ Version history
├── CONTRIBUTING.md       # ✅ Development workflow
├── OLLAMA_SETUP.md       # ✅ Ollama configuration
├── PHASE1_REPORT.md      # ✅ Phase 1 completion report
└── AGENTS.md             # ✅ MUSUBI SDD initialization

✅ Complete | 🔄 Partial | ⏳ Planned
```

---

## Library-First Pattern (Article I)

All features begin as independent libraries in `lib/`.

### Pythonパッケージ構造

各モジュールは以下の構造に従う:

```
omnidrive/{{module}}/
├── __init__.py           # Public API exports
├── service.py            # ビジネスロジック
├── repository.py         # データアクセス
├── models.py             # Pydanticモデル
├── errors.py             # カスタム例外
├── validators.py         # 入力検証
└── cli.py                # CLI interface (Article II)

tests/{{module}}/
├── test_service.py       # ユニットテスト
├── test_repository.py    # 統合テスト (実DB使用)
└── test_integration.py   # E2Eテスト
```

### Library Guidelines

- **Independence**: Libraries MUST NOT depend on application code
- **Public API**: All exports via `src/index.ts`
- **Testing**: Independent test suite
- **CLI**: All libraries expose CLI interface (Article II)

---

## Application Structure

### Application Organization

```
app/
├── (auth)/               # Route groups (Next.js App Router)
│   ├── login/
│   │   └── page.tsx
│   └── register/
│       └── page.tsx
├── dashboard/
│   └── page.tsx
├── api/                  # API routes
│   ├── auth/
│   │   └── route.ts
│   └── users/
│       └── route.ts
├── layout.tsx            # Root layout
└── page.tsx              # Home page
```

### Application Guidelines

- **Library Usage**: Applications import from `lib/` modules
- **Thin Controllers**: API routes delegate to library services
- **No Business Logic**: Business logic belongs in libraries

---

## Component Organization

### UI Components

```
components/
├── ui/                   # Base UI components (shadcn/ui)
│   ├── button.tsx
│   ├── input.tsx
│   └── card.tsx
├── auth/                 # Feature-specific components
│   ├── LoginForm.tsx
│   └── RegisterForm.tsx
├── dashboard/
│   └── StatsCard.tsx
└── shared/               # Shared components
    ├── Header.tsx
    └── Footer.tsx
```

### Component Guidelines

- **Composition**: Prefer composition over props drilling
- **Types**: All props typed with TypeScript
- **Tests**: Component tests with React Testing Library

---

## Database Organization

### Schema Organization

```
prisma/
├── schema.prisma         # Prisma schema
├── migrations/           # Database migrations
│   ├── 001_create_users_table/
│   │   └── migration.sql
│   └── 002_create_sessions_table/
│       └── migration.sql
└── seed.ts               # Database seed data
```

### Database Guidelines

- **Migrations**: All schema changes via migrations
- **Naming**: snake_case for tables and columns
- **Indexes**: Index foreign keys and frequently queried columns

---

## Test Organization

### Test Structure

```
tests/
├── unit/                 # Unit tests (per library)
│   └── auth/
│       └── service.test.ts
├── integration/          # Integration tests (real services)
│   └── auth/
│       └── login.test.ts
├── e2e/                  # End-to-end tests
│   └── auth/
│       └── user-flow.test.ts
└── fixtures/             # Test data and fixtures
    └── users.ts
```

### Test Guidelines

- **Test-First**: Tests written BEFORE implementation (Article III)
- **Real Services**: Integration tests use real DB/cache (Article IX)
- **Coverage**: Minimum 80% coverage
- **Naming**: `*.test.ts` for unit, `*.integration.test.ts` for integration

---

## Documentation Organization

### Documentation Structure

```
docs/
├── architecture/         # Architecture documentation
│   ├── c4-diagrams/
│   └── adr/              # Architecture Decision Records
├── api/                  # API documentation
│   ├── openapi.yaml
│   └── graphql.schema
├── guides/               # Developer guides
│   ├── getting-started.md
│   └── contributing.md
└── runbooks/             # Operational runbooks
    ├── deployment.md
    └── troubleshooting.md
```

---

## SDD Artifacts Organization

### Storage Directory

```
storage/
├── specs/                # Specifications
│   ├── auth-requirements.md
│   ├── auth-design.md
│   ├── auth-tasks.md
│   └── payment-requirements.md
├── changes/              # Delta specifications (brownfield)
│   ├── add-2fa.md
│   └── upgrade-jwt.md
├── features/             # Feature tracking
│   ├── auth.json
│   └── payment.json
└── validation/           # Validation reports
    ├── auth-validation-report.md
    └── payment-validation-report.md
```

---

## Naming Conventions

### File Naming

- **TypeScript**: `PascalCase.tsx` for components, `camelCase.ts` for utilities
- **React Components**: `PascalCase.tsx` (e.g., `LoginForm.tsx`)
- **Utilities**: `camelCase.ts` (e.g., `formatDate.ts`)
- **Tests**: `*.test.ts` or `*.spec.ts`
- **Constants**: `SCREAMING_SNAKE_CASE.ts` (e.g., `API_ENDPOINTS.ts`)

### Directory Naming

- **Features**: `kebab-case` (e.g., `user-management/`)
- **Components**: `kebab-case` or `PascalCase` (consistent within project)

### Variable Naming

- **Variables**: `camelCase`
- **Constants**: `SCREAMING_SNAKE_CASE`
- **Types/Interfaces**: `PascalCase`
- **Enums**: `PascalCase`

---

## Integration Patterns

### Library → Application Integration

```typescript
// ✅ CORRECT: Application imports from library
import { AuthService } from '@/lib/auth';

const authService = new AuthService(repository);
const result = await authService.login(credentials);
```

```typescript
// ❌ WRONG: Library imports from application
// Libraries must NOT depend on application code
import { AuthContext } from '@/app/contexts/auth'; // Violation!
```

### Service → Repository Pattern

```typescript
// Service layer (business logic)
export class AuthService {
  constructor(private repository: UserRepository) {}

  async login(credentials: LoginRequest): Promise<LoginResponse> {
    // Business logic here
    const user = await this.repository.findByEmail(credentials.email);
    // ...
  }
}

// Repository layer (data access)
export class UserRepository {
  constructor(private prisma: PrismaClient) {}

  async findByEmail(email: string): Promise<User | null> {
    return this.prisma.user.findUnique({ where: { email } });
  }
}
```

---

## Deployment Structure

### Deployment Units

**Projects** (independently deployable):

1. **OmniDrive CLI** - メインアプリケーション (Pythonパッケージ)
   - Typerベースの対話型CLI
   - ローカルまたはクラウドで実行
   - Docker経由でサンドボックス環境提供

> ⚠️ **Simplicity Gate (Article VII)**: Phase 1 MVPは1プロジェクトのみ。
> Phase 2以降で複数デプロイメントユニットを検討する場合、Phase -1 Gate承認が必要。

### Environment Structure

```
environments/
├── development/
│   └── .env.development
├── staging/
│   └── .env.staging
└── production/
    └── .env.production
```

---

## Multi-Language Support

### Language Policy

- **Primary Language**: English
- **Documentation**: English first (`.md`), then Japanese (`.ja.md`)
- **Code Comments**: English
- **UI Strings**: i18n framework

### i18n Organization

```
locales/
├── en/
│   ├── common.json
│   └── auth.json
└── ja/
    ├── common.json
    └── auth.json
```

---

## Version Control

### Branch Organization

- `main` - Production branch
- `develop` - Development branch
- `feature/*` - Feature branches
- `hotfix/*` - Hotfix branches
- `release/*` - Release branches

### Commit Message Convention

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types**: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

**Example**:

```
feat(auth): implement user login (REQ-AUTH-001)

Add login functionality with email and password authentication.
Session created with 24-hour expiry.

Closes REQ-AUTH-001
```

---

## Constitutional Compliance

This structure enforces:

- **Article I**: Library-first pattern in `lib/`
- **Article II**: CLI interfaces per library
- **Article III**: Test structure supports Test-First
- **Article VI**: Steering files maintain project memory

---

## Changelog

### Version 1.1 (Planned)

- [Future changes]

---

**Last Updated**: 2025-11-17
**Maintained By**: {{MAINTAINER}}
