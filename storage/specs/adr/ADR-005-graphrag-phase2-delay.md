# ADR-005: GraphRAG Phase 2延期

**ステータス:** Accepted  
**日付:** 2025-11-17  
**決定者:** Development Team  
**関連要件:** REQ-MEMORY-004, REQ-MEMORY-005, REQ-MEMORY-006

---

## コンテキスト

GraphRAG（Graph-based Retrieval Augmented Generation）は、知識グラフを活用した高度なRAG手法である。`storage/specs/graphrag-integration-analysis.md`で詳細な分析を実施済み。

**GraphRAGの利点:**
- エンティティ関係の理解
- マルチホップ推論
- コミュニティ検出による要約

**実装の選択肢:**
1. **Phase 1でGraphRAG統合（即時実装）**
2. **Phase 2以降に延期（段階的実装）**
3. GraphRAGを採用しない

参照プロダクト:
- OpenHands: 基本的なRAG（埋め込み検索）
- OpenManus: RAG実装なし
- Microsoft GraphRAG: 先進的な実装例

---

## 決定

**GraphRAG統合をPhase 2（Week 5-8）以降に延期する**

Phase 1（MVP, Week 2-4）では、シンプルなベクトル検索RAGのみを実装する。

---

## 根拠

### 延期する理由

#### 1. MVPスコープの明確化

**MUSUBI SDD 第7条（シンプリシティゲート）:**
> 「必要最小限の機能でMVPをリリースし、段階的に拡張する」

**Phase 1の目標:**
- ✅ 基本的なエージェント機能
- ✅ ツール実行
- ✅ サンドボックス実行
- ✅ 基本的なメモリ（短期・長期）

**GraphRAGの位置づけ:**
- ❌ MVP必須機能ではない
- ✅ 強化機能（Phase 2で価値を発揮）

#### 2. 技術的複雑性の段階的導入

**GraphRAG実装の複雑性:**

```python
# Phase 1: シンプルなRAG（MVP）
class SimpleMemorySystem:
    async def recall(self, query: str) -> List[str]:
        # ベクトル検索のみ
        embedding = await self.embed(query)
        results = self.vector_store.similarity_search(
            embedding,
            top_k=5
        )
        return results

# Phase 2: GraphRAG（拡張）
class GraphMemorySystem:
    async def recall(self, query: str) -> List[str]:
        # 1. エンティティ抽出
        entities = await self.extract_entities(query)
        
        # 2. グラフ検索（マルチホップ）
        graph_results = await self.graph_store.query(
            entities,
            max_hops=2
        )
        
        # 3. コミュニティ検出
        communities = await self.detect_communities(graph_results)
        
        # 4. ハイブリッド検索（ベクトル + グラフ）
        vector_results = await self.vector_search(query)
        combined = self.merge_results(graph_results, vector_results)
        
        return combined
```

**複雑性の比較:**
- シンプルRAG: 50-100 LOC
- GraphRAG: 300-500 LOC + 外部ライブラリ統合

**段階的導入のメリット:**
- Phase 1でRAGの基礎を確立
- Phase 2でGraphRAG追加時、既存コードへの影響最小化
- インターフェイス互換性維持

#### 3. 依存関係の最小化

**Phase 1の依存関係:**

```toml
[project.dependencies]
# コア機能
python = "^3.12"
typer = "^0.15.1"
pydantic = "^2.10.4"

# LLM
litellm = "^1.77.0"

# ベクトル検索
lancedb = "^0.17.0"

# 状態管理
sqlalchemy = "^2.0.36"

# ランタイム
docker = "^7.1.0"

# ツール
playwright = "^1.51.0"
```

**GraphRAG追加時の依存関係:**

```toml
[project.dependencies]
# ... 上記すべて +

# GraphRAG固有
networkx = "^3.2"           # グラフ構造
neo4j = "^5.15"             # グラフDB（オプション）
spacy = "^3.7"              # エンティティ抽出
transformers = "^4.36"      # NERモデル
community = "^1.0"          # コミュニティ検出
```

**依存関係の増加:**
- Phase 1: 7個
- Phase 2（GraphRAG追加）: 12個（+71%）

**メリット:**
- 初期セットアップの簡素化
- インストール時間短縮
- トラブルシューティング容易

#### 4. ユーザーフィードバックの活用

**段階的リリースの利点:**

```
Phase 1 (Week 2-4):
- シンプルRAGでMVPリリース
- ユーザーフィードバック収集
  - 「メモリ検索の精度が低い」
  - 「関連コンテキストが不足」
  - 「過去の会話が活用されていない」

Phase 2 (Week 5-8):
- フィードバックに基づきGraphRAG実装
- 実際の使用パターンに最適化
  - エンティティ抽出精度向上
  - グラフ構造の最適化
  - 検索アルゴリズムのチューニング
```

**データ駆動の改善:**
- 実際の使用データでGraphRAGの効果を検証
- 必要な機能を優先実装
- 不要な機能は実装しない

#### 5. リスク管理

**Phase 1でGraphRAG実装のリスク:**

| リスク | 影響 | 確率 |
|--------|------|------|
| GraphRAG実装の遅延 | MVP遅延 | 高 |
| グラフDB統合の問題 | システム不安定 | 中 |
| エンティティ抽出精度低下 | メモリ品質低下 | 中 |
| 複雑性によるバグ | リリース品質低下 | 高 |

**Phase 2延期のメリット:**
- MVP遅延リスクを排除
- 十分な検証時間を確保
- 段階的な品質向上

---

### 代替案との比較

#### Phase 1で即時実装

**メリット:**
- ✅ 高度なメモリ機能を早期提供
- ✅ 差別化要素の強化

**デメリット:**
- ❌ MVP遅延リスク
- ❌ 複雑性増加
- ❌ ユーザーフィードバック未反映

**評価:** MUSUBI SDD 第7条（シンプリシティゲート）に違反

#### GraphRAGを採用しない

**メリット:**
- ✅ 最小限の複雑性

**デメリット:**
- ❌ 高度な推論機能の欠如
- ❌ 競合優位性の低下

**評価:** Phase 2以降の拡張性を失う

---

## 実装計画

### Phase 1 (Week 2-4): シンプルRAG

```python
# 基本的なベクトル検索RAG
class MemorySystem:
    def __init__(self):
        self.short_term = deque(maxlen=10)
        self.vector_store = LanceDBVectorStore()
    
    async def store(self, content: str):
        """記憶保存"""
        # 短期記憶
        self.short_term.append(content)
        
        # 長期記憶（ベクトル化）
        embedding = await self.embed(content)
        await self.vector_store.add(
            content=content,
            embedding=embedding
        )
    
    async def recall(self, query: str, top_k: int = 5) -> List[str]:
        """記憶検索"""
        # ベクトル検索
        embedding = await self.embed(query)
        results = await self.vector_store.similarity_search(
            embedding=embedding,
            top_k=top_k
        )
        return [r.content for r in results]
```

**機能:**
- ✅ 短期記憶（最新10件）
- ✅ 長期記憶（ベクトル検索）
- ✅ セマンティック検索

**制限:**
- ❌ エンティティ関係理解
- ❌ マルチホップ推論

### Phase 2 (Week 5-8): GraphRAG追加

```python
# GraphRAG拡張
class GraphMemorySystem(MemorySystem):
    def __init__(self):
        super().__init__()
        self.graph_store = Neo4jGraphStore()
        self.entity_extractor = SpacyNER()
    
    async def store(self, content: str):
        """拡張版記憶保存"""
        # 基本RAG（継承）
        await super().store(content)
        
        # エンティティ抽出
        entities = await self.entity_extractor.extract(content)
        
        # グラフ保存
        await self.graph_store.add_nodes(entities)
        await self.graph_store.add_relations(entities)
    
    async def recall(self, query: str) -> List[str]:
        """拡張版検索"""
        # エンティティベース検索
        entities = await self.entity_extractor.extract(query)
        graph_results = await self.graph_store.query(
            entities,
            max_hops=2
        )
        
        # ハイブリッド検索
        vector_results = await super().recall(query)
        
        # マージ
        return self._merge(graph_results, vector_results)
```

**追加機能:**
- ✅ エンティティ抽出
- ✅ グラフベース検索
- ✅ マルチホップ推論
- ✅ ハイブリッド検索

---

## トレードオフ

### デメリットと対策

#### 1. 高度な機能の遅延

**問題:**
- Phase 1ではシンプルなRAGのみ

**対策:**
- Phase 1で基礎を確立
- Phase 2で迅速にGraphRAG追加
- インターフェイス互換性維持

#### 2. 競合優位性の遅延

**問題:**
- 他製品が先にGraphRAG実装

**対策:**
- Phase 1でMVPを早期リリース
- ユーザーフィードバックでGraphRAGを最適化
- 結果的に高品質なGraphRAG実装

#### 3. 実装の二度手間

**問題:**
- Phase 1でシンプルRAG、Phase 2でGraphRAG

**対策:**
- 拡張可能な設計（継承・ポリモーフィズム）
- インターフェイス統一
- 実装の重複を最小化

---

## 影響範囲

### Phase 1実装

```toml
[project.dependencies]
# Phase 1: シンプルRAG
lancedb = "^0.17.0"  # ベクトル検索
```

### Phase 2実装

```toml
[project.dependencies]
# Phase 2: GraphRAG追加
networkx = "^3.2"
neo4j = "^5.15"
spacy = "^3.7"
transformers = "^4.36"
```

### ドキュメント更新

```markdown
# README.md

## ロードマップ

### Phase 1 (MVP, Week 2-4)
- [x] 基本的なエージェント機能
- [x] シンプルRAGメモリ
- [ ] GraphRAG（Phase 2予定）

### Phase 2 (Week 5-8)
- [ ] GraphRAG統合
- [ ] マルチホップ推論
- [ ] コミュニティ検出
```

---

## Constitutional Compliance

- ✅ **第7条（シンプリシティゲート）**: MVPスコープを最小化
- ✅ **第6条（プロジェクトメモリ）**: `steering/tech.md`に記載
- ✅ **REQ-MEMORY-004**: Phase 2で対応予定

---

## 関連資料

- `storage/specs/graphrag-integration-analysis.md` - GraphRAG詳細分析
- [Microsoft GraphRAG](https://github.com/microsoft/graphrag)
- Phase 2実装時にADR-006で詳細設計

---

## 変更履歴

| バージョン | 日付 | 変更内容 | 著者 |
|-----------|------|----------|------|
| 1.0 | 2025-11-17 | 初版作成 | GitHub Copilot |
