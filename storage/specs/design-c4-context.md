# OmniDrive - C4 コンテキスト図

**プロジェクト:** OmniDrive  
**作成日:** 2025-11-17  
**C4レベル:** Level 1 - System Context  
**ステータス:** Draft

---

## 目的

OmniDriveシステムと外部システム・アクター間の関係を可視化し、システム境界を明確にする。

---

## C4 コンテキスト図

```mermaid
C4Context
    title OmniDrive - System Context Diagram

    Person(developer, "開発者", "ソフトウェアエンジニア、データサイエンティスト")
    Person(user, "一般ユーザー", "自動化タスクを実行したいユーザー")
    
    System(omnidrive, "OmniDrive", "高性能自律型AIエージェントシステム<br/>複数のAIエージェントを統合・協調させて<br/>複雑なタスクを自動実行")
    
    System_Ext(llm_providers, "LLMプロバイダー", "OpenAI, Anthropic, Azure OpenAI等<br/>大規模言語モデルAPI")
    System_Ext(vcs, "バージョン管理システム", "GitHub, GitLab等<br/>コードリポジトリ")
    System_Ext(web, "Webサイト", "情報収集対象の外部Webサイト")
    System_Ext(docker_registry, "Dockerレジストリ", "Docker Hub, GHCR等<br/>コンテナイメージ")
    System_Ext(mcp_servers, "MCPサーバー", "Model Context Protocol準拠の<br/>外部ツール・サービス")
    System_Ext(vector_db, "ベクトルデータベース", "LanceDB等<br/>エンベディング保存")
    
    Rel(developer, omnidrive, "タスクを指示、設定を管理", "CLI/API")
    Rel(user, omnidrive, "自然言語でタスクを依頼", "CLI")
    
    Rel(omnidrive, llm_providers, "推論・生成を依頼", "HTTPS/REST")
    Rel(omnidrive, vcs, "コード取得、PR作成", "Git/HTTPS")
    Rel(omnidrive, web, "情報収集、ブラウジング", "HTTPS")
    Rel(omnidrive, docker_registry, "イメージ取得", "Docker API")
    Rel(omnidrive, mcp_servers, "外部ツール実行", "MCP/SSE/stdio")
    Rel(omnidrive, vector_db, "エンベディング保存・検索", "SDK")
    
    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="2")
```

---

## システム境界

### OmniDrive（対象システム）

**責務:**
- ユーザーからのタスク受付と解釈
- 複数AIエージェントのオーケストレーション
- ツールの実行と結果の統合
- 状態管理とメモリシステム
- セキュアなサンドボックス実行環境の提供

**特徴:**
- イベント駆動型アーキテクチャ
- マルチエージェント協調
- ツール中心設計
- MUSUBI SDD準拠

---

## アクター

### 開発者（Developer）

**役割:**
- OmniDriveを使ってコード生成、リファクタリング、テスト作成を自動化
- プロジェクト設定とエージェント設定をカスタマイズ
- エージェントの動作を監視・デバッグ

**インタラクション:**
- CLI: `omnidrive init`, `omnidrive run`, `omnidrive status`
- API: プログラマティックな制御（将来）
- 設定ファイル: YAML/TOML形式でプロジェクト設定

**ユースケース:**
1. 新機能の実装依頼
2. バグ修正の自動化
3. テストコード生成
4. ドキュメント自動生成
5. リファクタリング提案

---

### 一般ユーザー（User）

**役割:**
- 自然言語でタスクを依頼
- データ分析、情報収集などの自動化

**インタラクション:**
- CLI: 自然言語でのタスク指示
- 結果の確認と承認

**ユースケース:**
1. データ分析レポート作成
2. Web情報の収集と要約
3. ファイル整理と変換
4. 定期タスクの自動実行

---

## 外部システム

### LLMプロバイダー

**システム:** OpenAI, Anthropic, Azure OpenAI, その他OpenAI互換API

**責務:**
- 自然言語理解と生成
- コード生成と理解
- 推論と意思決定支援

**プロトコル:** HTTPS/REST

**統合方法:** LiteLLM経由で統一インターフェース

**データフロー:**
- OmniDrive → LLM: プロンプト（タスク、コンテキスト、ツール定義）
- LLM → OmniDrive: 応答（テキスト、ツール呼び出し）

**依存度:** 高（コア機能）

**フォールバック:** 複数プロバイダーをサポート、自動フェイルオーバー

---

### バージョン管理システム（VCS）

**システム:** GitHub, GitLab, Bitbucket

**責務:**
- ソースコードの取得
- ブランチ作成、コミット、プッシュ
- プルリクエスト/マージリクエスト作成

**プロトコル:** Git, HTTPS, SSH

**統合方法:** GitPythonライブラリ、GitHub/GitLab API

**データフロー:**
- OmniDrive → VCS: コード変更のプッシュ、PR作成
- VCS → OmniDrive: リポジトリクローン、履歴取得

**依存度:** 中（CodeAgentで使用）

---

### Webサイト

**システム:** 任意の外部Webサイト

**責務:**
- 情報の提供
- データソース

**プロトコル:** HTTPS

**統合方法:** Playwright（ブラウザ自動化）、crawl4ai（スクレイピング）

**データフロー:**
- OmniDrive → Web: ページアクセス、フォーム送信
- Web → OmniDrive: HTML、スクリーンショット、抽出データ

**依存度:** 中（BrowserAgentで使用）

---

### Dockerレジストリ

**システム:** Docker Hub, GitHub Container Registry

**責務:**
- コンテナイメージの提供
- ランタイム環境の配布

**プロトコル:** Docker Registry API v2

**統合方法:** Docker SDK for Python

**データフロー:**
- OmniDrive → Registry: イメージプル
- Registry → OmniDrive: コンテナイメージ

**依存度:** 高（Runtime実行環境）

---

### MCPサーバー

**システム:** Model Context Protocol準拠の外部サービス

**責務:**
- 外部ツール・機能の提供
- データソース連携
- サードパーティAPI統合

**プロトコル:** MCP 1.5.0（SSE/stdio）

**統合方法:** MCP Pythonクライアント

**データフロー:**
- OmniDrive → MCP: ツール実行リクエスト
- MCP → OmniDrive: 実行結果

**依存度:** 中（拡張機能）

**例:**
- ファイルシステムアクセス
- データベースクエリ
- Slack/Discord通知
- カスタムビジネスロジック

---

### ベクトルデータベース

**システム:** LanceDB（デフォルト）

**責務:**
- エンベディングの永続化
- ベクトル類似度検索
- RAG（Retrieval-Augmented Generation）のデータストア

**プロトコル:** Python SDK

**統合方法:** LanceDB Pythonクライアント

**データフロー:**
- OmniDrive → VectorDB: エンベディング保存、類似度検索
- VectorDB → OmniDrive: 検索結果

**依存度:** 中（MemorySystemで使用）

---

## データフロー概要

### 典型的なタスク実行フロー

1. **ユーザー入力**
   ```
   開発者/ユーザー → OmniDrive: "Pythonでフィボナッチ数列を計算するコードを書いて"
   ```

2. **LLM推論**
   ```
   OmniDrive → LLMプロバイダー: タスク + コンテキスト + 利用可能ツール
   LLMプロバイダー → OmniDrive: ツール呼び出し指示（CodeAgentにPythonコード作成を依頼）
   ```

3. **ツール実行**
   ```
   OmniDrive → DockerRuntime: Pythonコード実行
   DockerRuntime → OmniDrive: 実行結果
   ```

4. **結果保存**
   ```
   OmniDrive → VectorDB: タスク履歴とコンテキストを保存
   OmniDrive → VCS: コードをコミット（オプション）
   ```

5. **応答**
   ```
   OmniDrive → ユーザー: 実行結果と生成されたコード
   ```

---

## セキュリティ境界

### 信頼境界

```
┌─────────────────────────────────────────┐
│  信頼ゾーン（Trusted Zone）               │
│  ┌──────────────────────────────┐       │
│  │  OmniDrive Core              │       │
│  │  - EventBus                  │       │
│  │  - AgentOrchestrator         │       │
│  │  - StateTracker              │       │
│  └──────────────────────────────┘       │
│                                         │
│  ┌──────────────────────────────┐       │
│  │  Sandboxed Execution         │       │
│  │  - DockerRuntime             │       │
│  │  - Code Execution            │       │
│  └──────────────────────────────┘       │
└─────────────────────────────────────────┘
              ↕ (制御された通信)
┌─────────────────────────────────────────┐
│  非信頼ゾーン（Untrusted Zone）          │
│  - LLMプロバイダー                       │
│  - 外部Webサイト                         │
│  - MCPサーバー（検証済みのみ信頼）        │
└─────────────────────────────────────────┘
```

### セキュリティ制約

1. **サンドボックス分離**
   - すべてのコード実行はDockerコンテナ内
   - ネットワークアクセス制限
   - ファイルシステムアクセス制限

2. **API認証**
   - LLMプロバイダー: APIキー管理
   - VCS: OAuth/個人アクセストークン
   - MCPサーバー: 認証済みサーバーのみ

3. **データ保護**
   - 機密情報のマスキング
   - ログの機密情報除外
   - ベクトルDB暗号化（オプション）

---

## 技術的制約

### プロトコル制約

| 外部システム | プロトコル | 制約 |
|-------------|-----------|------|
| LLMプロバイダー | HTTPS/REST | レート制限、トークン制限 |
| VCS | Git/HTTPS | 認証必須、プッシュ権限 |
| Webサイト | HTTPS | ロボット排除規則遵守 |
| Dockerレジストリ | Docker API | プル制限 |
| MCPサーバー | SSE/stdio | バージョン互換性 |
| VectorDB | Python SDK | ローカルまたはクラウド |

### 依存度マトリクス

| システム | 依存度 | 影響範囲 | フォールバック |
|---------|-------|---------|--------------|
| LLMプロバイダー | 高 | 全機能 | 複数プロバイダー切り替え |
| Dockerレジストリ | 高 | Runtime機能 | ローカルキャッシュ |
| VCS | 中 | CodeAgent | 手動バージョン管理 |
| Webサイト | 中 | BrowserAgent | オフライン動作 |
| MCPサーバー | 低 | 拡張機能 | 機能無効化 |
| VectorDB | 中 | MemorySystem | インメモリフォールバック |

---

## 非機能要件との対応

### REQ-PERF-001: レスポンス時間

**外部システム影響:**
- LLMプロバイダー: 応答時間が最大のボトルネック（1-10秒）
- VectorDB: 検索時間（<100ms目標）
- VCS: クローン/フェッチ時間（プロジェクトサイズ依存）

**対策:**
- LLMレスポンスのストリーミング
- ベクトル検索の最適化
- VCSリポジトリのシャロークローン

### REQ-SEC-001: セキュリティアナライザー

**外部システムリスク:**
- LLMプロバイダー: プロンプトインジェクション
- Webサイト: 悪意あるコンテンツ
- MCPサーバー: 信頼されていないサーバー

**対策:**
- プロンプトサニタイゼーション
- コンテンツスキャン
- MCPサーバーホワイトリスト

### REQ-AVAIL-001: 可用性

**外部システム障害:**
- LLMプロバイダーダウン: 複数プロバイダーでフェイルオーバー
- Dockerレジストリダウン: ローカルキャッシュ使用
- VectorDBダウン: インメモリモード

---

## 将来の拡張性

### 追加予定の外部システム

1. **GraphRAGシステム（Phase 2）**
   - 知識グラフストア（NetworkX, Neo4j）
   - コミュニティ検出サービス

2. **CI/CDシステム（Phase 3）**
   - GitHub Actions
   - GitLab CI
   - Jenkins

3. **モニタリング・ログ（Phase 3）**
   - Datadog
   - Prometheus + Grafana
   - Azure Monitor

4. **通知システム（Phase 3）**
   - Slack
   - Discord
   - メール

---

## Constitutional Compliance

本設計は以下のMUSUBI SDD憲法に準拠：

- ✅ **第1条（ライブラリファースト）**: 外部システム統合は独立ライブラリとして実装
- ✅ **第6条（プロジェクトメモリ）**: `steering/tech.md`に技術スタック定義
- ✅ **第7条（簡潔性ゲート）**: 初期は6つの外部システムのみ（3プロジェクト以内）
- ✅ **第8条（反抽象化）**: LiteLLM等の既存フレームワークを直接使用

---

## 変更履歴

| バージョン | 日付 | 変更内容 | 著者 |
|-----------|------|----------|------|
| 1.0 | 2025-11-17 | 初版作成 | GitHub Copilot |

---

**次のステップ:** C4コンテナ図作成（`design-c4-container.md`）
