# ADR-002: イベント駆動アーキテクチャ（EventBus）を採用

**ステータス:** Accepted  
**日付:** 2025-11-17  
**決定者:** Development Team  
**関連要件:** REQ-CORE-001

---

## コンテキスト

OmniDrive内のコンポーネント間通信方式を選択する必要がある。候補は以下：

1. **イベント駆動（Pub/Sub）**
2. 直接メソッド呼び出し
3. メッセージキュー（RabbitMQ, Redis）
4. gRPC/REST API
5. 共有メモリ

参照プロダクト：
- OpenHands: EventStream（イベント駆動）
- OpenManus: 直接メソッド呼び出し

---

## 決定

**イベント駆動アーキテクチャ（EventBus Pub/Sub）を採用する**

中央EventBusを実装し、すべてのコンポーネントはイベントのみで通信する。

---

## 根拠

### イベント駆動を選択する理由

#### 1. コンポーネント疎結合

**従来の直接呼び出し:**
```python
# ❌ 密結合
class AgentOrchestrator:
    def assign_task(self, task):
        code_agent = CodeAgent()
        code_agent.execute(task)  # CodeAgentに直接依存
```

**イベント駆動:**
```python
# ✅ 疎結合
class AgentOrchestrator:
    async def assign_task(self, task):
        await self.event_bus.publish(
            TaskAssignedEvent(agent_id="code-agent-1", task=task)
        )
        # CodeAgentの存在を知らない
```

**メリット:**
- コンポーネント追加・削除が容易
- モックテストが簡単
- リファクタリングの影響範囲が限定的

#### 2. 非同期処理の自然な実現

**イベント駆動の特性:**
- 発行者（Publisher）は受信者（Subscriber）の処理完了を待たない
- 複数の受信者が並行処理可能
- エージェント間の協調が自然に表現できる

**例: タスク実行フロー**
```python
# 1. Orchestratorがタスクを発行
await event_bus.publish(TaskAssignedEvent(...))

# 2. 複数エージェントが並行して反応
# CodeAgent, DataAnalysisAgent, BrowserAgentが同時に処理開始

# 3. 各エージェントが完了イベントを発行
await event_bus.publish(TaskCompletedEvent(...))
```

#### 3. OpenHandsの実証済みパターン

**OpenHandsの実装:**
```python
class EventStream:
    """中央イベントストリーム"""
    
    async def add_event(self, event: Event) -> None:
        """イベント追加"""
        self._events.append(event)
        # すべてのリスナーに配信
        
    def get_events(self, start_id: int = 0) -> List[Event]:
        """イベント取得"""
        return self._events[start_id:]
```

**実績:**
- 大規模プロジェクトで運用実績
- デバッグ・監視が容易
- イベントリプレイによるデバッグ

#### 4. 拡張性

**新しいエージェントの追加:**
```python
# 既存コードの変更不要
class NewCustomAgent(BaseAgent):
    async def initialize(self):
        # 特定のイベントを購読するだけ
        await self.event_bus.subscribe(
            "task_assigned",
            self._handle_task
        )
```

**新しい監視機能の追加:**
```python
# モニタリングコンポーネントを追加
class Monitor:
    async def initialize(self):
        await event_bus.subscribe("*", self._log_event)
    
    async def _log_event(self, event):
        print(f"Event: {event.type} at {event.timestamp}")
```

#### 5. イベントソーシング

**イベントログの活用:**
```python
class EventBus:
    def __init__(self):
        self._event_log: List[Event] = []
    
    async def publish(self, event: Event):
        # イベントを記録
        self._event_log.append(event)
        
        # 配信
        await self._distribute(event)
    
    def replay(self, start_time: datetime):
        """イベントリプレイ（デバッグ用）"""
        events = [e for e in self._event_log if e.timestamp >= start_time]
        for event in events:
            # 再実行
```

**メリット:**
- デバッグが容易（イベント履歴を再生）
- 監査証跡（Audit Trail）
- 状態復元が可能

---

### 代替案との比較

#### 直接メソッド呼び出し（OpenManusスタイル）

**メリット:**
- ✅ シンプルで理解しやすい
- ✅ デバッグが容易
- ✅ オーバーヘッドが少ない

**デメリット:**
- ❌ コンポーネント間が密結合
- ❌ 非同期処理が複雑
- ❌ テストが困難（モック必要）
- ❌ 拡張性が低い

**評価:** 小規模プロジェクトには適するが、OmniDriveの規模では不向き

#### メッセージキュー（RabbitMQ, Redis）

**メリット:**
- ✅ 高い信頼性
- ✅ スケーラビリティ
- ✅ 永続化サポート

**デメリット:**
- ❌ 外部依存が増える
- ❌ セットアップが複雑
- ❌ MVP段階では過剰
- ❌ ローカル開発が面倒

**評価:** Phase 3（本番スケール）で検討。MVPには不要

#### gRPC/REST API

**メリット:**
- ✅ 言語間通信可能
- ✅ 標準化されたプロトコル

**デメリット:**
- ❌ オーバーヘッドが大きい
- ❌ 同一プロセス内では過剰
- ❌ 非同期イベント配信に不向き

**評価:** マイクロサービス間通信には適するが、単一プロセス内では不要

---

## 実装詳細

### EventBus設計

```python
from typing import Callable, Dict, List, Awaitable
from dataclasses import dataclass
from datetime import datetime
import asyncio

@dataclass
class Event:
    """基底イベント"""
    id: str
    timestamp: datetime
    type: str
    source: str
    payload: Dict[str, Any]

class EventBus:
    """中央イベントバス"""
    
    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}
        self._event_log: List[Event] = []
        self._lock = asyncio.Lock()
    
    async def publish(self, event: Event) -> None:
        """イベント発行"""
        async with self._lock:
            self._event_log.append(event)
        
        # すべてのハンドラーを並行実行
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
        # 実装
```

### イベント種類

```python
class ActionEvent(Event):
    """エージェントアクション"""
    agent_id: str
    action_type: str
    parameters: Dict

class ObservationEvent(Event):
    """観察結果"""
    agent_id: str
    observation_type: str
    result: Any

class SystemEvent(Event):
    """システムイベント"""
    system_component: str
    event_name: str
```

---

## トレードオフ

### デメリットと対策

#### 1. デバッグの複雑性

**問題:**
- イベント駆動は実行フローが追いにくい

**対策:**
- イベントログを詳細に記録
- 構造化ログ（JSON）
- イベントトレーシングツール
- デバッグモード（同期実行）

```python
# デバッグモード
if DEBUG_MODE:
    # 同期的にイベント処理
    for handler in handlers:
        await handler(event)
else:
    # 並行実行
    await asyncio.gather(*[h(event) for h in handlers])
```

#### 2. イベント順序の保証

**問題:**
- 非同期処理のため、イベント順序が保証されない

**対策:**
- タイムスタンプによる順序管理
- シーケンス番号の付与
- 必要に応じて順序制約を実装

```python
@dataclass
class Event:
    id: str
    sequence: int  # グローバルシーケンス番号
    timestamp: datetime
```

#### 3. パフォーマンスオーバーヘッド

**問題:**
- イベント配信のオーバーヘッド

**対策:**
- asyncio の効率的な使用
- イベントバッチング（高頻度イベント）
- 不要なイベント購読の削減

**測定:**
- 目標: イベント配信 <10ms
- スループット: >1000 events/秒

---

## 影響範囲

### アーキテクチャへの影響

1. **すべてのコンポーネントがEventBusに依存**
   - Core System
   - Agent Pool
   - Tool Registry

2. **標準化されたイベント定義**
   - `lib/core/events.py`で定義
   - Pydanticでスキーマ検証

3. **テスト戦略**
   - イベント駆動テスト
   - モックEventBus
   - イベントリプレイテスト

### 開発への影響

**必要なスキル:**
- asyncio理解
- Pub/Subパターン理解
- イベント駆動設計

**開発手順:**
1. EventBus実装（Week 1）
2. 基本イベント定義（Week 1）
3. コンポーネント統合（Week 2-3）

---

## Constitutional Compliance

- ✅ **第1条（ライブラリファースト）**: EventBusは`lib/core/event_bus.py`として実装
- ✅ **第3条（テストファースト）**: EventBusのテストを先に作成
- ✅ **第5条（トレーサビリティ）**: REQ-CORE-001にマッピング

---

## 関連資料

- OpenHands: `openhands/core/schema/event.py`
- [Martin Fowler - Event-Driven Architecture](https://martinfowler.com/articles/201701-event-driven.html)
- [Python asyncio Documentation](https://docs.python.org/3/library/asyncio.html)

---

## 変更履歴

| バージョン | 日付 | 変更内容 | 著者 |
|-----------|------|----------|------|
| 1.0 | 2025-11-17 | 初版作成 | GitHub Copilot |
