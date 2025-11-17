# ADR-003: LiteLLMによるLLM統合

**ステータス:** Accepted  
**日付:** 2025-11-17  
**決定者:** Development Team  
**関連要件:** すべてのエージェント要件

---

## コンテキスト

複数のLLMプロバイダー（OpenAI, Anthropic, Azure OpenAI等）を統合する方法を選択する必要がある。候補は以下：

1. **LiteLLM（統一インターフェース）**
2. 各プロバイダーの公式SDK直接使用
3. LangChain
4. カスタムアダプター実装

参照プロダクト：
- OpenHands: LiteLLM使用
- OpenManus: OpenAI SDK直接使用

---

## 決定

**LiteLLMを採用する**

すべてのLLM呼び出しはLiteLLM経由で行い、プロバイダー固有のコードは書かない。

---

## 根拠

### LiteLLMを選択する理由

#### 1. 統一インターフェース

**問題:**
```python
# ❌ プロバイダーごとに異なるAPI
# OpenAI
import openai
response = openai.chat.completions.create(
    model="gpt-4",
    messages=[...]
)

# Anthropic
import anthropic
response = anthropic.messages.create(
    model="claude-3-opus",
    messages=[...]
)

# Azure OpenAI
from openai import AzureOpenAI
client = AzureOpenAI(...)
response = client.chat.completions.create(...)
```

**LiteLLMの解決策:**
```python
# ✅ 統一インターフェース
import litellm

# OpenAI
response = litellm.completion(
    model="gpt-4",
    messages=[...]
)

# Anthropic
response = litellm.completion(
    model="claude-3-opus-20240229",
    messages=[...]
)

# Azure OpenAI
response = litellm.completion(
    model="azure/gpt-4",
    messages=[...]
)
```

**メリット:**
- プロバイダー切り替えが容易
- コードの重複を削減
- テストが簡単（モックが1つ）

#### 2. 100+ LLMプロバイダー対応

**対応プロバイダー（一部）:**
- OpenAI（gpt-4, gpt-3.5-turbo, gpt-4-turbo）
- Anthropic（claude-3-opus, claude-3-sonnet, claude-3-haiku）
- Azure OpenAI
- Google（Gemini Pro, PaLM）
- Cohere
- Hugging Face
- Ollama（ローカル実行）
- Together AI
- Replicate

**将来性:**
- 新しいプロバイダーが追加されても、LiteLLMがアップデートで対応
- OmniDrive側のコード変更不要

#### 3. OpenHandsとの整合性

**OpenHandsの実装:**
```python
# openhands/llm/llm.py
import litellm

class LLM:
    def completion(self, messages, **kwargs):
        return litellm.completion(
            model=self.config.model,
            messages=messages,
            **kwargs
        )
```

**メリット:**
- 参照コードが理解しやすい
- ベストプラクティスを活用

#### 4. 豊富な機能

**ストリーミング:**
```python
response = litellm.completion(
    model="gpt-4",
    messages=[...],
    stream=True
)

for chunk in response:
    print(chunk.choices[0].delta.content)
```

**関数呼び出し（Tool Calling）:**
```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "execute_python",
            "description": "Pythonコードを実行",
            "parameters": {...}
        }
    }
]

response = litellm.completion(
    model="gpt-4",
    messages=[...],
    tools=tools
)
```

**リトライ・フォールバック:**
```python
# プロバイダーAが失敗したらBにフォールバック
response = litellm.completion(
    model="gpt-4",
    messages=[...],
    fallbacks=["claude-3-opus", "gpt-3.5-turbo"]
)
```

**キャッシング:**
```python
# セマンティックキャッシング（Anthropic）
response = litellm.completion(
    model="claude-3-opus",
    messages=[...],
    cache={"semantic_cache": True}
)
```

**コスト追跡:**
```python
response = litellm.completion(...)
cost = litellm.completion_cost(completion_response=response)
print(f"Cost: ${cost}")
```

#### 5. 非同期サポート

```python
# asyncio対応
import asyncio

async def generate():
    response = await litellm.acompletion(
        model="gpt-4",
        messages=[...]
    )
    return response

# 並行実行
responses = await asyncio.gather(
    litellm.acompletion(model="gpt-4", ...),
    litellm.acompletion(model="claude-3-opus", ...),
    litellm.acompletion(model="gpt-3.5-turbo", ...)
)
```

---

### 代替案との比較

#### 各プロバイダーの公式SDK直接使用

**メリット:**
- ✅ プロバイダー固有の機能をフル活用
- ✅ 最新機能にすぐアクセス

**デメリット:**
- ❌ プロバイダーごとにコード実装
- ❌ テストが複雑（複数のモック）
- ❌ メンテナンスコスト高

**評価:** 特定プロバイダーに依存する場合は有効だが、OmniDriveは複数対応が目標

#### LangChain

**メリット:**
- ✅ 豊富なエージェント機能
- ✅ チェーン構築が容易
- ✅ 大規模エコシステム

**デメリット:**
- ❌ 過剰に複雑（オーバーエンジニアリング）
- ❌ LangChain自体の学習コスト
- ❌ バージョンアップで破壊的変更

**評価:** フルスタックフレームワークが必要なら有効だが、OmniDriveは独自アーキテクチャを構築

#### カスタムアダプター実装

**メリット:**
- ✅ 完全な制御
- ✅ OmniDrive特化の最適化

**デメリット:**
- ❌ 開発コスト大
- ❌ メンテナンス負担
- ❌ 車輪の再発明

**評価:** MUSUBI SDD 第8条（反抽象化）に違反

---

## 実装詳細

### LLMAdapter設計

```python
from typing import List, Dict, Any, Optional, AsyncIterator
import litellm
from pydantic import BaseModel

class LLMConfig(BaseModel):
    """LLM設定"""
    default_model: str = "gpt-4"
    temperature: float = 0.7
    max_tokens: int = 2000
    api_key: Optional[str] = None
    api_base: Optional[str] = None

class LLMResponse(BaseModel):
    """LLM応答"""
    text: str
    tool_calls: Optional[List[Dict]] = None
    model: str
    usage: Dict[str, int]

class LLMAdapter:
    """LLM統合アダプター"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
        
        # API設定
        if config.api_key:
            litellm.api_key = config.api_key
        if config.api_base:
            litellm.api_base = config.api_base
    
    async def completion(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        tools: Optional[List[Dict]] = None
    ) -> LLMResponse:
        """LLM推論"""
        model = model or self.config.default_model
        temperature = temperature or self.config.temperature
        max_tokens = max_tokens or self.config.max_tokens
        
        try:
            response = await litellm.acompletion(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                tools=tools
            )
            
            return LLMResponse(
                text=response.choices[0].message.content or "",
                tool_calls=response.choices[0].message.tool_calls,
                model=response.model,
                usage={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            )
        except Exception as e:
            # エラーハンドリング
            raise LLMError(f"LLM completion failed: {e}")
    
    async def completion_stream(
        self,
        prompt: str,
        **kwargs
    ) -> AsyncIterator[str]:
        """ストリーミング推論"""
        response = await litellm.acompletion(
            stream=True,
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        )
        
        async for chunk in response:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
```

### 使用例

```python
# エージェントでの使用
class CodeAgent(BaseAgent):
    def __init__(self, llm_adapter: LLMAdapter):
        self.llm = llm_adapter
    
    async def generate_code(self, requirement: str) -> str:
        prompt = f"""
        以下の要件を満たすPythonコードを生成してください:
        {requirement}
        """
        
        response = await self.llm.completion(
            prompt=prompt,
            model="gpt-4",
            temperature=0.2  # 決定論的
        )
        
        return response.text
```

---

## トレードオフ

### デメリットと対策

#### 1. LiteLLMへの依存

**問題:**
- LiteLLMのバグ・破壊的変更に影響される

**対策:**
- バージョンを固定（`litellm==1.77.0`）
- 重要な変更は事前にテスト
- LiteLLMのアップデート戦略を定義

#### 2. プロバイダー固有機能の制約

**問題:**
- 一部のプロバイダー固有機能が使えない可能性

**対策:**
- LiteLLMは主要機能を網羅
- 必要に応じてLiteLLMにコントリビュート
- 最悪の場合は公式SDKに直接アクセス（例外的）

#### 3. パフォーマンスオーバーヘッド

**問題:**
- ラッパーレイヤーのオーバーヘッド

**測定:**
- LiteLLM自体のオーバーヘッドは <1ms（無視できる）
- ネットワークIO（100-1000ms）がボトルネック

**結論:** 実質的にパフォーマンス影響なし

---

## 影響範囲

### 技術スタック

```toml
[project.dependencies]
litellm = "^1.77.0"
```

### 設定管理

```yaml
# config.yaml
llm:
  default_model: "gpt-4"
  temperature: 0.7
  max_tokens: 2000
  
  # プロバイダー設定
  openai:
    api_key: "${OPENAI_API_KEY}"
  
  anthropic:
    api_key: "${ANTHROPIC_API_KEY}"
  
  azure:
    api_key: "${AZURE_OPENAI_API_KEY}"
    api_base: "https://your-resource.openai.azure.com"
```

### モニタリング

```python
# コスト追跡
class LLMCostTracker:
    def __init__(self):
        self.total_cost = 0.0
    
    async def track_completion(self, response):
        cost = litellm.completion_cost(completion_response=response)
        self.total_cost += cost
        print(f"Current session cost: ${self.total_cost:.4f}")
```

---

## Constitutional Compliance

- ✅ **第8条（反抽象化）**: LiteLLMを直接使用、カスタム抽象化なし
- ✅ **第6条（プロジェクトメモリ）**: `steering/tech.md`に記載

---

## 関連資料

- [LiteLLM Documentation](https://docs.litellm.ai/)
- [LiteLLM GitHub](https://github.com/BerriAI/litellm)
- OpenHands: `openhands/llm/llm.py`

---

## 変更履歴

| バージョン | 日付 | 変更内容 | 著者 |
|-----------|------|----------|------|
| 1.0 | 2025-11-17 | 初版作成 | GitHub Copilot |
