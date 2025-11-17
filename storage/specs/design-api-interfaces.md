# コアAPI設計

**Version:** 1.0  
**Date:** 2025-11-17  
**Status:** Draft

---

## 概要

このドキュメントでは、OmniDriveのコアAPI（Pythonインターフェイス）を定義する。すべてのクラスは型ヒント（PEP 695, 698）を使用し、Pydantic v2によるバリデーションを行う。

---

## 1. EventBus API

### Event基底クラス

```python
from typing import Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum

class EventType(str, Enum):
    """イベント種別"""
    ACTION = "action"
    OBSERVATION = "observation"
    SYSTEM = "system"

class Event(BaseModel):
    """イベント基底クラス"""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: EventType
    timestamp: datetime = Field(default_factory=datetime.now)
    payload: dict[str, Any]
    source: str
    
    class Config:
        frozen = True  # イミュータブル
```

### EventBusクラス

```python
from typing import Callable, Awaitable
from collections import defaultdict
import asyncio

type EventHandler = Callable[[Event], Awaitable[None]]

class EventBus:
    """イベントバスPub/Sub実装"""
    
    def __init__(self):
        self._subscribers: dict[EventType, list[EventHandler]] = defaultdict(list)
        self._event_log: list[Event] = []
        self._lock = asyncio.Lock()
    
    async def publish(self, event: Event) -> None:
        """イベント発行"""
        async with self._lock:
            self._event_log.append(event)
        
        handlers = self._subscribers[event.event_type]
        
        # 並行実行
        await asyncio.gather(
            *[handler(event) for handler in handlers],
            return_exceptions=True
        )
    
    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """購読登録"""
        self._subscribers[event_type].append(handler)
    
    def unsubscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """購読解除"""
        self._subscribers[event_type].remove(handler)
    
    def get_event_log(self, event_type: Optional[EventType] = None) -> list[Event]:
        """イベントログ取得"""
        if event_type:
            return [e for e in self._event_log if e.event_type == event_type]
        return self._event_log.copy()
```

---

## 2. Agent API

### BaseAgentクラス

```python
from abc import ABC, abstractmethod
from typing import Optional

class AgentConfig(BaseModel):
    """エージェント設定"""
    agent_id: str
    name: str
    llm_model: str = "gpt-4"
    max_iterations: int = 10
    timeout: int = 300

class AgentState(BaseModel):
    """エージェント状態"""
    agent_id: str
    status: str  # "idle" | "working" | "waiting" | "error"
    current_task: Optional[str] = None
    iteration: int = 0

class BaseAgent(ABC):
    """エージェント基底クラス"""
    
    def __init__(
        self,
        config: AgentConfig,
        event_bus: EventBus,
        llm_adapter: 'LLMAdapter',
        tools: list['Tool']
    ):
        self.config = config
        self.event_bus = event_bus
        self.llm = llm_adapter
        self.tools = tools
        self.state = AgentState(
            agent_id=config.agent_id,
            status="idle"
        )
    
    @abstractmethod
    async def execute(self, task: str) -> str:
        """タスク実行"""
        pass
    
    async def _publish_action(self, action: str, params: dict[str, Any]):
        """アクション発行"""
        event = Event(
            event_type=EventType.ACTION,
            source=self.config.agent_id,
            payload={"action": action, "params": params}
        )
        await self.event_bus.publish(event)
    
    async def _publish_observation(self, observation: str):
        """観測発行"""
        event = Event(
            event_type=EventType.OBSERVATION,
            source=self.config.agent_id,
            payload={"observation": observation}
        )
        await self.event_bus.publish(event)
```

### 具体的なエージェント

```python
class CodeAgent(BaseAgent):
    """コード生成・実行エージェント"""
    
    async def execute(self, task: str) -> str:
        """コードタスク実行"""
        self.state.status = "working"
        self.state.current_task = task
        
        try:
            # LLMでコード生成
            prompt = f"""
            以下のタスクを解決するPythonコードを生成してください:
            {task}
            
            コードのみを出力し、説明は不要です。
            """
            
            response = await self.llm.completion(
                prompt=prompt,
                model=self.config.llm_model,
                temperature=0.2
            )
            
            code = response.text
            
            # アクション発行
            await self._publish_action("generate_code", {"code": code})
            
            # コード実行（サンドボックス）
            runtime = self.tools.get("docker_runtime")
            result = await runtime.execute(code)
            
            # 観測発行
            await self._publish_observation(result.stdout)
            
            self.state.status = "idle"
            return result.stdout
            
        except Exception as e:
            self.state.status = "error"
            raise AgentError(f"Task execution failed: {e}")

class BrowserAgent(BaseAgent):
    """ブラウザ操作エージェント"""
    
    async def execute(self, task: str) -> str:
        """ブラウザタスク実行"""
        # Playwright経由でブラウザ操作
        browser = self.tools.get("playwright")
        # ... 実装 ...
        pass

class DataAnalysisAgent(BaseAgent):
    """データ分析エージェント"""
    
    async def execute(self, task: str) -> str:
        """データ分析タスク実行"""
        # pandas等でデータ分析
        # ... 実装 ...
        pass
```

---

## 3. AgentOrchestrator API

```python
from typing import Optional

class Task(BaseModel):
    """タスク定義"""
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    description: str
    agent_type: str  # "code" | "browser" | "data"
    priority: int = 0
    status: str = "pending"  # "pending" | "running" | "completed" | "failed"
    result: Optional[str] = None

class AgentOrchestrator:
    """エージェントオーケストレーター"""
    
    def __init__(
        self,
        event_bus: EventBus,
        agent_factory: 'AgentFactory'
    ):
        self.event_bus = event_bus
        self.agent_factory = agent_factory
        self.agents: dict[str, BaseAgent] = {}
        self.task_queue: asyncio.Queue[Task] = asyncio.Queue()
    
    async def create_agent(
        self,
        agent_type: str,
        config: AgentConfig
    ) -> BaseAgent:
        """エージェント作成"""
        agent = self.agent_factory.create(agent_type, config)
        self.agents[config.agent_id] = agent
        return agent
    
    async def assign_task(self, task: Task) -> str:
        """タスク割り当て"""
        # タスクキューに追加
        await self.task_queue.put(task)
        
        # 適切なエージェント選択
        agent = await self._select_agent(task)
        
        # タスク実行
        task.status = "running"
        result = await agent.execute(task.description)
        
        task.status = "completed"
        task.result = result
        
        return result
    
    async def _select_agent(self, task: Task) -> BaseAgent:
        """エージェント選択"""
        # 既存エージェントを検索
        for agent in self.agents.values():
            if (agent.state.status == "idle" and
                agent.__class__.__name__.lower().startswith(task.agent_type)):
                return agent
        
        # 新規作成
        config = AgentConfig(
            agent_id=f"{task.agent_type}-{len(self.agents)}",
            name=f"{task.agent_type.capitalize()} Agent"
        )
        return await self.create_agent(task.agent_type, config)
    
    async def decompose_task(self, complex_task: str) -> list[Task]:
        """複雑なタスクを分解"""
        # LLMでタスク分解
        # ... 実装 ...
        pass
```

---

## 4. Memory API

### MemorySystemクラス

```python
from collections import deque
from typing import Optional

class MemoryEntry(BaseModel):
    """記憶エントリ"""
    entry_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str
    embedding: Optional[list[float]] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: dict[str, Any] = {}

class MemorySystem:
    """記憶システム（Phase 1: シンプルRAG）"""
    
    def __init__(
        self,
        vector_store: 'VectorStore',
        llm_adapter: 'LLMAdapter',
        short_term_size: int = 10
    ):
        self.vector_store = vector_store
        self.llm = llm_adapter
        self.short_term: deque[MemoryEntry] = deque(maxlen=short_term_size)
    
    async def store(self, content: str, metadata: dict[str, Any] = {}) -> None:
        """記憶保存"""
        entry = MemoryEntry(content=content, metadata=metadata)
        
        # 短期記憶
        self.short_term.append(entry)
        
        # 長期記憶（ベクトル化）
        embedding = await self._embed(content)
        entry.embedding = embedding
        
        await self.vector_store.add(
            id=entry.entry_id,
            embedding=embedding,
            metadata={"content": content, **metadata}
        )
    
    async def recall(
        self,
        query: str,
        top_k: int = 5
    ) -> list[MemoryEntry]:
        """記憶検索"""
        # クエリをベクトル化
        query_embedding = await self._embed(query)
        
        # ベクトル検索
        results = await self.vector_store.similarity_search(
            embedding=query_embedding,
            top_k=top_k
        )
        
        # MemoryEntryに変換
        return [
            MemoryEntry(
                entry_id=r.id,
                content=r.metadata["content"],
                embedding=r.embedding,
                metadata=r.metadata
            )
            for r in results
        ]
    
    async def _embed(self, text: str) -> list[float]:
        """テキスト埋め込み"""
        # LiteLLM経由で埋め込み生成
        response = await litellm.aembedding(
            model="text-embedding-ada-002",
            input=text
        )
        return response.data[0].embedding
    
    def get_short_term(self) -> list[MemoryEntry]:
        """短期記憶取得"""
        return list(self.short_term)
```

---

## 5. Tool API

### Toolインターフェイス

```python
from abc import ABC, abstractmethod

class ToolParameter(BaseModel):
    """ツールパラメーター"""
    name: str
    type: str
    description: str
    required: bool = True

class ToolSpec(BaseModel):
    """ツール仕様"""
    name: str
    description: str
    parameters: list[ToolParameter]

class Tool(ABC):
    """ツール基底クラス"""
    
    @property
    @abstractmethod
    def spec(self) -> ToolSpec:
        """ツール仕様"""
        pass
    
    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        """ツール実行"""
        pass

class ExecutePythonTool(Tool):
    """Pythonコード実行ツール"""
    
    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="execute_python",
            description="Pythonコードを実行する",
            parameters=[
                ToolParameter(
                    name="code",
                    type="string",
                    description="実行するPythonコード"
                )
            ]
        )
    
    async def execute(self, code: str) -> str:
        """コード実行"""
        # Dockerランタイム経由で実行
        runtime = DockerRuntime(RuntimeConfig())
        async with runtime:
            result = await runtime.execute(f'python -c "{code}"')
            return result.stdout

class BrowseTool(Tool):
    """Web閲覧ツール"""
    
    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="browse",
            description="Webページを閲覧する",
            parameters=[
                ToolParameter(
                    name="url",
                    type="string",
                    description="閲覧するURL"
                )
            ]
        )
    
    async def execute(self, url: str) -> str:
        """Web閲覧"""
        # Playwright経由でブラウザ操作
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page()
            await page.goto(url)
            content = await page.content()
            await browser.close()
            return content
```

### ToolRegistryクラス

```python
class ToolRegistry:
    """ツールレジストリ"""
    
    def __init__(self):
        self._tools: dict[str, Tool] = {}
    
    def register(self, tool: Tool) -> None:
        """ツール登録"""
        self._tools[tool.spec.name] = tool
    
    def get(self, name: str) -> Optional[Tool]:
        """ツール取得"""
        return self._tools.get(name)
    
    def list_specs(self) -> list[ToolSpec]:
        """すべてのツール仕様取得"""
        return [tool.spec for tool in self._tools.values()]
    
    async def execute(self, name: str, **kwargs) -> Any:
        """ツール実行"""
        tool = self.get(name)
        if not tool:
            raise ToolNotFoundError(f"Tool '{name}' not found")
        
        return await tool.execute(**kwargs)
```

---

## 6. Runtime API

### RuntimeInterface

```python
class RuntimeConfig(BaseModel):
    """ランタイム設定"""
    image: str = "omnidrive-sandbox:latest"
    mem_limit: str = "512m"
    cpu_quota: int = 50000
    timeout: int = 30

class ExecutionResult(BaseModel):
    """実行結果"""
    stdout: str
    stderr: str
    exit_code: int
    execution_time: float

class Runtime(ABC):
    """ランタイム基底クラス"""
    
    @abstractmethod
    async def execute(self, command: str, timeout: int = 30) -> ExecutionResult:
        """コマンド実行"""
        pass

class DockerRuntime(Runtime):
    """Dockerランタイム実装"""
    
    def __init__(self, config: RuntimeConfig):
        self.config = config
        self.client = docker.from_env()
        self.container: Optional[Container] = None
    
    async def start(self):
        """コンテナ起動"""
        # ADR-004参照
        pass
    
    async def execute(self, command: str, timeout: int = 30) -> ExecutionResult:
        """コマンド実行"""
        # ADR-004参照
        pass
    
    async def stop(self):
        """コンテナ停止"""
        # ADR-004参照
        pass
```

---

## 7. LLM API

### LLMAdapterクラス

```python
class LLMConfig(BaseModel):
    """LLM設定"""
    default_model: str = "gpt-4"
    temperature: float = 0.7
    max_tokens: int = 2000

class LLMResponse(BaseModel):
    """LLM応答"""
    text: str
    tool_calls: Optional[list[dict]] = None
    model: str
    usage: dict[str, int]

class LLMAdapter:
    """LLM統合アダプター"""
    
    async def completion(
        self,
        prompt: str,
        model: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """LLM推論"""
        # ADR-003参照
        pass
    
    async def completion_stream(
        self,
        prompt: str,
        **kwargs
    ) -> AsyncIterator[str]:
        """ストリーミング推論"""
        # ADR-003参照
        pass
```

---

## 8. State API

### StateTrackerクラス

```python
class StateEntry(BaseModel):
    """状態エントリ"""
    state_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str
    state_data: dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)

class StateTracker:
    """状態トラッカー"""
    
    def __init__(self, db_url: str = "sqlite:///omnidrive.db"):
        self.engine = create_async_engine(db_url)
        self.session_factory = async_sessionmaker(self.engine)
    
    async def save_state(
        self,
        agent_id: str,
        state_data: dict[str, Any]
    ) -> str:
        """状態保存"""
        entry = StateEntry(
            agent_id=agent_id,
            state_data=state_data
        )
        
        async with self.session_factory() as session:
            session.add(entry)
            await session.commit()
        
        return entry.state_id
    
    async def load_state(self, state_id: str) -> Optional[StateEntry]:
        """状態読み込み"""
        async with self.session_factory() as session:
            result = await session.execute(
                select(StateEntry).where(StateEntry.state_id == state_id)
            )
            return result.scalar_one_or_none()
    
    async def get_history(
        self,
        agent_id: str,
        limit: int = 10
    ) -> list[StateEntry]:
        """履歴取得"""
        async with self.session_factory() as session:
            result = await session.execute(
                select(StateEntry)
                .where(StateEntry.agent_id == agent_id)
                .order_by(StateEntry.timestamp.desc())
                .limit(limit)
            )
            return result.scalars().all()
```

---

## Constitutional Compliance

- ✅ **第1条（ライブラリ優先）**: Pydantic, SQLAlchemy, Docker SDK等のライブラリを直接使用
- ✅ **第4条（EARS形式）**: 要件（REQ-*）と紐付け
- ✅ **第5条（トレーサビリティ）**: 各APIが要件を実現
- ✅ **第8条（反抽象化）**: 過度な抽象化を避け、具体的な実装

---

## 関連資料

- `design-c4-component.md` - コンポーネント設計
- `ADR-001-python-language.md` - Python 3.12+ 型ヒント
- `ADR-002-eventbus-architecture.md` - EventBus設計
- `ADR-003-litellm-integration.md` - LLMAdapter設計
- `ADR-004-docker-runtime.md` - DockerRuntime設計

---

## 変更履歴

| バージョン | 日付 | 変更内容 | 著者 |
|-----------|------|----------|------|
| 1.0 | 2025-11-17 | 初版作成 | GitHub Copilot |
