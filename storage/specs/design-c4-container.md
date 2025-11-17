# OmniDrive - C4 コンテナ図

**プロジェクト:** OmniDrive  
**作成日:** 2025-11-17  
**C4レベル:** Level 2 - Container  
**ステータス:** Draft

---

## 目的

OmniDriveシステム内の主要なコンテナ（アプリケーション、データストア、実行環境）とそれらの関係を可視化する。

---

## C4 コンテナ図

```mermaid
C4Container
    title OmniDrive - Container Diagram

    Person(developer, "開発者", "CLI経由でタスクを指示")
    
    System_Boundary(omnidrive, "OmniDrive System") {
        Container(cli, "CLI Interface", "Python/Typer", "コマンドラインインターフェース<br/>タスク受付とステータス表示")
        
        Container(core, "Core System", "Python", "EventBus、AgentOrchestrator<br/>StateTracker、MemorySystem")
        
        Container(agents, "Agent Pool", "Python", "CodeAgent、BrowserAgent<br/>DataAnalysisAgent等")
        
        Container(tools, "Tool Registry", "Python", "ツール管理とMCP統合<br/>動的ツール追加・検索")
        
        Container(runtime, "Runtime Manager", "Python/Docker", "サンドボックス実行環境<br/>Docker/Localランタイム")
        
        ContainerDb(state_db, "State Store", "SQLite/PostgreSQL", "エージェント状態<br/>タスク履歴、設定")
        
        ContainerDb(vector_db, "Vector Store", "LanceDB", "エンベディング保存<br/>RAG用ベクトル検索")
        
        Container(security, "Security Analyzer", "Python", "コード検査<br/>セキュリティチェック")
    }
    
    System_Ext(llm, "LLMプロバイダー", "OpenAI, Anthropic等")
    System_Ext(docker_registry, "Dockerレジストリ", "コンテナイメージ")
    System_Ext(mcp_servers, "MCPサーバー", "外部ツール")
    
    Rel(developer, cli, "タスク指示", "CLI")
    
    Rel(cli, core, "タスク送信", "EventBus")
    Rel(core, agents, "エージェント起動", "EventBus")
    Rel(agents, tools, "ツール実行", "Registry API")
    Rel(agents, llm, "推論依頼", "LiteLLM")
    
    Rel(core, state_db, "状態保存・取得", "SQLAlchemy")
    Rel(core, vector_db, "エンベディング保存・検索", "SDK")
    
    Rel(tools, runtime, "コード実行", "Runtime API")
    Rel(tools, mcp_servers, "外部ツール呼び出し", "MCP")
    
    Rel(runtime, docker_registry, "イメージ取得", "Docker API")
    Rel(runtime, security, "コード検査", "API")
    
    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="2")
```

---

## コンテナ一覧

### 1. CLI Interface

**技術スタック:**
- Python 3.12+
- Typer 0.16+（CLIフレームワーク）
- Rich（リッチな出力）

**責務:**
- ユーザーからのコマンド受付
- タスクのパース・検証
- Core Systemへのリクエスト送信
- 実行ステータスの表示
- エラーハンドリングと通知

**公開インターフェース:**
```bash
# コマンド
omnidrive init --workspace <path>
omnidrive run "<task>"
omnidrive agent list
omnidrive status [task-id]
omnidrive config set <key> <value>
```

**設定:**
- `~/.omnidrive/config.toml`（グローバル設定）
- `<workspace>/.omnidrive/config.toml`（ワークスペース設定）

**依存関係:**
- Core System（イベント送信）
- State Store（設定読み込み）

**Constitutional Compliance:**
- ✅ 第2条（CLI Interface Mandate）準拠

---

### 2. Core System

**技術スタック:**
- Python 3.12+
- asyncio（非同期処理）
- Pydantic 2.10+（データ検証）

**サブコンポーネント:**

#### EventBus
```python
class EventBus:
    """中央イベントハブ（Pub/Sub）"""
    async def publish(event: Event) -> None
    async def subscribe(event_type: str, handler: Callable) -> None
    async def unsubscribe(subscription_id: str) -> None
```

**役割:**
- すべてのコンポーネント間通信
- イベントログ記録
- イベントリプレイ（デバッグ用）

#### AgentOrchestrator
```python
class AgentOrchestrator:
    """エージェントのライフサイクル管理"""
    async def create_agent(agent_type: str) -> AgentId
    async def assign_task(agent_id: AgentId, task: Task) -> None
    async def coordinate(agents: List[Agent]) -> None
```

**役割:**
- エージェントの起動・停止
- タスクの分割と割り当て
- マルチエージェント協調

#### StateTracker
```python
class StateTracker:
    """統一状態管理"""
    async def save_state(agent_id: AgentId, state: State) -> None
    async def load_state(agent_id: AgentId) -> State
    async def get_history(task_id: TaskId) -> List[Event]
```

**役割:**
- エージェント状態の永続化
- タスク履歴の管理
- スナップショット作成

#### MemorySystem
```python
class MemorySystem:
    """短期・長期記憶管理"""
    async def store_short_term(context: Context) -> None
    async def store_long_term(embedding: Embedding) -> None
    async def recall(query: str) -> List[Context]
```

**役割:**
- 短期記憶（直近100メッセージ）
- 長期記憶（RAG）
- Condenser（コンテキスト圧縮）

**依存関係:**
- State Store（永続化）
- Vector Store（RAG）
- Event Bus（通信）

**要件対応:**
- REQ-CORE-001（EventBus）
- REQ-CORE-003（AgentOrchestrator）
- REQ-CORE-004（StateTracker）
- REQ-CORE-005（MemorySystem）

---

### 3. Agent Pool

**技術スタック:**
- Python 3.12+
- LiteLLM 1.77+（LLM統合）
- 各種ツール統合ライブラリ

**エージェント種類:**

#### BaseAgent（抽象基底クラス）
```python
class BaseAgent(ABC):
    """すべてのエージェントの基底クラス"""
    @abstractmethod
    async def observe(observation: Observation) -> None
    
    @abstractmethod
    async def decide(state: State) -> Action
    
    @abstractmethod
    async def execute(action: Action) -> Observation
```

#### CodeAgent
**役割:**
- コード生成・編集
- リファクタリング
- テストコード作成
- コードレビュー

**使用ツール:**
- StrReplaceEditor
- PythonExecute
- GitTools

#### BrowserAgent
**役割:**
- Web情報収集
- ブラウザ自動化
- スクレイピング

**使用ツール:**
- BrowserUseTool（Playwright統合）
- Crawl4AI

#### DataAnalysisAgent
**役割:**
- データ分析
- グラフ生成
- 統計処理

**使用ツール:**
- PythonExecute（pandas, matplotlib）
- JupyterTool

**依存関係:**
- Core System（EventBus経由）
- Tool Registry（ツール取得）
- LLMプロバイダー（推論）

**要件対応:**
- REQ-AGENT-001（BaseAgent）
- REQ-AGENT-002（CodeAgent）
- REQ-AGENT-003（BrowserAgent）
- REQ-AGENT-004（DataAnalysisAgent）

---

### 4. Tool Registry

**技術スタック:**
- Python 3.12+
- MCP Python SDK 1.5.0+
- Pydantic（ツールスキーマ）

**責務:**
- ツールの登録・検索・削除
- MCPサーバー接続管理
- ツールメタデータ管理
- ツール実行プロキシ

**アーキテクチャ:**
```python
class ToolRegistry:
    """ツール管理"""
    def register(tool: Tool) -> ToolId
    def find(name: str) -> Optional[Tool]
    def list_tools(category: str = None) -> List[Tool]
    async def execute(tool_id: ToolId, params: Dict) -> Any
    
class MCPClient:
    """MCP統合"""
    async def connect(server_config: MCPServerConfig) -> None
    async def disconnect(server_id: str) -> None
    async def list_tools() -> List[MCPTool]
    async def call_tool(name: str, params: Dict) -> Any
```

**ツールカテゴリ:**
- Code: コード実行・編集
- Browser: ブラウザ操作
- File: ファイル操作
- VCS: バージョン管理
- MCP: 外部MCPツール
- System: システム操作

**依存関係:**
- Runtime Manager（コード実行）
- MCP Servers（外部ツール）

**要件対応:**
- REQ-CORE-002（ToolRegistry）
- REQ-TOOL-001（MCP統合）
- REQ-TOOL-002（動的ツール追加）

---

### 5. Runtime Manager

**技術スタック:**
- Python 3.12+
- Docker SDK 7.1+
- subprocess（Local Runtime）

**責務:**
- サンドボックス環境の作成・管理
- コード実行
- リソース制限
- ネットワーク分離

**Runtime種類:**

#### DockerRuntime（デフォルト）
```python
class DockerRuntime:
    """Dockerベースの実行環境"""
    async def create_container(image: str, config: Config) -> ContainerId
    async def execute(container_id: ContainerId, code: str) -> Result
    async def destroy(container_id: ContainerId) -> None
```

**特徴:**
- 完全なサンドボックス分離
- カスタムイメージサポート
- リソース制限（CPU, メモリ）
- ネットワーク制御

#### LocalRuntime（開発用）
```python
class LocalRuntime:
    """ローカルプロセス実行"""
    async def execute(code: str, env: Dict) -> Result
```

**特徴:**
- 高速実行
- デバッグ容易
- 本番環境非推奨

**セキュリティ:**
- ファイルシステムアクセス制限
- ネットワークアクセス制限
- タイムアウト設定
- リソース制限

**依存関係:**
- Docker Registry（イメージ取得）
- Security Analyzer（コード検査）

**要件対応:**
- REQ-RUNTIME-001（サンドボックス実行環境）
- REQ-RUNTIME-002（Docker Runtime）
- REQ-RUNTIME-003（Local Runtime）

---

### 6. State Store

**技術スタック:**
- SQLite（デフォルト、開発用）
- PostgreSQL（本番用、オプション）
- SQLAlchemy 2.0+（ORM）
- Alembic（マイグレーション）

**データモデル:**

#### Tasks
```sql
CREATE TABLE tasks (
    id UUID PRIMARY KEY,
    description TEXT NOT NULL,
    status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    result JSON
);
```

#### AgentStates
```sql
CREATE TABLE agent_states (
    id UUID PRIMARY KEY,
    agent_id UUID NOT NULL,
    task_id UUID REFERENCES tasks(id),
    state JSON NOT NULL,
    timestamp TIMESTAMP NOT NULL
);
```

#### Events
```sql
CREATE TABLE events (
    id BIGSERIAL PRIMARY KEY,
    task_id UUID REFERENCES tasks(id),
    event_type VARCHAR(50) NOT NULL,
    payload JSON NOT NULL,
    timestamp TIMESTAMP NOT NULL
);
```

#### Configurations
```sql
CREATE TABLE configurations (
    key VARCHAR(100) PRIMARY KEY,
    value JSON NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

**インデックス:**
- `tasks(status, created_at)`
- `events(task_id, timestamp)`
- `agent_states(agent_id, timestamp)`

**バックアップ:**
- 定期スナップショット
- イベントソーシング（リプレイ可能）

---

### 7. Vector Store

**技術スタック:**
- LanceDB 0.17+（デフォルト）
- OpenAI Embeddings（ada-002）

**データモデル:**

#### Documents
```python
@dataclass
class Document:
    id: str
    content: str
    embedding: List[float]  # 1536次元（ada-002）
    metadata: Dict[str, Any]
    timestamp: datetime
```

**用途:**
- タスク履歴の保存
- コードスニペットの保存
- ドキュメントの保存
- RAG検索

**検索モード:**
- ベクトル類似度検索
- メタデータフィルタリング
- ハイブリッド検索

**パフォーマンス:**
- 検索時間 <100ms（10万ドキュメント）
- インデックス更新 <1秒

---

### 8. Security Analyzer

**技術スタック:**
- Python 3.12+
- Bandit（Pythonセキュリティ）
- Semgrep（汎用静的解析）

**責務:**
- コード静的解析
- 脆弱性検出
- 危険なパターン検出
- サニタイゼーション

**検査項目:**
- SQLインジェクション
- コマンドインジェクション
- パストラバーサル
- 機密情報漏洩
- 危険なライブラリ使用

**動作モード:**
- Block: 危険なコードを実行拒否
- Warn: 警告のみ
- Audit: ログ記録のみ

**要件対応:**
- REQ-SEC-001（セキュリティアナライザー）

---

## コンテナ間通信

### 同期通信

| From | To | プロトコル | 用途 |
|------|-----|----------|------|
| CLI | Core | EventBus | タスク送信 |
| Core | State Store | SQL | 状態保存・取得 |
| Core | Vector Store | SDK | エンベディング操作 |
| Tools | Runtime | API | コード実行 |
| Runtime | Security | API | コード検査 |

### 非同期通信（EventBus）

| Publisher | Subscriber | Event Type | 用途 |
|-----------|-----------|-----------|------|
| Core | Agents | TaskAssigned | タスク割り当て |
| Agents | Core | ActionCompleted | アクション完了 |
| Agents | Tools | ToolExecutionRequest | ツール実行依頼 |
| Tools | Agents | ToolExecutionResult | ツール実行結果 |

---

## デプロイメント構成

### 開発環境

```
┌─────────────────────────────────────┐
│  ローカルマシン                      │
│  ┌───────────────────────────────┐  │
│  │  すべてのコンテナ              │  │
│  │  - CLI（Python）              │  │
│  │  - Core（Python）             │  │
│  │  - Agents（Python）           │  │
│  │  - Tools（Python）            │  │
│  │  - Runtime（Docker-in-Docker）│  │
│  │  - State Store（SQLite）      │  │
│  │  - Vector Store（LanceDB）    │  │
│  └───────────────────────────────┘  │
└─────────────────────────────────────┘
```

### 本番環境（将来）

```
┌─────────────────────────────────────┐
│  Kubernetesクラスター                │
│  ┌───────────┐  ┌───────────┐      │
│  │ Core Pod  │  │ Agent Pod │ ×N   │
│  └───────────┘  └───────────┘      │
│  ┌───────────┐  ┌───────────┐      │
│  │ Tools Pod │  │Runtime Pod│ ×N   │
│  └───────────┘  └───────────┘      │
└─────────────────────────────────────┘
         ↓              ↓
┌─────────────┐  ┌─────────────┐
│ PostgreSQL  │  │  LanceDB    │
│  (RDS)      │  │  (Cloud)    │
└─────────────┘  └─────────────┘
```

---

## スケーラビリティ

### 垂直スケーリング

| コンテナ | リソース要件（最小） | リソース要件（推奨） |
|---------|-------------------|-------------------|
| CLI | 100MB RAM | 256MB RAM |
| Core | 512MB RAM | 2GB RAM |
| Agents | 256MB RAM/agent | 1GB RAM/agent |
| Tools | 256MB RAM | 512MB RAM |
| Runtime | 1GB RAM/container | 2GB RAM/container |
| State Store | 256MB RAM | 1GB RAM |
| Vector Store | 512MB RAM | 2GB RAM |

### 水平スケーリング

**Phase 1（MVP）:**
- すべてシングルインスタンス
- ローカル実行

**Phase 2（Enhanced）:**
- Agent Pool: 複数インスタンス
- Runtime: プールマネージャー

**Phase 3（Advanced）:**
- すべてのコンテナがスケーラブル
- Kubernetes対応

---

## パフォーマンス目標

### レイテンシ

| 操作 | 目標 | 測定方法 |
|------|------|---------|
| CLI起動 | <500ms | `time omnidrive --help` |
| タスク受付 | <100ms | EventBus publish時間 |
| エージェント起動 | <1秒 | AgentOrchestrator.create_agent() |
| ツール実行 | <5秒 | ToolRegistry.execute() |
| Vector検索 | <100ms | VectorStore.search() |
| 状態保存 | <50ms | StateTracker.save_state() |

### スループット

| 操作 | 目標 | 測定方法 |
|------|------|---------|
| 同時タスク | ≥10 | 並列タスク実行 |
| イベント処理 | ≥1000/秒 | EventBus throughput |
| Vector検索 | ≥100 QPS | LanceDB benchmark |

---

## Constitutional Compliance

本設計は以下のMUSUBI SDD憲法に準拠：

- ✅ **第1条（ライブラリファースト）**: 各コンテナは独立ライブラリとして実装
- ✅ **第2条（CLI Interface）**: CLI Interfaceコンテナを提供
- ✅ **第6条（プロジェクトメモリ）**: `steering/structure.md`に構造定義
- ✅ **第7条（簡潔性ゲート）**: 8コンテナ（3プロジェクト換算で許容範囲）
- ✅ **第8条（反抽象化）**: 既存ツール（LiteLLM, LanceDB等）を直接使用

---

## 変更履歴

| バージョン | 日付 | 変更内容 | 著者 |
|-----------|------|----------|------|
| 1.0 | 2025-11-17 | 初版作成 | GitHub Copilot |

---

**次のステップ:** C4コンポーネント図作成（`design-c4-component.md`）
