# OmniDrive - C4 コンポーネント図

**プロジェクト:** OmniDrive  
**作成日:** 2025-11-17  
**C4レベル:** Level 3 - Component  
**ステータス:** Draft

---

## 目的

Core Systemコンテナ内の主要コンポーネントの詳細構造と、Agent PoolおよびTool Registryの内部構造を可視化する。

---

## 1. Core System コンポーネント図

```mermaid
C4Component
    title Core System - Component Diagram

    Container_Boundary(core, "Core System") {
        Component(eventbus, "EventBus", "Python/asyncio", "Pub/Subイベント配信<br/>イベントログ記録")
        
        Component(orchestrator, "AgentOrchestrator", "Python", "エージェントライフサイクル管理<br/>タスク分割・割り当て")
        
        Component(state_tracker, "StateTracker", "Python/SQLAlchemy", "状態永続化<br/>履歴管理")
        
        Component(memory, "MemorySystem", "Python", "短期・長期記憶<br/>RAG検索")
        
        Component(condenser, "Condenser", "Python", "コンテキスト圧縮<br/>トークン最適化")
        
        Component(task_queue, "TaskQueue", "Python/asyncio", "タスクキュー管理<br/>優先度制御")
        
        Component(llm_adapter, "LLMAdapter", "Python/LiteLLM", "LLM統合<br/>プロバイダー抽象化")
    }
    
    ContainerDb(state_db, "State Store", "SQLite/PostgreSQL")
    ContainerDb(vector_db, "Vector Store", "LanceDB")
    System_Ext(llm, "LLMプロバイダー")
    Container(agents, "Agent Pool", "Python")
    
    Rel(orchestrator, eventbus, "イベント発行", "publish()")
    Rel(eventbus, agents, "イベント配信", "subscribe()")
    
    Rel(orchestrator, task_queue, "タスク追加", "enqueue()")
    Rel(orchestrator, state_tracker, "状態保存", "save_state()")
    
    Rel(state_tracker, state_db, "SQL操作", "SQLAlchemy")
    
    Rel(memory, vector_db, "ベクトル検索", "SDK")
    Rel(memory, condenser, "圧縮依頼", "compress()")
    
    Rel(agents, llm_adapter, "LLM呼び出し", "completion()")
    Rel(llm_adapter, llm, "API呼び出し", "HTTPS")
    
    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
```

### 1.1 EventBus

**クラス構造:**
```python
@dataclass
class Event:
    """イベント基底クラス"""
    id: str
    timestamp: datetime
    type: str
    source: str
    payload: Dict[str, Any]

class ActionEvent(Event):
    """エージェントアクションイベント"""
    agent_id: str
    action_type: str
    parameters: Dict[str, Any]

class ObservationEvent(Event):
    """観察結果イベント"""
    agent_id: str
    observation_type: str
    result: Any

class EventBus:
    """イベントバス実装"""
    
    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}
        self._event_log: List[Event] = []
        self._lock = asyncio.Lock()
    
    async def publish(self, event: Event) -> None:
        """イベント発行"""
        async with self._lock:
            self._event_log.append(event)
            
        handlers = self._subscribers.get(event.type, [])
        await asyncio.gather(*[h(event) for h in handlers])
    
    async def subscribe(
        self, 
        event_type: str, 
        handler: Callable[[Event], Awaitable[None]]
    ) -> str:
        """イベント購読"""
        subscription_id = str(uuid.uuid4())
        self._subscribers.setdefault(event_type, []).append(handler)
        return subscription_id
    
    async def unsubscribe(self, subscription_id: str) -> None:
        """購読解除"""
        # 実装詳細
    
    def get_event_log(
        self, 
        event_type: str = None,
        start_time: datetime = None
    ) -> List[Event]:
        """イベントログ取得（デバッグ用）"""
        # フィルタリング実装
```

**責務:**
- イベントのPub/Sub配信
- イベントログ記録
- イベントリプレイ機能
- デバッグサポート

**パフォーマンス:**
- イベント配信: <10ms
- スループット: >1000 events/秒
- メモリ使用量: <100MB（10万イベント）

**要件対応:** REQ-CORE-001

---

### 1.2 AgentOrchestrator

**クラス構造:**
```python
@dataclass
class Task:
    """タスク定義"""
    id: str
    description: str
    priority: int
    dependencies: List[str]
    assigned_agents: List[str]
    status: TaskStatus
    created_at: datetime

class AgentOrchestrator:
    """エージェントオーケストレーター"""
    
    def __init__(
        self,
        event_bus: EventBus,
        state_tracker: StateTracker,
        task_queue: TaskQueue
    ):
        self.event_bus = event_bus
        self.state_tracker = state_tracker
        self.task_queue = task_queue
        self._agents: Dict[str, Agent] = {}
    
    async def create_agent(self, agent_type: str, config: Dict) -> str:
        """エージェント生成"""
        agent_id = str(uuid.uuid4())
        agent_class = self._get_agent_class(agent_type)
        agent = agent_class(agent_id, config, self.event_bus)
        
        self._agents[agent_id] = agent
        await agent.initialize()
        
        return agent_id
    
    async def assign_task(self, task: Task) -> None:
        """タスク割り当て"""
        # タスク分解
        subtasks = await self._decompose_task(task)
        
        # エージェント選択
        for subtask in subtasks:
            agent = await self._select_agent(subtask)
            await self.event_bus.publish(
                ActionEvent(
                    agent_id=agent.id,
                    action_type="task_assigned",
                    parameters={"task": subtask}
                )
            )
    
    async def coordinate(self, agents: List[Agent]) -> None:
        """マルチエージェント協調"""
        # 協調ロジック実装
    
    async def _decompose_task(self, task: Task) -> List[Task]:
        """タスク分解（LLM使用）"""
        # LLM呼び出してタスクを分解
    
    async def _select_agent(self, task: Task) -> Agent:
        """最適なエージェント選択"""
        # タスク特性に基づいてエージェント選択
```

**責務:**
- エージェント生成・管理
- タスク分解・割り当て
- マルチエージェント協調
- リソース管理

**アルゴリズム:**
- タスク分解: LLMベースの階層的分解
- エージェント選択: ルールベース + LLM推論
- 負荷分散: ラウンドロビン + 優先度

**要件対応:** REQ-CORE-003

---

### 1.3 StateTracker

**クラス構造:**
```python
@dataclass
class AgentState:
    """エージェント状態"""
    agent_id: str
    task_id: str
    current_step: int
    variables: Dict[str, Any]
    history: List[Event]
    metadata: Dict[str, Any]

class StateTracker:
    """状態トラッカー"""
    
    def __init__(self, db_url: str):
        self.engine = create_async_engine(db_url)
        self.session_factory = async_sessionmaker(self.engine)
    
    async def save_state(
        self, 
        agent_id: str, 
        state: AgentState
    ) -> None:
        """状態保存"""
        async with self.session_factory() as session:
            db_state = AgentStateModel(
                id=str(uuid.uuid4()),
                agent_id=agent_id,
                task_id=state.task_id,
                state=state.model_dump(),
                timestamp=datetime.now()
            )
            session.add(db_state)
            await session.commit()
    
    async def load_state(self, agent_id: str) -> AgentState:
        """状態読み込み"""
        async with self.session_factory() as session:
            result = await session.execute(
                select(AgentStateModel)
                .where(AgentStateModel.agent_id == agent_id)
                .order_by(AgentStateModel.timestamp.desc())
                .limit(1)
            )
            db_state = result.scalar_one_or_none()
            
            if db_state:
                return AgentState(**db_state.state)
            return None
    
    async def get_history(
        self, 
        task_id: str, 
        limit: int = 100
    ) -> List[Event]:
        """タスク履歴取得"""
        async with self.session_factory() as session:
            result = await session.execute(
                select(EventModel)
                .where(EventModel.task_id == task_id)
                .order_by(EventModel.timestamp.desc())
                .limit(limit)
            )
            events = result.scalars().all()
            return [Event(**e.payload) for e in events]
    
    async def create_snapshot(self, task_id: str) -> str:
        """スナップショット作成"""
        # タスク全体のスナップショット
```

**責務:**
- エージェント状態の永続化
- タスク履歴管理
- スナップショット作成
- 状態復元

**データモデル:**
- AgentStates テーブル
- Events テーブル
- Snapshots テーブル

**要件対応:** REQ-CORE-004

---

### 1.4 MemorySystem

**クラス構造:**
```python
class MemorySystem:
    """メモリシステム"""
    
    def __init__(
        self,
        vector_store: VectorStore,
        condenser: Condenser,
        short_term_limit: int = 100
    ):
        self.vector_store = vector_store
        self.condenser = condenser
        self.short_term: Deque[Message] = deque(maxlen=short_term_limit)
    
    async def store_short_term(self, message: Message) -> None:
        """短期記憶に保存"""
        self.short_term.append(message)
        
        # 短期記憶が一杯になったら圧縮
        if len(self.short_term) >= self.short_term.limit:
            await self._compress_and_archive()
    
    async def store_long_term(
        self, 
        content: str, 
        metadata: Dict
    ) -> None:
        """長期記憶に保存（RAG）"""
        embedding = await self._generate_embedding(content)
        await self.vector_store.add(
            Document(
                content=content,
                embedding=embedding,
                metadata=metadata,
                timestamp=datetime.now()
            )
        )
    
    async def recall(
        self, 
        query: str, 
        limit: int = 5
    ) -> List[Document]:
        """関連記憶を検索"""
        query_embedding = await self._generate_embedding(query)
        results = await self.vector_store.search(
            query_embedding,
            limit=limit
        )
        return results
    
    async def _compress_and_archive(self) -> None:
        """短期記憶を圧縮して長期記憶へ"""
        messages = list(self.short_term)
        summary = await self.condenser.compress(messages)
        await self.store_long_term(summary, {"type": "compressed"})
        
        # 古いメッセージをクリア（最新N件は残す）
        keep_count = self.short_term.maxlen // 2
        self.short_term = deque(
            list(self.short_term)[-keep_count:],
            maxlen=self.short_term.maxlen
        )
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """エンベディング生成"""
        # OpenAI Embeddings API使用
```

**責務:**
- 短期記憶管理（直近100メッセージ）
- 長期記憶管理（RAG）
- コンテキスト圧縮
- 関連情報検索

**メモリ階層:**
```
短期記憶（インメモリ）
  ↓ 圧縮
長期記憶（VectorDB）
  ↓ 検索
コンテキスト再構築
```

**要件対応:** REQ-CORE-005

---

### 1.5 Condenser

**クラス構造:**
```python
class Condenser:
    """コンテキスト圧縮器"""
    
    def __init__(self, llm_adapter: LLMAdapter):
        self.llm = llm_adapter
    
    async def compress(
        self, 
        messages: List[Message],
        target_tokens: int = 1000
    ) -> str:
        """メッセージ列を要約"""
        prompt = self._build_compression_prompt(messages)
        
        response = await self.llm.completion(
            prompt=prompt,
            max_tokens=target_tokens,
            temperature=0.3  # 決定論的
        )
        
        return response.text
    
    def _build_compression_prompt(
        self, 
        messages: List[Message]
    ) -> str:
        """圧縮用プロンプト生成"""
        return f"""
        以下の会話履歴を簡潔に要約してください。
        重要な情報（決定事項、タスク、エラー）は必ず含めてください。
        
        {self._format_messages(messages)}
        
        要約:
        """
```

**責務:**
- 会話履歴の圧縮
- トークン数削減
- 重要情報の保持

**圧縮率:**
- 目標: 10:1（1000メッセージ → 100トークン要約）
- 品質: 重要情報の保持率 >95%

---

### 1.6 TaskQueue

**クラス構造:**
```python
class TaskQueue:
    """タスクキュー"""
    
    def __init__(self):
        self._queues: Dict[int, asyncio.Queue] = {
            0: asyncio.Queue(),  # 最高優先度
            1: asyncio.Queue(),  # 高優先度
            2: asyncio.Queue(),  # 通常優先度
            3: asyncio.Queue()   # 低優先度
        }
    
    async def enqueue(self, task: Task) -> None:
        """タスク追加"""
        priority = task.priority
        await self._queues[priority].put(task)
    
    async def dequeue(self) -> Task:
        """タスク取得（優先度順）"""
        for priority in sorted(self._queues.keys()):
            queue = self._queues[priority]
            if not queue.empty():
                return await queue.get()
        
        # すべて空の場合は待機
        return await self._wait_any_task()
    
    async def _wait_any_task(self) -> Task:
        """いずれかのキューにタスクが入るまで待機"""
        # 実装詳細
```

**責務:**
- タスクのキュー管理
- 優先度制御
- 公平性の保証

---

### 1.7 LLMAdapter

**クラス構造:**
```python
class LLMAdapter:
    """LLM統合アダプター"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self.client = None  # LiteLLMクライアント初期化
    
    async def completion(
        self,
        prompt: str,
        model: str = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        tools: List[Tool] = None
    ) -> LLMResponse:
        """LLM推論"""
        model = model or self.config.default_model
        
        response = await litellm.acompletion(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
            tools=self._format_tools(tools) if tools else None
        )
        
        return LLMResponse(
            text=response.choices[0].message.content,
            tool_calls=response.choices[0].message.tool_calls,
            model=response.model,
            usage=response.usage
        )
    
    async def completion_stream(
        self,
        prompt: str,
        **kwargs
    ) -> AsyncIterator[str]:
        """ストリーミング推論"""
        async for chunk in litellm.acompletion(
            stream=True,
            **kwargs
        ):
            yield chunk.choices[0].delta.content
    
    def _format_tools(self, tools: List[Tool]) -> List[Dict]:
        """ツール定義をLLM形式に変換"""
        # OpenAI Function Calling形式
```

**責務:**
- LLMプロバイダー抽象化
- リクエスト/レスポンス変換
- エラーハンドリング
- リトライロジック

**対応プロバイダー:**
- OpenAI（gpt-4, gpt-3.5-turbo）
- Anthropic（claude-3-opus, claude-3-sonnet）
- Azure OpenAI
- その他LiteLLM対応プロバイダー

---

## 2. Agent Pool コンポーネント図

```mermaid
C4Component
    title Agent Pool - Component Diagram

    Container_Boundary(agents, "Agent Pool") {
        Component(base_agent, "BaseAgent", "Python/ABC", "エージェント基底クラス<br/>共通ロジック")
        
        Component(code_agent, "CodeAgent", "Python", "コード生成・編集<br/>リファクタリング")
        
        Component(browser_agent, "BrowserAgent", "Python/Playwright", "Webブラウジング<br/>情報収集")
        
        Component(data_agent, "DataAnalysisAgent", "Python/pandas", "データ分析<br/>可視化")
        
        Component(agent_factory, "AgentFactory", "Python", "エージェント生成<br/>設定管理")
    }
    
    Container(tools, "Tool Registry", "Python")
    Container(core, "Core System", "Python")
    System_Ext(llm, "LLMプロバイダー")
    
    Rel(base_agent, core, "イベント送受信", "EventBus")
    Rel(base_agent, llm, "推論依頼", "LLMAdapter")
    
    Rel(code_agent, base_agent, "継承")
    Rel(browser_agent, base_agent, "継承")
    Rel(data_agent, base_agent, "継承")
    
    Rel(code_agent, tools, "ツール実行", "execute()")
    Rel(browser_agent, tools, "ツール実行", "execute()")
    Rel(data_agent, tools, "ツール実行", "execute()")
    
    Rel(agent_factory, code_agent, "生成")
    Rel(agent_factory, browser_agent, "生成")
    Rel(agent_factory, data_agent, "生成")
```

### 2.1 BaseAgent

**クラス構造:**
```python
class BaseAgent(ABC):
    """エージェント基底クラス"""
    
    def __init__(
        self,
        agent_id: str,
        config: AgentConfig,
        event_bus: EventBus
    ):
        self.id = agent_id
        self.config = config
        self.event_bus = event_bus
        self.state: AgentState = AgentState()
    
    async def initialize(self) -> None:
        """初期化"""
        await self.event_bus.subscribe(
            f"task_assigned_{self.id}",
            self._handle_task_assigned
        )
    
    @abstractmethod
    async def execute_task(self, task: Task) -> Result:
        """タスク実行（サブクラスで実装）"""
        pass
    
    async def _handle_task_assigned(self, event: Event) -> None:
        """タスク割り当てイベントハンドラー"""
        task = event.payload["task"]
        result = await self.execute_task(task)
        
        await self.event_bus.publish(
            ObservationEvent(
                agent_id=self.id,
                observation_type="task_completed",
                result=result
            )
        )
    
    async def use_tool(
        self, 
        tool_name: str, 
        params: Dict
    ) -> Any:
        """ツール使用"""
        # Tool Registryから取得して実行
```

**共通機能:**
- イベント処理
- 状態管理
- ツール実行
- エラーハンドリング

**要件対応:** REQ-AGENT-001

---

### 2.2 CodeAgent

**実装:**
```python
class CodeAgent(BaseAgent):
    """コードエージェント"""
    
    async def execute_task(self, task: Task) -> Result:
        """タスク実行"""
        # LLMでタスクを理解
        plan = await self._analyze_task(task)
        
        # 計画実行
        for step in plan.steps:
            if step.type == "read_file":
                await self.use_tool("read_file", step.params)
            elif step.type == "write_code":
                code = await self._generate_code(step.requirement)
                await self.use_tool("write_file", {
                    "path": step.file_path,
                    "content": code
                })
            elif step.type == "execute_code":
                result = await self.use_tool("python_execute", {
                    "code": step.code
                })
        
        return Result(success=True, output=...)
    
    async def _generate_code(self, requirement: str) -> str:
        """コード生成"""
        # LLM使用
```

**特化機能:**
- コード生成
- リファクタリング
- テスト生成
- コードレビュー

**使用ツール:**
- read_file
- write_file
- str_replace_editor
- python_execute
- git_*

**要件対応:** REQ-AGENT-002

---

## 3. Tool Registry コンポーネント図

```mermaid
C4Component
    title Tool Registry - Component Diagram

    Container_Boundary(tools, "Tool Registry") {
        Component(registry, "ToolRegistry", "Python", "ツール管理<br/>検索・実行")
        
        Component(mcp_client, "MCPClient", "Python/MCP SDK", "MCPサーバー接続<br/>ツール呼び出し")
        
        Component(builtin_tools, "BuiltinTools", "Python", "組み込みツール<br/>ファイル・コード実行")
        
        Component(tool_validator, "ToolValidator", "Python/Pydantic", "ツールスキーマ検証<br/>パラメータチェック")
    }
    
    Container(runtime, "Runtime Manager", "Python/Docker")
    System_Ext(mcp_servers, "MCPサーバー")
    
    Rel(registry, builtin_tools, "登録")
    Rel(registry, mcp_client, "MCP ツール取得")
    Rel(registry, tool_validator, "検証依頼")
    
    Rel(builtin_tools, runtime, "コード実行")
    Rel(mcp_client, mcp_servers, "ツール呼び出し", "SSE/stdio")
```

### 3.1 ToolRegistry

**実装詳細:**
```python
class ToolRegistry:
    """ツールレジストリ"""
    
    def __init__(self):
        self._tools: Dict[str, Tool] = {}
        self._categories: Dict[str, List[str]] = {}
    
    def register(self, tool: Tool) -> None:
        """ツール登録"""
        # スキーマ検証
        ToolValidator.validate(tool.schema)
        
        self._tools[tool.name] = tool
        self._categories.setdefault(tool.category, []).append(tool.name)
    
    def find(self, name: str) -> Optional[Tool]:
        """ツール検索"""
        return self._tools.get(name)
    
    def list_tools(
        self, 
        category: str = None
    ) -> List[Tool]:
        """ツール一覧"""
        if category:
            tool_names = self._categories.get(category, [])
            return [self._tools[name] for name in tool_names]
        return list(self._tools.values())
    
    async def execute(
        self, 
        tool_name: str, 
        params: Dict
    ) -> Any:
        """ツール実行"""
        tool = self.find(tool_name)
        if not tool:
            raise ToolNotFoundError(tool_name)
        
        # パラメータ検証
        validated_params = tool.validate_params(params)
        
        # 実行
        return await tool.execute(validated_params)
```

**要件対応:** REQ-CORE-002, REQ-TOOL-001, REQ-TOOL-002

---

## Constitutional Compliance

本設計は以下のMUSUBI SDD憲法に準拠：

- ✅ **第1条（ライブラリファースト）**: 各コンポーネントは独立クラスとして実装
- ✅ **第5条（トレーサビリティ）**: 各コンポーネントは要件IDにマッピング
- ✅ **第8条（反抽象化）**: LiteLLM、LanceDB等を直接使用

---

## 変更履歴

| バージョン | 日付 | 変更内容 | 著者 |
|-----------|------|----------|------|
| 1.0 | 2025-11-17 | 初版作成 | GitHub Copilot |

---

**次のステップ:** ADR（アーキテクチャ決定記録）作成
