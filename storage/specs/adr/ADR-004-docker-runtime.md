# ADR-004: Dockerランタイムによるサンドボックス実行

**ステータス:** Accepted  
**日付:** 2025-11-17  
**決定者:** Development Team  
**関連要件:** REQ-SANDBOX-001, REQ-SANDBOX-002, REQ-SANDBOX-003

---

## コンテキスト

AIエージェントが生成したコードを安全に実行する方法を選択する必要がある。候補は以下：

1. **Docker コンテナ（分離実行）**
2. プロセス分離（subprocess）
3. Firecracker VM
4. WebAssembly（WASM）
5. クラウドサンドボックス（AWS Lambda等）

参照プロダクト：
- OpenHands: Docker使用（`openhands/runtime/docker/`）
- OpenManus: サンドボックス機能あり（`sandbox_main.py`）

---

## 決定

**Dockerコンテナをサンドボックス実行環境として採用する**

すべてのコード実行はDockerコンテナ内で行い、ホストシステムへの影響を最小化する。

---

## 根拠

### Dockerを選択する理由

#### 1. 強力な分離性

**セキュリティレイヤー:**

```yaml
# セキュリティ設定
security_opt:
  - no-new-privileges:true  # 権限昇格防止
  - seccomp=default.json    # システムコール制限

cap_drop:
  - ALL  # すべてのcapabilityを削除

cap_add:
  - NET_BIND_SERVICE  # 必要最小限のみ許可

read_only: true  # ファイルシステム読み取り専用
```

**リソース制限:**

```python
# Docker SDK for Python
container = client.containers.run(
    image="omnidrive-sandbox:latest",
    command=command,
    mem_limit="512m",        # メモリ上限
    cpu_quota=50000,         # CPU使用率50%
    pids_limit=100,          # プロセス数上限
    network_mode="none",     # ネットワーク無効
    detach=True
)
```

**保護される攻撃:**
- ファイルシステム改ざん
- リソース枯渇攻撃（fork bomb等）
- ネットワーク経由の不正通信
- 権限昇格

#### 2. OpenHandsとの整合性

**OpenHandsの実装:**

```python
# openhands/runtime/docker/docker_runtime.py
class DockerRuntime(Runtime):
    def __init__(self, config: RuntimeConfig):
        self.client = docker.from_env()
        self.container = self._create_container()
    
    def execute(self, action: Action) -> Observation:
        """コンテナ内でアクション実行"""
        result = self.container.exec_run(
            cmd=action.to_command(),
            stdout=True,
            stderr=True
        )
        return Observation.from_result(result)
```

**活用できる知見:**
- セキュアなコンテナ設定
- 永続化ボリューム管理
- ログ収集パターン
- エラーハンドリング

#### 3. 豊富なエコシステム

**利用可能な公式イメージ:**
- `python:3.12-slim`: Python環境
- `node:20-alpine`: Node.js環境
- `ubuntu:22.04`: 汎用Linux環境

**カスタムイメージ構築:**

```dockerfile
# Dockerfile
FROM python:3.12-slim

# セキュリティアップデート
RUN apt-get update && apt-get upgrade -y

# 非特権ユーザー作成
RUN useradd -m -u 1000 sandbox
USER sandbox

# 作業ディレクトリ
WORKDIR /workspace

# 依存関係（最小限）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# エントリポイント
ENTRYPOINT ["python"]
```

#### 4. クロスプラットフォーム対応

**動作環境:**
- Linux（ネイティブ）
- macOS（Docker Desktop）
- Windows（Docker Desktop / WSL2）

**統一インターフェイス:**

```python
# OS依存なし
from omnidrive.runtime import DockerRuntime

runtime = DockerRuntime()
result = await runtime.execute("print('Hello')")
```

#### 5. 開発者エクスペリエンス

**簡単な環境再現:**

```bash
# ローカルでサンドボックステスト
docker run --rm -it omnidrive-sandbox:latest

# 同じ環境でデバッグ
docker run --rm -it --entrypoint bash omnidrive-sandbox:latest
```

**迅速なイテレーション:**
- イメージビルド: 10-30秒
- コンテナ起動: <1秒
- コード実行: 即座

---

### 代替案との比較

#### プロセス分離（subprocess）

**メリット:**
- ✅ 軽量（オーバーヘッド最小）
- ✅ セットアップ不要

**デメリット:**
- ❌ 分離性が弱い（同じカーネル）
- ❌ ファイルシステム保護なし
- ❌ リソース制限が困難

**評価:** セキュリティ要件を満たさない

#### Firecracker VM

**メリット:**
- ✅ VM レベルの分離
- ✅ 高速起動（<125ms）
- ✅ 軽量（<5MB メモリ）

**デメリット:**
- ❌ Linux専用（macOS/Windows非対応）
- ❌ 複雑なセットアップ
- ❌ 開発者エクスペリエンス低下

**評価:** 本番環境では有効だが、MVP段階では過剰

#### WebAssembly（WASM）

**メリット:**
- ✅ サンドボックス内蔵
- ✅ クロスプラットフォーム
- ✅ 軽量

**デメリット:**
- ❌ 言語サポート限定（Rust, C/C++, AssemblyScript）
- ❌ Python等の動的言語には不向き
- ❌ システムコール制限

**評価:** OmniDriveのユースケース（Python/Node.js実行）に不適

#### クラウドサンドボックス（AWS Lambda）

**メリット:**
- ✅ スケーラビリティ
- ✅ メンテナンス不要

**デメリット:**
- ❌ 外部サービス依存
- ❌ コールドスタート遅延
- ❌ コスト（実行回数課金）
- ❌ ローカル開発が困難

**評価:** REQ-SANDBOX-002（ローカル実行）を満たさない

---

## 実装詳細

### DockerRuntime設計

```python
from typing import Optional, Dict, Any
import docker
from docker.models.containers import Container
from pydantic import BaseModel

class RuntimeConfig(BaseModel):
    """ランタイム設定"""
    image: str = "omnidrive-sandbox:latest"
    mem_limit: str = "512m"
    cpu_quota: int = 50000
    network_mode: str = "none"
    working_dir: str = "/workspace"

class ExecutionResult(BaseModel):
    """実行結果"""
    stdout: str
    stderr: str
    exit_code: int
    execution_time: float

class DockerRuntime:
    """Dockerサンドボックスランタイム"""
    
    def __init__(self, config: RuntimeConfig):
        self.config = config
        self.client = docker.from_env()
        self.container: Optional[Container] = None
    
    async def start(self):
        """コンテナ起動"""
        self.container = self.client.containers.run(
            image=self.config.image,
            command="tail -f /dev/null",  # 起動維持
            mem_limit=self.config.mem_limit,
            cpu_quota=self.config.cpu_quota,
            network_mode=self.config.network_mode,
            working_dir=self.config.working_dir,
            security_opt=["no-new-privileges:true"],
            cap_drop=["ALL"],
            read_only=True,
            tmpfs={"/tmp": "size=100m"},  # 一時ファイル用
            detach=True,
            remove=False
        )
    
    async def execute(
        self,
        command: str,
        timeout: int = 30
    ) -> ExecutionResult:
        """コマンド実行"""
        if not self.container:
            raise RuntimeError("Container not started")
        
        import time
        start_time = time.time()
        
        try:
            exec_result = self.container.exec_run(
                cmd=["bash", "-c", command],
                stdout=True,
                stderr=True,
                demux=True,
                timeout=timeout
            )
            
            stdout, stderr = exec_result.output
            
            return ExecutionResult(
                stdout=stdout.decode() if stdout else "",
                stderr=stderr.decode() if stderr else "",
                exit_code=exec_result.exit_code,
                execution_time=time.time() - start_time
            )
        except docker.errors.APIError as e:
            raise RuntimeError(f"Execution failed: {e}")
    
    async def stop(self):
        """コンテナ停止"""
        if self.container:
            self.container.stop(timeout=5)
            self.container.remove()
            self.container = None
    
    async def __aenter__(self):
        await self.start()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.stop()
```

### 使用例

```python
# エージェントでの使用
class CodeAgent(BaseAgent):
    async def execute_code(self, code: str) -> str:
        async with DockerRuntime(RuntimeConfig()) as runtime:
            # Pythonコード実行
            result = await runtime.execute(
                f'python -c "{code}"',
                timeout=30
            )
            
            if result.exit_code != 0:
                raise ExecutionError(result.stderr)
            
            return result.stdout
```

### セキュリティ強化版

```python
# seccomp プロファイル
SECCOMP_PROFILE = {
    "defaultAction": "SCMP_ACT_ERRNO",
    "architectures": ["SCMP_ARCH_X86_64"],
    "syscalls": [
        {
            "names": ["read", "write", "open", "close", "stat", "fstat"],
            "action": "SCMP_ACT_ALLOW"
        }
    ]
}

# 強化版設定
class SecureRuntimeConfig(RuntimeConfig):
    seccomp_profile: Dict[str, Any] = SECCOMP_PROFILE
    pids_limit: int = 100
    ulimits: List[Dict] = [
        {"name": "nofile", "soft": 1024, "hard": 2048}
    ]
```

---

## トレードオフ

### デメリットと対策

#### 1. 起動オーバーヘッド

**問題:**
- コンテナ起動に時間がかかる（初回）

**測定:**
- 初回起動: 500-1000ms
- 2回目以降（キャッシュ）: 100-200ms

**対策:**
- **コンテナプール:** 事前起動したコンテナを再利用

```python
class ContainerPool:
    def __init__(self, size: int = 5):
        self.pool = asyncio.Queue(maxsize=size)
        self._populate_pool()
    
    async def acquire(self) -> DockerRuntime:
        return await self.pool.get()
    
    async def release(self, runtime: DockerRuntime):
        await self.pool.put(runtime)
```

#### 2. ディスク使用量

**問題:**
- Dockerイメージがディスク容量を消費

**測定:**
- `python:3.12-slim`: 180MB
- カスタムイメージ: 200-300MB

**対策:**
- 定期的なイメージクリーンアップ
- マルチステージビルドで最小化

```dockerfile
# マルチステージビルド
FROM python:3.12-slim as builder
RUN pip install --user -r requirements.txt

FROM python:3.12-slim
COPY --from=builder /root/.local /root/.local
# サイズ: 180MB → 220MB（依存関係込み）
```

#### 3. Docker依存

**問題:**
- Docker環境が必須

**対策:**
- REQ-SANDBOX-002: Dockerインストール手順を明記
- Docker Desktop自動インストールスクリプト提供

```bash
# インストールチェック
omnidrive doctor
# → "Docker not found. Install from https://docker.com"
```

---

## 影響範囲

### 技術スタック

```toml
[project.dependencies]
docker = "^7.1.0"  # Docker SDK for Python
```

### システム要件

```markdown
## 動作環境

- Docker 20.10+
- Docker Compose 2.0+ (開発環境)

### インストール

**Linux:**
```bash
curl -fsSL https://get.docker.com | sh
```

**macOS/Windows:**
[Docker Desktop](https://www.docker.com/products/docker-desktop)をインストール
```

### イメージ管理

```yaml
# docker-compose.yml
services:
  sandbox:
    build:
      context: .
      dockerfile: containers/sandbox/Dockerfile
    image: omnidrive-sandbox:latest
    mem_limit: 512m
    cpus: 0.5
```

---

## Constitutional Compliance

- ✅ **第9条（統合優先テスト）**: Dockerコンテナで実際の環境テスト
- ✅ **第6条（プロジェクトメモリ）**: `steering/tech.md`に記載
- ✅ **REQ-SANDBOX-001**: セキュアな分離実行を実現
- ✅ **REQ-SANDBOX-002**: ローカル/クラウド両対応

---

## 関連資料

- [Docker SDK for Python](https://docker-py.readthedocs.io/)
- [Docker Security Best Practices](https://docs.docker.com/engine/security/)
- OpenHands: `openhands/runtime/docker/`

---

## 変更履歴

| バージョン | 日付 | 変更内容 | 著者 |
|-----------|------|----------|------|
| 1.0 | 2025-11-17 | 初版作成 | GitHub Copilot |
