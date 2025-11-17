# OpenHands & OpenManus 技術調査・分析レポート

**作成日:** 2025-11-17  
**対象:** OmniDrive自律型AIエージェントシステム開発のための先行プロダクト調査  
**調査対象:** OpenHands（旧OpenDevin）, OpenManus

---

## エグゼクティブサマリー

本レポートは、高性能な自律型AIエージェントシステム「OmniDrive」の開発に向けて、2つの主要なオープンソースプロジェクトを調査・分析したものである。

- **OpenHands**: エンタープライズグレードの成熟した開発者支援AIエージェント
- **OpenManus**: 軽量かつ柔軟な汎用目的AIエージェントフレームワーク

両プロダクトは異なるアプローチと強みを持ち、OmniDriveの設計において相補的な知見を提供する。

---

## 1. OpenHands（旧OpenDevin）

### 1.1 概要

- **開発元**: All-Hands AI（旧OpenDevin Project）
- **ライセンス**: MIT（enterpriseディレクトリを除く）
- **バージョン**: 0.62.0
- **スローガン**: "Code Less, Make More"
- **GitHub Stars**: 非常に高い（主要OSSプロジェクト）

### 1.2 主要特徴

#### アーキテクチャ的強み

1. **イベント駆動型アーキテクチャ**
   - `EventStream`を中核としたメッセージパッシングシステム
   - コンポーネント間の疎結合を実現
   - 非同期処理とリアルタイム通信を効率的にサポート

2. **モジュール型コンポーネント設計**
   ```
   - Agent: 状態を観察し次のアクションを決定
   - AgentController: エージェントの初期化と状態管理
   - Runtime: アクションの実行とObservationの返却
   - State: エージェントの現在状態（履歴、計画等）
   - EventStream: イベントのハブ（Action/Observation）
   - Session: 単一タスク用のコンテキスト
   ```

3. **エンタープライズ対応**
   - マルチテナント環境への対応考慮
   - セキュリティアナライザーの実装
   - スケーラビリティを考慮した設計

#### 技術スタック

**バックエンド:**
- Python 3.12+
- LiteLLM（複数LLMプロバイダー対応）
- FastAPI
- Docker（サンドボックス実行環境）
- Poetry（依存関係管理）

**フロントエンド:**
- React
- TypeScript
- Vite

**実行環境:**
- Docker Runtime（デフォルト）
- Kubernetes Runtime
- Local Runtime
- Remote Runtime

#### コア機能

1. **多様なエージェントタイプ**
   - CodeActAgent: コード生成・修正特化
   - BrowsingAgent: Webブラウジング特化
   - その他カスタムエージェント

2. **高度なコンテキスト管理**
   - Condenser機能（会話履歴の圧縮・要約）
   - トークン制限への対応
   - 長期記憶とコンテキストウィンドウ最適化

3. **統合評価フレームワーク**
   - SWE-Bench対応
   - HumanEvalFix
   - BIRD, BioCoder, ML-Bench等
   - ベンチマークスコアの透明性

4. **マルチモーダル対応**
   - BrowserGym統合（0.13.3）
   - Playwright統合
   - Visual Webブラウジング

5. **MCP (Model Context Protocol) サポート**
   - FastMCP 2.12.4+統合
   - 外部ツール・サービス連携

### 1.3 制御フロー

```python
while True:
  prompt = agent.generate_prompt(state)
  response = llm.completion(prompt)
  action = agent.parse_response(response)
  observation = runtime.run(action)
  state = state.update(action, observation)
```

実際にはEventStream経由でメッセージパッシングにより実現。

### 1.4 強み

✅ **成熟度**: 大規模コミュニティ、豊富なドキュメント  
✅ **エンタープライズ対応**: セキュリティ、スケーラビリティ  
✅ **評価基盤**: 複数ベンチマークでの検証済み  
✅ **拡張性**: プラグインアーキテクチャ  
✅ **GUI/CLI**: 両方の操作モードをサポート  

### 1.5 課題・制約

⚠️ **複雑性**: 大規模なコードベース、学習コスト高  
⚠️ **リソース要件**: Dockerベースで重量級  
⚠️ **カスタマイズ**: 既存構造への依存度が高い  

---

## 2. OpenManus

### 2.1 概要

- **開発元**: MetaGPTコミュニティメンバー
- **ライセンス**: MIT
- **開発期間**: プロトタイプ3時間、継続開発中
- **コンセプト**: 招待コード不要、誰でも使える汎用AIエージェント

### 2.2 主要特徴

#### アーキテクチャ的強み

1. **軽量・シンプル設計**
   - 最小限の依存関係
   - 明確な責任分離
   - 高速なセットアップ（uv推奨）

2. **ツール中心アーキテクチャ**
   ```
   - ToolCallAgent: ツール呼び出しベースのエージェント
   - ToolCollection: ツールの集約・管理
   - MCP統合: 外部ツール連携
   - BrowserContextHelper: ブラウザコンテキスト管理
   ```

3. **柔軟なマルチエージェント**
   - 一般用途Manusエージェント
   - データ分析特化エージェント
   - カスタムエージェント追加が容易

#### 技術スタック

**バックエンド:**
- Python 3.12
- OpenAI API / 互換API
- Pydantic 2.10+
- FastAPI
- Docker（オプション）

**ツール統合:**
- Anthropic Computer Use
- browser-use 0.1.40
- Playwright 1.51
- crawl4ai 0.6.3
- MCP (Model Context Protocol) 1.5.0

**依存管理:**
- Poetry または uv（推奨）

#### コア機能

1. **豊富なツールセット**
   - PythonExecute: コード実行
   - BrowserUseTool: ブラウザ操作
   - StrReplaceEditor: ファイル編集
   - AskHuman: ユーザー確認
   - Terminate: タスク終了
   - MCPClientTool: MCP経由ツール

2. **MCP統合**
   - SSE (Server-Sent Events) モード
   - stdio モード
   - 動的なサーバー接続/切断
   - ツールの動的追加

3. **ブラウザコンテキスト最適化**
   - BrowserContextHelper
   - 動的プロンプト切り替え
   - スクリーンショット管理

4. **実行モード**
   - `main.py`: シングルエージェント
   - `run_mcp.py`: MCPツール版
   - `run_flow.py`: マルチエージェント版

### 2.3 エージェント階層

```
ReActAgent (基底)
  ↓
ToolCallAgent (ツール呼び出し抽象化)
  ↓
Manus (汎用エージェント)
```

### 2.4 強み

✅ **シンプル**: 学習コストが低い、カスタマイズしやすい  
✅ **軽量**: 最小限の依存、高速起動  
✅ **柔軟性**: ツール追加・エージェント拡張が容易  
✅ **MCP統合**: モダンな外部ツール連携標準  
✅ **実用性**: 3時間でプロトタイプ、即座に使える  

### 2.5 課題・制約

⚠️ **成熟度**: 比較的新しい、コミュニティ小  
⚠️ **エンタープライズ機能不足**: セキュリティ、スケーラビリティ  
⚠️ **評価基盤**: ベンチマーク結果未公開  
⚠️ **ドキュメント**: 限定的  

---

## 3. 比較分析

### 3.1 アーキテクチャ比較

| 項目 | OpenHands | OpenManus |
|------|-----------|-----------|
| **設計思想** | イベント駆動、エンタープライズ | ツール中心、シンプル |
| **複雑性** | 高（多層アーキテクチャ） | 低（フラット） |
| **拡張性** | プラグインシステム | ツール追加方式 |
| **状態管理** | State + EventStream | Memory + Messages |
| **実行環境** | Docker必須（基本） | Docker任意 |

### 3.2 機能比較

| 機能 | OpenHands | OpenManus |
|------|-----------|-----------|
| **LLM対応** | LiteLLM（広範囲） | OpenAI互換API |
| **ブラウジング** | BrowserGym統合 | browser-use統合 |
| **MCP対応** | FastMCP 2.12.4+ | MCP 1.5.0 |
| **評価** | 多数のベンチマーク | 未実装 |
| **GUI** | React製高機能UI | 基本的なUI |
| **CLI** | 充実 | 基本的 |
| **マルチエージェント** | 委譲機能 | Flow機能（実験的） |

### 3.3 技術的優位性

#### OpenHandsの優位性
- 本番運用レベルの堅牢性
- 包括的なエラーハンドリング
- セキュリティ機能
- スケーラビリティ
- 評価・検証基盤

#### OpenManusの優位性
- 開発速度
- カスタマイズ容易性
- 軽量性
- モダンなMCP統合
- 学習コスト低

---

## 4. OmniDrive設計への示唆

### 4.1 採用すべきアーキテクチャパターン

#### OpenHandsから
1. **イベント駆動型メッセージング**
   - コンポーネント間疎結合
   - 拡張性確保
   - リアルタイム処理対応

2. **状態管理の明確化**
   - State抽象化
   - 履歴管理
   - コンテキスト圧縮

3. **Runtime抽象化**
   - 複数実行環境対応
   - サンドボックス化
   - セキュリティ層

#### OpenManusから
1. **ツール中心設計**
   - 明確なツール抽象化
   - 動的ツール追加
   - ToolCollection管理

2. **MCP標準対応**
   - SSE/stdioモード両対応
   - 動的サーバー管理
   - モダンな外部連携

3. **シンプルなエージェント階層**
   - 基底クラスの明確化
   - 段階的な機能追加
   - カスタマイズ容易性

### 4.2 統合アーキテクチャ提案

```
OmniDrive = 
  OpenHandsの堅牢性 + 
  OpenManusのシンプルさ + 
  MUSUBI SDD準拠
```

**コアコンポーネント:**
1. **EventBus** (OpenHands由来)
   - 中央イベントハブ
   - Pub/Subパターン

2. **AgentOrchestrator** (統合)
   - 複数エージェント協調
   - タスク分割・割り当て

3. **ToolRegistry** (OpenManus由来)
   - ツール管理
   - MCP統合
   - 動的ロード

4. **RuntimeManager** (OpenHands由来)
   - 実行環境抽象化
   - セキュリティサンドボックス

5. **StateTracker** (OpenHands由来)
   - 統一状態管理
   - 永続化対応

6. **MemorySystem** (強化版)
   - 短期/長期記憶
   - RAG統合
   - コンテキスト最適化

### 4.3 技術スタック推奨

**言語:** Python 3.12+  
**依存管理:** uv (高速) または Poetry  
**LLM統合:** LiteLLM（互換性）+ 独自アダプター  
**メッセージング:** Redis Pub/Sub または 軽量EventBus  
**実行環境:** Docker + Local Runtime（開発用）  
**外部連携:** MCP 1.5.0+  
**ブラウジング:** Playwright + BrowserGym統合  
**Web Framework:** FastAPI  
**フロントエンド:** React + TypeScript (将来)  

### 4.4 差別化ポイント

OmniDriveが両プロダクトを超えるために：

1. **MUSUBI SDD統合**
   - 仕様駆動開発による品質保証
   - Constitutional Governance
   - 完全なトレーサビリティ

2. **ハイブリッドアーキテクチャ**
   - エンタープライズグレードの堅牢性
   - 開発者フレンドリーなシンプルさ

3. **高度な自律性**
   - 自己改善ループ
   - メタ学習機能
   - エージェント間学習

4. **評価・検証の徹底**
   - 包括的ベンチマーク
   - A/Bテスト基盤
   - パフォーマンスモニタリング

5. **エコシステム統合**
   - GitHub Copilot連携
   - VS Code拡張
   - CI/CDパイプライン統合

---

## 5. 実装ロードマップ提案

### Phase 1: Foundation (Week 1-2)
- コアアーキテクチャ設計
- EventBus実装
- 基礎的なAgent抽象化
- ToolRegistry実装

### Phase 2: Basic Agents (Week 3-4)
- CodeAgent実装
- BrowserAgent実装
- MCP統合
- 基本的なMemorySystem

### Phase 3: Orchestration (Week 5-6)
- AgentOrchestrator実装
- マルチエージェント協調
- タスク分割ロジック
- Runtime抽象化

### Phase 4: Enterprise Features (Week 7-8)
- セキュリティ層
- 状態永続化
- エラーハンドリング強化
- モニタリング

### Phase 5: Evaluation & Optimization (Week 9-10)
- ベンチマーク統合
- パフォーマンスチューニング
- ドキュメント整備
- MUSUBI準拠検証

---

## 6. リスク分析

### 技術的リスク

| リスク | 影響度 | 対策 |
|--------|--------|------|
| LLMコスト増大 | 高 | キャッシング、コンテキスト圧縮 |
| トークン制限 | 高 | Condenser実装、RAG活用 |
| 実行環境の複雑性 | 中 | Runtime抽象化、段階的実装 |
| MCP互換性 | 中 | バージョン固定、テスト強化 |

### ビジネスリスク

| リスク | 影響度 | 対策 |
|--------|--------|------|
| 既存製品との競合 | 中 | 差別化機能明確化 |
| スキル不足 | 中 | 段階的学習、ドキュメント重視 |
| スコープクリープ | 高 | MVP明確化、Phase管理 |

---

## 7. 結論

### 主要な知見

1. **OpenHands**は、堅牢で本番運用可能なシステムのお手本
2. **OpenManus**は、軽量で柔軟なフレームワークの好例
3. 両者の**良いとこ取り**が最適解

### 推奨アプローチ

**OmniDriveは以下を目指すべき:**
- OpenHandsのアーキテクチャパターン採用
- OpenManusのシンプルさと柔軟性維持
- MUSUBI SDDによる品質保証
- 段階的な機能追加（MVP → Full Product）

### 次のステップ

1. ✅ 本レポートのレビューと合意形成
2. 📋 詳細設計ドキュメント作成 (`#sdd-design`)
3. 🏗️ アーキテクチャプロトタイプ実装
4. 🧪 PoC検証（小規模タスク）
5. 🚀 反復開発開始

---

## 参考資料

### OpenHands
- GitHub: https://github.com/OpenHands/OpenHands
- Docs: https://docs.all-hands.dev
- Paper: https://arxiv.org/abs/2407.16741

### OpenManus
- GitHub: https://github.com/FoundationAgents/OpenManus
- Discord: https://discord.gg/DYn29wFk9z
- Zenodo DOI: 10.5281/zenodo.15186407

### 関連技術
- MCP: Model Context Protocol
- BrowserGym: https://github.com/ServiceNow/BrowserGym
- LiteLLM: https://docs.litellm.ai
- MUSUBI SDD: `/steering/rules/constitution.md`

---

**Report Version:** 1.0  
**Author:** GitHub Copilot  
**Review Status:** Draft for Review  
