# ADR-001: Python 3.12+を採用

**ステータス:** Accepted  
**日付:** 2025-11-17  
**決定者:** Development Team  
**関連要件:** すべて

---

## コンテキスト

OmniDriveを開発する言語とそのバージョンを選択する必要がある。候補は以下：

1. **Python 3.12+**
2. Python 3.10/3.11
3. TypeScript/Node.js
4. Go
5. Rust

参照プロダクト：
- OpenHands: Python 3.12+使用
- OpenManus: Python 3.12使用

---

## 決定

**Python 3.12+を採用する**

---

## 根拠

### Python 3.12+を選択する理由

#### 1. AIエコシステムとの親和性

**LLM統合ライブラリ:**
- ✅ LiteLLM（Python）
- ✅ OpenAI Python SDK
- ✅ Anthropic Python SDK
- ✅ LangChain, LlamaIndex（Python）

**機械学習ツール:**
- ✅ NumPy, pandas, scikit-learn
- ✅ Matplotlib, seaborn（可視化）
- ✅ Jupyter Notebook統合

**結論:** AIエージェント開発において、Pythonは**事実上の標準**

#### 2. 参照プロダクトとの一貫性

| プロダクト | 言語 | バージョン |
|-----------|------|-----------|
| OpenHands | Python | 3.12+ |
| OpenManus | Python | 3.12 |
| AutoGPT | Python | 3.10+ |
| LangGraph | Python | 3.9+ |

**結論:** 参照コードの理解・移植が容易

#### 3. Python 3.12の新機能

**パフォーマンス向上:**
- 起動時間: 10-15%高速化
- メモリ使用量: 5-10%削減
- `asyncio`パフォーマンス向上

**型ヒントの強化:**
```python
# PEP 695: Type Parameter Syntax
def process[T](items: list[T]) -> T:
    ...

# PEP 698: Override Decorator
class CodeAgent(BaseAgent):
    @override
    def execute_task(self, task: Task) -> Result:
        ...
```

**エラーメッセージの改善:**
- より詳細なトレースバック
- 提案機能（did you mean?）

**結論:** 最新機能で開発体験向上

#### 4. 非同期処理のサポート

**asyncio（Python 3.12で強化）:**
```python
# EventBus実装
async def publish(self, event: Event) -> None:
    handlers = self._subscribers.get(event.type, [])
    await asyncio.gather(*[h(event) for h in handlers])

# エージェント並列実行
async def coordinate(self, agents: List[Agent]) -> None:
    results = await asyncio.gather(*[
        agent.execute_task(task) for agent, task in zip(agents, tasks)
    ])
```

**結論:** イベント駆動アーキテクチャに最適

#### 5. 豊富なツールエコシステム

**開発ツール:**
- ✅ pytest（テスト）
- ✅ Black, Ruff（リンター・フォーマッター）
- ✅ mypy（型チェック）
- ✅ Poetry, uv（パッケージ管理）

**統合ツール:**
- ✅ Docker SDK（Runtime実装）
- ✅ Playwright（ブラウザ自動化）
- ✅ GitPython（VCS統合）
- ✅ SQLAlchemy（ORM）
- ✅ FastAPI（将来のAPI提供）

**結論:** ツール統合が容易

---

### 代替案との比較

#### TypeScript/Node.js

**メリット:**
- ✅ 型安全性（TypeScript）
- ✅ フロントエンド統合が容易
- ✅ 高速起動

**デメリット:**
- ❌ AI/MLライブラリが少ない
- ❌ 非同期処理が複雑（Promise, async/await）
- ❌ 参照プロダクトがPython

**評価:** フロントエンド中心のプロジェクトには適するが、AIエージェントには不向き

#### Go

**メリット:**
- ✅ 高速実行
- ✅ 並行処理（goroutine）
- ✅ シンプルなデプロイ（シングルバイナリ）

**デメリット:**
- ❌ AI/MLエコシステムが貧弱
- ❌ 学習コスト高（チーム）
- ❌ 動的型付けができない

**評価:** マイクロサービス基盤には適するが、AIエージェントには不向き

#### Rust

**メリット:**
- ✅ 最高レベルのパフォーマンス
- ✅ メモリ安全性
- ✅ 並行処理

**デメリット:**
- ❌ 学習コストが非常に高い
- ❌ AI/MLライブラリが限定的
- ❌ 開発速度が遅い

**評価:** システムプログラミングには最適だが、MVPには不向き

---

## トレードオフ

### Python 3.12+のデメリット

#### 1. 実行速度

**問題:**
- Python（インタープリター言語）は、Go/Rustより遅い

**対策:**
- LLM API呼び出しがボトルネック（ネットワークIO）
- 計算集約処理はNumPy/Cython（C実装）を使用
- 必要に応じてRustで部分的に実装（PyO3で統合）

**結論:** 実行速度は**実質的に問題にならない**

#### 2. 型安全性

**問題:**
- 動的型付け言語のため、型エラーが実行時に発覚

**対策:**
- Pydantic 2.10+で厳格なデータ検証
- mypy（静的型チェッカー）の導入
- 型ヒントの徹底（PEP 484）

```python
from pydantic import BaseModel, Field

class Task(BaseModel):
    id: str
    description: str
    priority: int = Field(ge=0, le=3)
```

**結論:** ツールで型安全性を**補完可能**

#### 3. GIL（Global Interpreter Lock）

**問題:**
- マルチコアCPUを完全に活用できない

**対策:**
- asyncio（IO bound処理）で並行実行
- multiprocessing（CPU bound処理）でプロセス分離
- AIエージェントはIO boundが主（LLM API、ネットワーク）

**結論:** OmniDriveにおいてGILは**ボトルネックにならない**

---

## 影響範囲

### 技術スタック

| コンポーネント | 技術 |
|--------------|------|
| 言語 | Python 3.12+ |
| パッケージ管理 | uv（高速）または Poetry |
| 型チェック | mypy |
| リンター | Ruff |
| フォーマッター | Black |
| テスト | pytest, pytest-asyncio |

### 開発環境

```toml
[project]
name = "omnidrive"
requires-python = ">=3.12"

[project.dependencies]
python = "^3.12"
litellm = "^1.77.0"
pydantic = "^2.10.0"
typer = "^0.16.0"
```

### チーム要件

- Python 3.12+の開発環境セットアップ
- 型ヒント使用の徹底
- asyncioの理解

---

## Constitutional Compliance

- ✅ **第6条（プロジェクトメモリ）**: `steering/tech.md`に記載
- ✅ **第8条（反抽象化）**: 標準ライブラリとエコシステムを直接使用

---

## 関連資料

- [Python 3.12 Release Notes](https://docs.python.org/3.12/whatsnew/3.12.html)
- [PEP 695 – Type Parameter Syntax](https://peps.python.org/pep-0695/)
- [LiteLLM Documentation](https://docs.litellm.ai/)
- OpenHands: `pyproject.toml`
- OpenManus: `pyproject.toml`

---

## 変更履歴

| バージョン | 日付 | 変更内容 | 著者 |
|-----------|------|----------|------|
| 1.0 | 2025-11-17 | 初版作成 | GitHub Copilot |
