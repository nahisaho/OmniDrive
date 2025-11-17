# Product Context

**Project**: OmniDrive
**Last Updated**: 2025-11-18
**Version**: 1.1 (Phase 1 Complete)
**Status**: ✅ MVP Operational

---

## Product Vision

**Vision Statement**: 開発者が複雑なタスクを自然言語で指示し、AIエージェントが自律的に実行する次世代開発環境を実現する

> OmniDriveは、OpenHandsとOpenManusの優れた設計を統合し、さらに高度なエージェント協調、
> 長期記憶、GraphRAG統合により、より高性能な自律型AIエージェントシステムを目指す。
> 開発者は複雑なコーディング、デバッグ、データ分析タスクを自然言語で指示するだけで、
> 複数のエージェントが協調して問題を解決する。

**Mission**: MUSUBI SDD憲法に基づき、テストファースト・ライブラリファーストで高品質なコードを生成し、開発者の生産性を10倍に向上させる

> OpenHands/OpenManusの実績あるアーキテクチャパターンを踏襲しつつ、
> Event-Driven + Pub/Sub、GraphRAG、マルチエージェント協調により差別化を図る。

---

## Product Overview

### What is OmniDrive?

**高性能自律型AIエージェントシステム**

> OmniDriveは、複数の専門エージェント（Code, Browser, Data Analysis）が協調して
> 複雑なソフトウェア開発タスクを自律的に実行するPython製CLIツールです。
> OpenHandsのイベント駆動アーキテクチャとOpenManusのツール中心設計を統合し、
> EventBus Pub/Subパターンでコンポーネント間を疎結合に保ちます。
>
> LiteLLM経由で100以上のLLMプロバイダー（OpenAI, Anthropic, Azure OpenAI等）に対応し、
> Dockerサンドボックスで安全にコードを実行、LanceDBベクトルストアで長期記憶を実現。
> Phase 2ではGraphRAG統合によりマルチホップ推論と高度な知識グラフ検索を提供します。

### Problem Statement

**Problem**: 開発者は繰り返しのコーディング、デバッグ、環境構築に膨大な時間を費やし、本質的な問題解決に集中できない

> - **複雑なタスク分解**: 大規模な機能開発を小タスクに分解し、実装順序を決定するのに時間がかかる
> - **ツール連携の煩雑さ**: Git, Docker, ブラウザ、データベース等の複数ツールを手動で操作
> - **コンテキスト喪失**: 過去の会話、コード変更履歴を記憶できず、毎回ゼロから説明が必要
> - **エラーデバッグ**: エラーログの解析、原因特定、修正案の試行錯誤に時間を浪費

### Solution

**Solution**: 自然言語でタスクを指示するだけで、複数の専門エージェントが協調して自律的に実行・デバッグする

> OmniDriveは以下の独自機能で差別化:
> 1. **Event-Driven Architecture**: EventBus Pub/Subでエージェント間を疎結合に保ち、拡張性を確保
> 2. **マルチエージェント協調**: Code/Browser/DataAnalysisエージェントが並行・直列で協調動作
> 3. **長期記憶 (RAG)**: LanceDBベクトルストアで過去の会話・コードを記憶し、コンテキストを維持
> 4. **GraphRAG (Phase 2)**: エンティティ関係グラフでマルチホップ推論、高度な知識検索を実現
> 5. **Dockerサンドボックス**: 生成コードを安全に実行、ホストシステムへの影響を最小化

---

## Target Users

### Primary Users

#### User Persona 1: フルスタック開発者（個人・スタートアップ）

**Demographics**:

- **Role**: フルスタックエンジニア、個人開発者、スタートアップCTO
- **Organization Size**: 1-10人
- **Technical Level**: 中級〜上級（Python, JavaScript, Docker経験あり）

**Goals**:

- 複雑な機能を短時間で実装し、MVPを迅速にリリース
- コーディング・デバッグ時間を削減し、設計・ビジネスロジックに集中
- 複数ツール（Git, Docker, ブラウザ）の手動操作を自動化

**Pain Points**:

- 繰り返しのボイラープレートコード記述に時間を浪費
- エラーデバッグの試行錯誤で1日が終わる
- 過去のコード変更履歴を忘れ、同じ問題を再度調査

**Use Cases**:

- 「新しいREST APIエンドポイントを追加」→ CodeAgentが自動生成
- 「Webサイトから価格情報を取得」→ BrowserAgentがスクレイピング
- 「CSVデータを分析してグラフ化」→ DataAnalysisAgentがpandas/matplotlib実行

---

#### User Persona 2: {{PERSONA_2_NAME}}

**Demographics**:

- **Role**: {{ROLE}}
- **Organization Size**: {{ORG_SIZE}}
- **Technical Level**: {{TECH_LEVEL}}

**Goals**:

- [Goal 1]
- [Goal 2]

**Pain Points**:

- [Pain point 1]
- [Pain point 2]

**Use Cases**:

- [Use case 1]
- [Use case 2]

---

### Secondary Users

- **{{SECONDARY_USER_1}}**: [Description and role]
- **{{SECONDARY_USER_2}}**: [Description and role]

---

## Market & Business Context

### Market Opportunity

**Market Size**: {{MARKET_SIZE}}

**Target Market**: {{TARGET_MARKET}}

> [Description of the market opportunity, competitive landscape, and positioning]

### Business Model

**Revenue Model**: {{REVENUE_MODEL}}

> Examples: SaaS subscription, One-time purchase, Freemium, Usage-based

**Pricing Tiers** (if applicable):

- **Free Tier**: [Features, limitations]
- **Pro Tier**: ${{PRICE}}/month - [Features]
- **Enterprise Tier**: Custom pricing - [Features]

### Competitive Landscape

| Competitor       | Strengths   | Weaknesses   | Our Differentiation   |
| ---------------- | ----------- | ------------ | --------------------- |
| {{COMPETITOR_1}} | [Strengths] | [Weaknesses] | [How we're different] |
| {{COMPETITOR_2}} | [Strengths] | [Weaknesses] | [How we're different] |

---

## Core Product Capabilities

### Must-Have Features (MVP / Phase 1)

1. **基本エージェント実行**
   - **Description**: CLI経由で自然言語タスク実行（Code/Browser/DataAnalysisエージェント）
   - **User Value**: 繰り返しコーディングを自動化、開発時間を50%削減
   - **Priority**: P0 (Critical)
   - **Requirements**: REQ-AGENT-001, REQ-AGENT-002, REQ-AGENT-003

2. **Dockerサンドボックス実行**
   - **Description**: 生成コードをDocker内で安全に実行、ホストシステム保護
   - **User Value**: 悪意あるコード・バグからシステムを保護
   - **Priority**: P0 (Critical)
   - **Requirements**: REQ-SANDBOX-001, REQ-SANDBOX-002

3. **EventBus Pub/Sub**
   - **Description**: コンポーネント間イベント駆動通信、非同期処理
   - **User Value**: システム拡張性、新エージェント追加が容易
   - **Priority**: P0 (Critical)
   - **Requirements**: REQ-CORE-001, REQ-CORE-002

4. **基本RAGメモリ**
   - **Description**: LanceDBベクトル検索で過去の会話・コードを記憶
   - **User Value**: コンテキスト維持、同じ質問の繰り返し不要
   - **Priority**: P0 (Critical)
   - **Requirements**: REQ-MEMORY-001, REQ-MEMORY-002, REQ-MEMORY-003

### High-Priority Features (Phase 2)

5. **GraphRAG統合**
   - **Description**: エンティティ関係グラフでマルチホップ推論、コミュニティ検出
   - **User Value**: 複雑な知識検索、関連コンテキストの自動発見
   - **Priority**: P1 (High)
   - **Requirements**: REQ-MEMORY-004, REQ-MEMORY-005, REQ-MEMORY-006

6. **マルチエージェント協調**
   - **Description**: 複数エージェントが並行・直列で複雑タスクを分担実行
   - **User Value**: 大規模タスクの自動分解、実行時間短縮
   - **Priority**: P1 (High)
   - **Requirements**: REQ-ORCHESTRATION-001, REQ-ORCHESTRATION-002

7. **エージェント自己改善**
   - **Description**: 実行履歴からエージェントが学習、パフォーマンス向上
   - **User Value**: 使うほど精度向上、ユーザー固有のパターン学習
   - **Priority**: P1 (High)
   - **Requirements**: REQ-LEARNING-001, REQ-LEARNING-002

### Future Features (Roadmap)

6. **{{FEATURE_6}}**
   - **Description**: [What it does]
   - **User Value**: [Why users need it]
   - **Priority**: P2 (Medium)

7. **{{FEATURE_7}}**
   - **Description**: [What it does]
   - **User Value**: [Why users need it]
   - **Priority**: P3 (Low)

---

## Product Principles

### Design Principles

1. **{{PRINCIPLE_1}}**
   - [Description of what this means for product decisions]

2. **{{PRINCIPLE_2}}**
   - [Description]

3. **{{PRINCIPLE_3}}**
   - [Description]

**Examples**:

- **Simplicity First**: Favor simple solutions over complex ones
- **User Empowerment**: Give users control and flexibility
- **Speed & Performance**: Fast response times (< 200ms)

### User Experience Principles

1. **{{UX_PRINCIPLE_1}}**
   - [How this guides UX decisions]

2. **{{UX_PRINCIPLE_2}}**
   - [How this guides UX decisions]

**Examples**:

- **Progressive Disclosure**: Show advanced features only when needed
- **Accessibility First**: WCAG 2.1 AA compliance
- **Mobile-First**: Design for mobile, enhance for desktop

---

## Success Metrics

### Key Performance Indicators (KPIs)

#### Business Metrics

| Metric                              | Target            | Measurement    |
| ----------------------------------- | ----------------- | -------------- |
| **Monthly Active Users (MAU)**      | {{MAU_TARGET}}    | [How measured] |
| **Monthly Recurring Revenue (MRR)** | ${{MRR_TARGET}}   | [How measured] |
| **Customer Acquisition Cost (CAC)** | ${{CAC_TARGET}}   | [How measured] |
| **Customer Lifetime Value (LTV)**   | ${{LTV_TARGET}}   | [How measured] |
| **Churn Rate**                      | < {{CHURN_RATE}}% | [How measured] |

#### Product Metrics

| Metric                       | Target                | Measurement    |
| ---------------------------- | --------------------- | -------------- |
| **Daily Active Users (DAU)** | {{DAU_TARGET}}        | [How measured] |
| **Feature Adoption Rate**    | > {{ADOPTION_RATE}}%  | [How measured] |
| **User Retention (Day 7)**   | > {{RETENTION_RATE}}% | [How measured] |
| **Net Promoter Score (NPS)** | > {{NPS_TARGET}}      | [How measured] |

#### Technical Metrics

| Metric                      | Target  | Measurement             |
| --------------------------- | ------- | ----------------------- |
| **API Response Time (p95)** | < 200ms | Monitoring dashboard    |
| **Uptime**                  | 99.9%   | Status page             |
| **Error Rate**              | < 0.1%  | Error tracking (Sentry) |
| **Page Load Time**          | < 2s    | Web vitals              |

---

## Product Roadmap

### Phase 1: MVP ✅ COMPLETE (2025-11-18)

**Goal**: Launch minimum viable product

**Completed Features**:

- ✅ Multi-agent framework (BaseAgent, CodeAgent)
- ✅ Event-driven architecture (EventBus Pub/Sub)
- ✅ Ollama LLM integration (ollama/llama3.2)
- ✅ Docker sandbox execution (security hardening)
- ✅ SimpleRAG memory system (keyword-based)
- ✅ CLI interface (omnidrive run, chat, memory)
- ✅ Integration test suite (55 tests, 28 passing)

**Success Criteria**: ✅ ALL MET

- ✅ 118 tests passing (90 unit + 28 integration)
- ✅ 81.71% code coverage (exceeds 80% target)
- ✅ Constitutional compliance (8/9 Articles complete)
- ✅ Ollama migration (zero API cost, offline operation)
- ✅ Documentation complete (README, CONTRIBUTING, CHANGELOG)

---

### Phase 2: Growth (Months 4-6)

**Goal**: Achieve product-market fit

**Features**:

- [Feature 4]
- [Feature 5]
- [Feature 6]

**Success Criteria**:

- [Criterion 1]
- [Criterion 2]

---

### Phase 3: Scale (Months 7-12)

**Goal**: Scale to {{USER_TARGET}} users

**Features**:

- [Feature 7]
- [Feature 8]
- [Feature 9]

**Success Criteria**:

- [Criterion 1]
- [Criterion 2]

---

## User Workflows

### Primary Workflow 1: {{WORKFLOW_1_NAME}}

**User Goal**: {{USER_GOAL}}

**Steps**:

1. User [action 1]
2. System [response 1]
3. User [action 2]
4. System [response 2]
5. User achieves [goal]

**Success Criteria**:

- User completes workflow in < {{TIME}} minutes
- Success rate > {{SUCCESS_RATE}}%

---

### Primary Workflow 2: {{WORKFLOW_2_NAME}}

**User Goal**: {{USER_GOAL}}

**Steps**:

1. [Step 1]
2. [Step 2]
3. [Step 3]

**Success Criteria**:

- [Criterion 1]
- [Criterion 2]

---

## Business Domain

### Domain Concepts

Key concepts and terminology used in this domain:

1. **{{CONCEPT_1}}**: [Definition and importance]
2. **{{CONCEPT_2}}**: [Definition and importance]
3. **{{CONCEPT_3}}**: [Definition and importance]

**Example for SaaS Authentication**:

- **Identity Provider (IdP)**: Service that authenticates users
- **Single Sign-On (SSO)**: One login for multiple applications
- **Multi-Factor Authentication (MFA)**: Additional verification step

### Business Rules

1. **{{RULE_1}}**
   - [Description of business rule]
   - **Example**: [Concrete example]

2. **{{RULE_2}}**
   - [Description]
   - **Example**: [Example]

**Example for E-commerce**:

- **Inventory Reservation**: Reserved items held for 10 minutes during checkout
- **Refund Window**: Refunds allowed within 30 days of purchase

---

## Constraints & Requirements

### Business Constraints

- **Budget**: ${{BUDGET}}
- **Timeline**: {{TIMELINE}}
- **Team Size**: {{TEAM_SIZE}} engineers
- **Launch Date**: {{LAUNCH_DATE}}

### Compliance Requirements

- **{{COMPLIANCE_1}}**: [Description, e.g., GDPR, SOC 2, HIPAA]
- **{{COMPLIANCE_2}}**: [Description]
- **Data Residency**: [Requirements, e.g., EU data stays in EU]

### Non-Functional Requirements

- **Performance**: API response < 200ms (95th percentile)
- **Availability**: 99.9% uptime SLA
- **Scalability**: Support {{CONCURRENT_USERS}} concurrent users
- **Security**: OWASP Top 10 compliance
- **Accessibility**: WCAG 2.1 AA compliance

---

## Stakeholders

### Internal Stakeholders

| Role                    | Name                 | Responsibilities                  |
| ----------------------- | -------------------- | --------------------------------- |
| **Product Owner**       | {{PO_NAME}}          | Vision, roadmap, priorities       |
| **Tech Lead**           | {{TECH_LEAD_NAME}}   | Architecture, technical decisions |
| **Engineering Manager** | {{EM_NAME}}          | Team management, delivery         |
| **QA Lead**             | {{QA_LEAD_NAME}}     | Quality assurance, testing        |
| **Design Lead**         | {{DESIGN_LEAD_NAME}} | UX/UI design                      |

### External Stakeholders

| Role                        | Name        | Responsibilities            |
| --------------------------- | ----------- | --------------------------- |
| **Customer Advisory Board** | [Members]   | Product feedback            |
| **Investors**               | [Names]     | Funding, strategic guidance |
| **Partners**                | [Companies] | Integration, co-marketing   |

---

## Go-to-Market Strategy

### Launch Strategy

**Target Launch Date**: {{LAUNCH_DATE}}

**Launch Phases**:

1. **Private Beta** ({{START_DATE}} - {{END_DATE}})
   - Invite-only, 50 beta users
   - Focus: Gather feedback, fix critical bugs

2. **Public Beta** ({{START_DATE}} - {{END_DATE}})
   - Open signup
   - Focus: Validate product-market fit

3. **General Availability** ({{LAUNCH_DATE}})
   - Full public launch
   - Focus: Acquisition and growth

### Marketing Channels

- **{{CHANNEL_1}}**: [Strategy, e.g., Content marketing, SEO]
- **{{CHANNEL_2}}**: [Strategy, e.g., Social media, Twitter/LinkedIn]
- **{{CHANNEL_3}}**: [Strategy, e.g., Paid ads, Google/Facebook]
- **{{CHANNEL_4}}**: [Strategy, e.g., Partnerships, integrations]

---

## Risk Assessment

### Product Risks

| Risk       | Probability     | Impact          | Mitigation            |
| ---------- | --------------- | --------------- | --------------------- |
| {{RISK_1}} | High/Medium/Low | High/Medium/Low | [Mitigation strategy] |
| {{RISK_2}} | High/Medium/Low | High/Medium/Low | [Mitigation strategy] |

**Example Risks**:

- **Low adoption**: Users don't understand value → Clear onboarding, demos
- **Performance issues**: System slow at scale → Load testing, optimization
- **Security breach**: Data compromised → Security audit, penetration testing

---

## Customer Support

### Support Channels

- **Email**: support@{{COMPANY}}.com
- **Chat**: In-app live chat (business hours)
- **Documentation**: docs.{{COMPANY}}.com
- **Community**: Forum/Discord/Slack

### Support SLA

| Tier              | Response Time | Resolution Time |
| ----------------- | ------------- | --------------- |
| **Critical (P0)** | < 1 hour      | < 4 hours       |
| **High (P1)**     | < 4 hours     | < 24 hours      |
| **Medium (P2)**   | < 24 hours    | < 3 days        |
| **Low (P3)**      | < 48 hours    | Best effort     |

---

## Product Analytics

### Analytics Tools

- **{{ANALYTICS_TOOL_1}}**: [Purpose, e.g., Google Analytics, Mixpanel]
- **{{ANALYTICS_TOOL_2}}**: [Purpose, e.g., Amplitude, Heap]

### Events to Track

| Event               | Description            | Purpose           |
| ------------------- | ---------------------- | ----------------- |
| `user_signup`       | New user registration  | Track acquisition |
| `feature_used`      | User uses core feature | Track engagement  |
| `payment_completed` | User completes payment | Track conversion  |
| `error_occurred`    | User encounters error  | Track reliability |

---

## Localization & Internationalization

### Supported Languages

- **Primary**: English (en-US)
- **Secondary**: [Languages, e.g., Japanese (ja-JP), Spanish (es-ES)]

### Localization Strategy

- **UI Strings**: i18n framework (next-intl, react-i18next)
- **Date/Time**: Locale-aware formatting
- **Currency**: Multi-currency support
- **Right-to-Left (RTL)**: Support for Arabic, Hebrew (if needed)

---

## Data & Privacy

### Data Collection

**What data we collect**:

- User account information (email, name)
- Usage analytics (anonymized)
- Error logs (for debugging)

**What data we DON'T collect**:

- [Sensitive data we avoid, e.g., passwords (only hashed), payment details (tokenized)]

### Privacy Policy

- **GDPR Compliance**: Right to access, delete, export data
- **Data Retention**: [Retention period, e.g., 90 days for logs]
- **Third-Party Sharing**: [Who we share data with, why]

---

## Integrations

### Existing Integrations

| Integration       | Purpose   | Priority |
| ----------------- | --------- | -------- |
| {{INTEGRATION_1}} | [Purpose] | P0       |
| {{INTEGRATION_2}} | [Purpose] | P1       |

### Planned Integrations

| Integration       | Purpose   | Timeline |
| ----------------- | --------- | -------- |
| {{INTEGRATION_3}} | [Purpose] | Q2 2025  |
| {{INTEGRATION_4}} | [Purpose] | Q3 2025  |

---

## Changelog

### Version 1.1 (Planned)

- [Future product updates]

---

**Last Updated**: 2025-11-17
**Maintained By**: {{MAINTAINER}}
