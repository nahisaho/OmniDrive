# データモデル定義

**Version:** 1.0  
**Date:** 2025-11-17  
**Status:** Draft

---

## 概要

このドキュメントでは、OmniDriveで使用するすべてのデータモデルを定義する。Pydantic v2（バリデーション）とSQLAlchemy 2.0（永続化）を使用する。

---

## 1. Pydanticモデル（アプリケーション層）

### 1.1 イベントモデル

```python
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Any, Optional
from enum import Enum
import uuid

class EventType(str, Enum):
    """イベント種別"""
    ACTION = "action"
    OBSERVATION = "observation"
    SYSTEM = "system"

class Event(BaseModel):
    """イベント（イミュータブル）"""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: EventType
    timestamp: datetime = Field(default_factory=datetime.now)
    payload: dict[str, Any]
    source: str
    sequence_number: int = 0
    
    class Config:
        frozen = True  # イミュータブル
        json_schema_extra = {
            "example": {
                "event_id": "123e4567-e89b-12d3-a456-426614174000",
                "event_type": "action",
                "timestamp": "2025-11-17T10:30:00Z",
                "payload": {"action": "execute_code", "code": "print('Hello')"},
                "source": "code-agent-1",
                "sequence_number": 42
            }
        }

class ActionEvent(Event):
    """アクションイベント"""
    event_type: EventType = EventType.ACTION
    
    @property
    def action_name(self) -> str:
        return self.payload.get("action", "unknown")

class ObservationEvent(Event):
    """観測イベント"""
    event_type: EventType = EventType.OBSERVATION
    
    @property
    def observation_text(self) -> str:
        return self.payload.get("observation", "")

class SystemEvent(Event):
    """システムイベント"""
    event_type: EventType = EventType.SYSTEM
```

### 1.2 タスクモデル

```python
class TaskStatus(str, Enum):
    """タスク状態"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TaskPriority(int, Enum):
    """タスク優先度"""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    URGENT = 3

class Task(BaseModel):
    """タスク定義"""
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    description: str = Field(..., min_length=1, max_length=10000)
    agent_type: str  # "code" | "browser" | "data"
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    parent_task_id: Optional[str] = None  # サブタスクの場合
    
    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "task-001",
                "description": "Pythonでフィボナッチ数列を生成",
                "agent_type": "code",
                "priority": 1,
                "status": "pending"
            }
        }
    
    def mark_running(self):
        """実行中に遷移"""
        self.status = TaskStatus.RUNNING
        self.started_at = datetime.now()
        self.updated_at = datetime.now()
    
    def mark_completed(self, result: str):
        """完了に遷移"""
        self.status = TaskStatus.COMPLETED
        self.result = result
        self.completed_at = datetime.now()
        self.updated_at = datetime.now()
    
    def mark_failed(self, error: str):
        """失敗に遷移"""
        self.status = TaskStatus.FAILED
        self.error = error
        self.completed_at = datetime.now()
        self.updated_at = datetime.now()
```

### 1.3 エージェントモデル

```python
class AgentStatus(str, Enum):
    """エージェント状態"""
    IDLE = "idle"
    WORKING = "working"
    WAITING = "waiting"
    ERROR = "error"

class AgentConfig(BaseModel):
    """エージェント設定"""
    agent_id: str
    name: str
    agent_type: str  # "code" | "browser" | "data"
    llm_model: str = "gpt-4"
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_iterations: int = Field(default=10, ge=1, le=100)
    timeout: int = Field(default=300, ge=1)  # 秒
    
    class Config:
        json_schema_extra = {
            "example": {
                "agent_id": "code-agent-1",
                "name": "Code Generator Agent",
                "agent_type": "code",
                "llm_model": "gpt-4",
                "temperature": 0.2
            }
        }

class AgentState(BaseModel):
    """エージェント状態"""
    agent_id: str
    status: AgentStatus
    current_task: Optional[str] = None
    iteration: int = 0
    last_action: Optional[str] = None
    last_observation: Optional[str] = None
    error_count: int = 0
    
    def is_available(self) -> bool:
        """利用可能か"""
        return self.status == AgentStatus.IDLE
```

### 1.4 メモリモデル

```python
class MemoryEntry(BaseModel):
    """記憶エントリ"""
    entry_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str = Field(..., min_length=1)
    embedding: Optional[list[float]] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        json_schema_extra = {
            "example": {
                "entry_id": "mem-001",
                "content": "ユーザーはフィボナッチ数列の生成を要求した",
                "metadata": {"task_id": "task-001", "agent_id": "code-agent-1"}
            }
        }

class VectorSearchResult(BaseModel):
    """ベクトル検索結果"""
    entry_id: str
    content: str
    score: float  # 類似度スコア
    metadata: dict[str, Any]
```

### 1.5 LLMモデル

```python
class LLMConfig(BaseModel):
    """LLM設定"""
    default_model: str = "gpt-4"
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2000, ge=1, le=128000)
    api_key: Optional[str] = None
    api_base: Optional[str] = None

class LLMUsage(BaseModel):
    """LLM使用量"""
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

class LLMResponse(BaseModel):
    """LLM応答"""
    text: str
    tool_calls: Optional[list[dict]] = None
    model: str
    usage: LLMUsage
    finish_reason: str  # "stop" | "length" | "tool_calls"
```

### 1.6 ツールモデル

```python
class ToolParameter(BaseModel):
    """ツールパラメーター"""
    name: str
    type: str  # "string" | "number" | "boolean" | "object" | "array"
    description: str
    required: bool = True
    default: Optional[Any] = None

class ToolSpec(BaseModel):
    """ツール仕様"""
    name: str
    description: str
    parameters: list[ToolParameter]
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "execute_python",
                "description": "Pythonコードを実行する",
                "parameters": [
                    {
                        "name": "code",
                        "type": "string",
                        "description": "実行するPythonコード",
                        "required": True
                    }
                ]
            }
        }

class ToolExecutionResult(BaseModel):
    """ツール実行結果"""
    tool_name: str
    success: bool
    result: Any
    error: Optional[str] = None
    execution_time: float  # 秒
```

### 1.7 ランタイムモデル

```python
class RuntimeConfig(BaseModel):
    """ランタイム設定"""
    image: str = "omnidrive-sandbox:latest"
    mem_limit: str = Field(default="512m", pattern=r"^\d+[kmg]$")
    cpu_quota: int = Field(default=50000, ge=1000, le=100000)
    timeout: int = Field(default=30, ge=1, le=600)
    network_mode: str = Field(default="none", pattern=r"^(none|bridge|host)$")
    working_dir: str = "/workspace"

class ExecutionResult(BaseModel):
    """実行結果"""
    stdout: str
    stderr: str
    exit_code: int
    execution_time: float  # 秒
    
    def is_success(self) -> bool:
        return self.exit_code == 0
```

---

## 2. SQLAlchemyモデル（永続化層）

### 2.1 データベーススキーマ

```python
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, Integer, Float, JSON, DateTime, Text
from datetime import datetime
from typing import Optional

class Base(DeclarativeBase):
    """SQLAlchemy基底クラス"""
    pass

class TaskModel(Base):
    """タスクテーブル"""
    __tablename__ = "tasks"
    
    task_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    agent_type: Mapped[str] = mapped_column(String(50), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    result: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    parent_task_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    
    def __repr__(self) -> str:
        return f"<Task(task_id={self.task_id}, status={self.status})>"

class AgentStateModel(Base):
    """エージェント状態テーブル"""
    __tablename__ = "agent_states"
    
    state_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    agent_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), default="idle")
    current_task: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    iteration: Mapped[int] = mapped_column(Integer, default=0)
    state_data: Mapped[dict] = mapped_column(JSON, default=dict)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    
    def __repr__(self) -> str:
        return f"<AgentState(agent_id={self.agent_id}, status={self.status})>"

class EventModel(Base):
    """イベントテーブル（イベントソーシング）"""
    __tablename__ = "events"
    
    event_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    
    def __repr__(self) -> str:
        return f"<Event(event_id={self.event_id}, type={self.event_type})>"

class MemoryEntryModel(Base):
    """記憶エントリテーブル"""
    __tablename__ = "memory_entries"
    
    entry_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    
    def __repr__(self) -> str:
        return f"<MemoryEntry(entry_id={self.entry_id})>"
```

### 2.2 インデックス定義

```python
from sqlalchemy import Index

# タスクテーブルのインデックス
Index("idx_tasks_status", TaskModel.status)
Index("idx_tasks_agent_type", TaskModel.agent_type)
Index("idx_tasks_created_at", TaskModel.created_at)
Index("idx_tasks_priority_status", TaskModel.priority, TaskModel.status)

# エージェント状態テーブルのインデックス
Index("idx_agent_states_agent_id_timestamp", 
      AgentStateModel.agent_id, 
      AgentStateModel.timestamp)

# イベントテーブルのインデックス
Index("idx_events_type_timestamp", 
      EventModel.event_type, 
      EventModel.timestamp)
Index("idx_events_source_timestamp", 
      EventModel.source, 
      EventModel.timestamp)

# メモリエントリのインデックス
Index("idx_memory_timestamp", MemoryEntryModel.timestamp)
```

---

## 3. LanceDBスキーマ（ベクトルストア）

### 3.1 ベクトルドキュメント

```python
from lancedb.pydantic import LanceModel, Vector

class MemoryVector(LanceModel):
    """メモリベクトルスキーマ"""
    entry_id: str
    content: str
    embedding: Vector(1536)  # text-embedding-ada-002の次元数
    timestamp: datetime
    metadata: dict[str, Any]

# LanceDBテーブル作成
import lancedb

db = lancedb.connect("./data/lancedb")
table = db.create_table(
    "memory_vectors",
    schema=MemoryVector,
    mode="overwrite"
)
```

### 3.2 検索クエリ

```python
# ベクトル検索
results = table.search(query_embedding) \
    .metric("cosine") \
    .limit(5) \
    .to_list()

# メタデータフィルタリング
results = table.search(query_embedding) \
    .where("metadata.task_id = 'task-001'") \
    .limit(5) \
    .to_list()
```

---

## 4. Pydantic ⇔ SQLAlchemy変換

### 4.1 変換ヘルパー

```python
def task_to_model(task: Task) -> TaskModel:
    """Pydantic → SQLAlchemy"""
    return TaskModel(
        task_id=task.task_id,
        description=task.description,
        agent_type=task.agent_type,
        priority=task.priority.value,
        status=task.status.value,
        result=task.result,
        error=task.error,
        created_at=task.created_at,
        updated_at=task.updated_at,
        started_at=task.started_at,
        completed_at=task.completed_at,
        parent_task_id=task.parent_task_id
    )

def model_to_task(model: TaskModel) -> Task:
    """SQLAlchemy → Pydantic"""
    return Task(
        task_id=model.task_id,
        description=model.description,
        agent_type=model.agent_type,
        priority=TaskPriority(model.priority),
        status=TaskStatus(model.status),
        result=model.result,
        error=model.error,
        created_at=model.created_at,
        updated_at=model.updated_at,
        started_at=model.started_at,
        completed_at=model.completed_at,
        parent_task_id=model.parent_task_id
    )
```

---

## 5. データ検証ルール

### 5.1 Pydanticバリデーター

```python
from pydantic import field_validator, model_validator

class Task(BaseModel):
    # ... フィールド定義 ...
    
    @field_validator("agent_type")
    @classmethod
    def validate_agent_type(cls, v: str) -> str:
        """エージェントタイプ検証"""
        allowed = {"code", "browser", "data"}
        if v not in allowed:
            raise ValueError(f"agent_type must be one of {allowed}")
        return v
    
    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: TaskPriority) -> TaskPriority:
        """優先度検証"""
        if not isinstance(v, TaskPriority):
            raise ValueError("priority must be TaskPriority enum")
        return v
    
    @model_validator(mode="after")
    def validate_task_completion(self) -> "Task":
        """完了状態の検証"""
        if self.status == TaskStatus.COMPLETED and self.result is None:
            raise ValueError("Completed task must have result")
        if self.status == TaskStatus.FAILED and self.error is None:
            raise ValueError("Failed task must have error")
        return self
```

---

## 6. データベースマイグレーション

### 6.1 Alembic設定

```python
# alembic/env.py
from sqlalchemy import engine_from_config, pool
from alembic import context
from omnidrive.models import Base

target_metadata = Base.metadata

def run_migrations_online():
    """マイグレーション実行"""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata
        )
        
        with context.begin_transaction():
            context.run_migrations()
```

### 6.2 初期マイグレーション

```bash
# マイグレーション生成
alembic revision --autogenerate -m "Initial schema"

# マイグレーション適用
alembic upgrade head
```

---

## Constitutional Compliance

- ✅ **第1条（ライブラリ優先）**: Pydantic v2, SQLAlchemy 2.0を直接使用
- ✅ **第4条（EARS形式）**: 要件と紐付け
- ✅ **第5条（トレーサビリティ）**: 各モデルが要件を実現
- ✅ **第8条（反抽象化）**: 過度な抽象化を避け、具体的なスキーマ定義

---

## 関連資料

- `design-api-interfaces.md` - API定義
- `design-c4-container.md` - State Store設計
- [Pydantic v2 Documentation](https://docs.pydantic.dev/2.0/)
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [LanceDB Documentation](https://lancedb.github.io/lancedb/)

---

## 変更履歴

| バージョン | 日付 | 変更内容 | 著者 |
|-----------|------|----------|------|
| 1.0 | 2025-11-17 | 初版作成 | GitHub Copilot |
