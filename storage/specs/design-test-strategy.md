# テスト戦略

**Version:** 1.0  
**Date:** 2025-11-17  
**Status:** Draft

---

## 概要

このドキュメントでは、OmniDriveのテスト戦略を定義する。MUSUBI SDD 第3条（テストファースト）と第9条（統合優先テスト）に準拠する。

---

## 1. テスト哲学

### 1.1 MUSUBI SDD Constitutional Compliance

**第3条（テストファースト）:**
> 「すべてのコードはテストと共に書かれる。テストなしのコードは負債である」

**第9条（統合優先テスト）:**
> 「モックを避け、実際のサービスと統合してテストする」

### 1.2 テストピラミッド

```
         /\
        /E2E\        10% - エンドツーエンド
       /------\
      /統合テスト\     30% - 実際のサービスと統合
     /----------\
    /ユニットテスト\   60% - 高速フィードバック
   /--------------\
```

**バランス:**
- ユニットテスト: 高速、多数、基本ロジック検証
- 統合テスト: 実サービス、重要パス検証
- E2Eテスト: ユーザーシナリオ、クリティカルフロー検証

---

## 2. テストレベル

### 2.1 ユニットテスト（60%）

**対象:**
- 純粋関数
- ビジネスロジック
- バリデーションルール
- データ変換

**ツール:**
- pytest 8.3+
- pytest-asyncio（asyncテスト）
- pytest-cov（カバレッジ）

**例:**

```python
# tests/unit/test_task.py
import pytest
from omnidrive.models import Task, TaskStatus, TaskPriority

class TestTask:
    """タスクモデルのユニットテスト"""
    
    def test_task_creation(self):
        """タスク作成テスト"""
        task = Task(
            description="テストタスク",
            agent_type="code"
        )
        
        assert task.status == TaskStatus.PENDING
        assert task.priority == TaskPriority.NORMAL
        assert task.task_id is not None
    
    def test_task_mark_running(self):
        """タスク実行中遷移テスト"""
        task = Task(description="テスト", agent_type="code")
        
        task.mark_running()
        
        assert task.status == TaskStatus.RUNNING
        assert task.started_at is not None
    
    def test_task_mark_completed(self):
        """タスク完了遷移テスト"""
        task = Task(description="テスト", agent_type="code")
        task.mark_running()
        
        task.mark_completed("結果データ")
        
        assert task.status == TaskStatus.COMPLETED
        assert task.result == "結果データ"
        assert task.completed_at is not None
    
    def test_task_validation_invalid_agent_type(self):
        """無効なエージェントタイプの検証"""
        with pytest.raises(ValueError):
            Task(
                description="テスト",
                agent_type="invalid"  # 無効
            )
    
    def test_task_completed_without_result_raises_error(self):
        """結果なし完了の検証"""
        task = Task(description="テスト", agent_type="code")
        task.status = TaskStatus.COMPLETED
        task.result = None
        
        with pytest.raises(ValueError):
            task.model_validate(task)
```

**カバレッジ目標:**
- 全体: 80%以上
- クリティカルパス: 100%

---

### 2.2 統合テスト（30%）

**対象:**
- EventBus ⇔ Agent連携
- LLMAdapter ⇔ LiteLLM統合
- StateTracker ⇔ SQLAlchemy永続化
- MemorySystem ⇔ LanceDB検索
- Runtime ⇔ Docker実行

**原則（第9条準拠）:**
- ❌ モック不使用（実サービスと統合）
- ✅ 実際のDocker使用
- ✅ 実際のSQLite/PostgreSQL使用
- ✅ 実際のLanceDB使用
- ⚠️ LLMのみモック（コスト・レート制限対策）

**ツール:**
- pytest
- testcontainers-python（Docker）
- pytest-docker（Docker Compose）

**例:**

```python
# tests/integration/test_eventbus_integration.py
import pytest
import asyncio
from omnidrive.core import EventBus, Event, EventType

class TestEventBusIntegration:
    """EventBus統合テスト"""
    
    @pytest.mark.asyncio
    async def test_publish_subscribe_flow(self):
        """発行→購読フローテスト"""
        bus = EventBus()
        received_events = []
        
        async def handler(event: Event):
            received_events.append(event)
        
        # 購読
        bus.subscribe(EventType.ACTION, handler)
        
        # 発行
        event = Event(
            event_type=EventType.ACTION,
            source="test",
            payload={"action": "test_action"}
        )
        await bus.publish(event)
        
        # 検証
        await asyncio.sleep(0.1)  # ハンドラ実行待機
        assert len(received_events) == 1
        assert received_events[0].event_id == event.event_id
    
    @pytest.mark.asyncio
    async def test_multiple_subscribers(self):
        """複数購読者テスト"""
        bus = EventBus()
        handler1_called = False
        handler2_called = False
        
        async def handler1(event: Event):
            nonlocal handler1_called
            handler1_called = True
        
        async def handler2(event: Event):
            nonlocal handler2_called
            handler2_called = True
        
        bus.subscribe(EventType.ACTION, handler1)
        bus.subscribe(EventType.ACTION, handler2)
        
        event = Event(
            event_type=EventType.ACTION,
            source="test",
            payload={}
        )
        await bus.publish(event)
        
        await asyncio.sleep(0.1)
        assert handler1_called
        assert handler2_called

# tests/integration/test_docker_runtime_integration.py
import pytest
from omnidrive.runtime import DockerRuntime, RuntimeConfig

class TestDockerRuntimeIntegration:
    """Dockerランタイム統合テスト（実Docker使用）"""
    
    @pytest.mark.asyncio
    async def test_execute_python_code(self):
        """Pythonコード実行テスト"""
        config = RuntimeConfig(
            image="python:3.12-slim",
            timeout=10
        )
        
        async with DockerRuntime(config) as runtime:
            result = await runtime.execute('python -c "print(1+1)"')
            
            assert result.exit_code == 0
            assert "2" in result.stdout
    
    @pytest.mark.asyncio
    async def test_resource_limits(self):
        """リソース制限テスト"""
        config = RuntimeConfig(
            mem_limit="100m",
            timeout=5
        )
        
        async with DockerRuntime(config) as runtime:
            # メモリ大量消費コード
            result = await runtime.execute(
                'python -c "data = [0] * (200 * 1024 * 1024)"'
            )
            
            # メモリ制限でエラー
            assert result.exit_code != 0

# tests/integration/test_state_persistence.py
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from omnidrive.state import StateTracker, StateEntry

class TestStatePersistence:
    """状態永続化統合テスト（実SQLite使用）"""
    
    @pytest.fixture
    async def tracker(self, tmp_path):
        """StateTrackerフィクスチャ"""
        db_path = tmp_path / "test.db"
        tracker = StateTracker(f"sqlite+aiosqlite:///{db_path}")
        
        # テーブル作成
        async with tracker.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        yield tracker
        
        # クリーンアップ
        await tracker.engine.dispose()
    
    @pytest.mark.asyncio
    async def test_save_and_load_state(self, tracker):
        """状態保存→読み込みテスト"""
        # 保存
        state_id = await tracker.save_state(
            agent_id="test-agent",
            state_data={"status": "working", "iteration": 5}
        )
        
        # 読み込み
        loaded = await tracker.load_state(state_id)
        
        assert loaded is not None
        assert loaded.agent_id == "test-agent"
        assert loaded.state_data["status"] == "working"
        assert loaded.state_data["iteration"] == 5
    
    @pytest.mark.asyncio
    async def test_get_history(self, tracker):
        """履歴取得テスト"""
        # 複数保存
        for i in range(5):
            await tracker.save_state(
                agent_id="test-agent",
                state_data={"iteration": i}
            )
        
        # 履歴取得
        history = await tracker.get_history("test-agent", limit=3)
        
        assert len(history) == 3
        # 最新順
        assert history[0].state_data["iteration"] == 4
```

**環境準備:**

```yaml
# docker-compose.test.yml
version: '3.8'
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_PASSWORD: test
      POSTGRES_DB: omnidrive_test
    ports:
      - "5432:5432"
  
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
```

---

### 2.3 E2Eテスト（10%）

**対象:**
- ユーザーシナリオ全体
- CLIコマンド実行
- マルチエージェント協調

**ツール:**
- pytest
- typer.testing.CliRunner

**例:**

```python
# tests/e2e/test_cli_scenarios.py
import pytest
from typer.testing import CliRunner
from omnidrive.cli import app

runner = CliRunner()

class TestCLIScenarios:
    """CLIエンドツーエンドテスト"""
    
    def test_code_generation_scenario(self):
        """コード生成シナリオ"""
        # タスク実行
        result = runner.invoke(app, [
            "run",
            "--task", "Pythonでフィボナッチ数列を生成",
            "--agent", "code"
        ])
        
        assert result.exit_code == 0
        assert "fibonacci" in result.stdout.lower()
        assert "def" in result.stdout  # Python関数定義
    
    def test_browser_automation_scenario(self):
        """ブラウザ自動化シナリオ"""
        result = runner.invoke(app, [
            "run",
            "--task", "https://example.comのタイトルを取得",
            "--agent", "browser"
        ])
        
        assert result.exit_code == 0
        assert "Example Domain" in result.stdout
    
    def test_multi_agent_scenario(self):
        """マルチエージェントシナリオ"""
        result = runner.invoke(app, [
            "run",
            "--task", "GitHubからデータ取得し、分析してグラフ生成",
            "--orchestrate"  # 自動分解
        ])
        
        assert result.exit_code == 0
        # 3エージェント協調（browser + data + code）
        assert "browser" in result.stdout
        assert "data" in result.stdout
        assert "code" in result.stdout
```

---

## 3. テストデータ管理

### 3.1 フィクスチャ

```python
# tests/conftest.py
import pytest
from omnidrive.core import EventBus
from omnidrive.llm import LLMAdapter, LLMConfig

@pytest.fixture
def event_bus():
    """EventBusフィクスチャ"""
    return EventBus()

@pytest.fixture
def llm_adapter():
    """LLMAdapterフィクスチャ（モック）"""
    config = LLMConfig(default_model="gpt-4-mock")
    return LLMAdapter(config)

@pytest.fixture
def sample_task():
    """サンプルタスク"""
    return Task(
        description="テストタスク",
        agent_type="code"
    )

@pytest.fixture(scope="session")
async def test_database(tmp_path_factory):
    """テスト用データベース"""
    db_path = tmp_path_factory.mktemp("data") / "test.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    await engine.dispose()
```

### 3.2 テストデータビルダー

```python
# tests/builders.py
class TaskBuilder:
    """タスクビルダー"""
    
    def __init__(self):
        self._description = "テストタスク"
        self._agent_type = "code"
        self._priority = TaskPriority.NORMAL
    
    def with_description(self, desc: str):
        self._description = desc
        return self
    
    def with_agent_type(self, agent_type: str):
        self._agent_type = agent_type
        return self
    
    def with_high_priority(self):
        self._priority = TaskPriority.HIGH
        return self
    
    def build(self) -> Task:
        return Task(
            description=self._description,
            agent_type=self._agent_type,
            priority=self._priority
        )

# 使用例
task = TaskBuilder() \
    .with_description("フィボナッチ生成") \
    .with_high_priority() \
    .build()
```

---

## 4. LLMモック戦略

### 4.1 モックLLMアダプター

```python
# tests/mocks/mock_llm.py
class MockLLMAdapter:
    """モックLLMアダプター"""
    
    def __init__(self):
        self.responses = {}
    
    def mock_response(self, prompt_pattern: str, response: str):
        """レスポンスモック設定"""
        self.responses[prompt_pattern] = response
    
    async def completion(self, prompt: str, **kwargs) -> LLMResponse:
        """モック推論"""
        for pattern, response in self.responses.items():
            if pattern in prompt:
                return LLMResponse(
                    text=response,
                    model="gpt-4-mock",
                    usage=LLMUsage(
                        prompt_tokens=len(prompt.split()),
                        completion_tokens=len(response.split()),
                        total_tokens=len(prompt.split()) + len(response.split())
                    ),
                    finish_reason="stop"
                )
        
        return LLMResponse(
            text="モックレスポンス",
            model="gpt-4-mock",
            usage=LLMUsage(0, 0, 0),
            finish_reason="stop"
        )

# 使用例
@pytest.fixture
def mock_llm():
    llm = MockLLMAdapter()
    llm.mock_response(
        "フィボナッチ",
        """
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)
        """
    )
    return llm
```

---

## 5. 継続的インテグレーション

### 5.1 GitHub Actions設定

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_PASSWORD: test
          POSTGRES_DB: omnidrive_test
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      
      - name: Install dependencies
        run: |
          pip install -e ".[dev]"
      
      - name: Run unit tests
        run: |
          pytest tests/unit -v --cov=omnidrive --cov-report=xml
      
      - name: Run integration tests
        run: |
          pytest tests/integration -v
      
      - name: Run E2E tests
        run: |
          pytest tests/e2e -v
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
```

---

## 6. テスト実行

### 6.1 ローカル実行

```bash
# すべてのテスト
pytest

# ユニットテストのみ
pytest tests/unit

# 統合テストのみ
pytest tests/integration

# E2Eテストのみ
pytest tests/e2e

# カバレッジ付き
pytest --cov=omnidrive --cov-report=html

# 並列実行
pytest -n auto

# 失敗時即停止
pytest -x

# 詳細出力
pytest -vv

# マーカー指定
pytest -m "not slow"
```

### 6.2 pyproject.toml設定

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
markers = [
    "slow: 遅いテスト",
    "integration: 統合テスト",
    "e2e: エンドツーエンドテスト",
]
asyncio_mode = "auto"

[tool.coverage.run]
source = ["omnidrive"]
omit = ["*/tests/*", "*/migrations/*"]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "def __repr__",
    "raise AssertionError",
    "raise NotImplementedError",
    "if __name__ == .__main__.:",
]
```

---

## 7. パフォーマンステスト

### 7.1 ベンチマーク

```python
# tests/performance/test_benchmarks.py
import pytest
from omnidrive.core import EventBus, Event, EventType

class TestPerformance:
    """パフォーマンステスト"""
    
    @pytest.mark.benchmark
    def test_eventbus_throughput(self, benchmark):
        """EventBuスループット測定"""
        bus = EventBus()
        
        async def publish_1000_events():
            for i in range(1000):
                event = Event(
                    event_type=EventType.ACTION,
                    source="test",
                    payload={"index": i}
                )
                await bus.publish(event)
        
        # 1000イベント発行時間測定
        result = benchmark(asyncio.run, publish_1000_events())
        
        # 目標: 1000イベント/秒以上
        assert result < 1.0
```

---

## Constitutional Compliance

- ✅ **第3条（テストファースト）**: すべてのコードにテスト
- ✅ **第9条（統合優先テスト）**: 実サービスと統合テスト
- ✅ **第5条（トレーサビリティ）**: テストが要件を検証
- ✅ **第6条（プロジェクトメモリ）**: `steering/tech.md`に記載

---

## 関連資料

- [pytest Documentation](https://docs.pytest.org/)
- [testcontainers-python](https://testcontainers-python.readthedocs.io/)
- MUSUBI SDD: `steering/rules/constitution.md`

---

## 変更履歴

| バージョン | 日付 | 変更内容 | 著者 |
|-----------|------|----------|------|
| 1.0 | 2025-11-17 | 初版作成 | GitHub Copilot |
