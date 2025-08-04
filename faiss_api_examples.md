# Faiss JSON API 使用例集

## 目次

1. [基本的な使用例](#基本的な使用例)
2. [removed_text形式の活用](#removed_text形式の活用)
3. [バッチ処理の活用](#バッチ処理の活用)
4. [実用的なユースケース](#実用的なユースケース)
5. [エラーハンドリング](#エラーハンドリング)
6. [パフォーマンス最適化](#パフォーマンス最適化)

## 基本的な使用例

### シンプルな会話の登録と検索

```python
import requests

BASE_URL = "http://localhost:8010"

# 1. 基本的な会話を登録
def register_conversation():
    response = requests.post(f"{BASE_URL}/add_db", json={
        "user": "example_user",
        "history": [
            {
                "user_message": "おはようございます",
                "ai_message": "おはようございます！今日も一日頑張りましょう。"
            },
            {
                "user_message": "今日の予定を教えて",
                "ai_message": "今日は会議が2つと、資料作成があります。"
            }
        ],
        "text": "",
        "r_num": 0
    })
    print("登録結果:", response.json())

# 2. 関連する会話を検索
def search_conversation():
    response = requests.post(f"{BASE_URL}/search_db", json={
        "user": "example_user",
        "history": [],
        "text": "挨拶",
        "r_num": 3
    })
    print("検索結果:", response.json())

# 実行
register_conversation()
search_conversation()
```

### 統計情報の確認

```python
def check_stats():
    response = requests.get(f"{BASE_URL}/get_stats/example_user")
    stats = response.json()
    
    print(f"ユーザー: {stats['user_id']}")
    print(f"会話数: {stats['conversation_count']}")
    print(f"ベクトル数: {stats['vector_count']}")
    print(f"JSONファイルサイズ: {stats['file_sizes'].get('json_bytes', 0)} bytes")
    print(f"インデックスファイルサイズ: {stats['file_sizes'].get('index_bytes', 0)} bytes")

check_stats()
```

## removed_text形式の活用

### チャットログの直接登録

```python
def register_chat_log():
    # 実際のチャットログ形式
    chat_log = """2024-01-15 09:00:00 ユーザー: システムにログインできません
2024-01-15 09:00:01 アシスタント: パスワードを確認してください。大文字小文字は区別されます。
2024-01-15 09:01:00 ユーザー: パスワードは正しいです
2024-01-15 09:01:01 アシスタント: ブラウザのキャッシュをクリアして再試行してください。
2024-01-15 09:02:00 ユーザー: それでも解決しません
2024-01-15 09:02:01 アシスタント: システム管理者に連絡いたします。"""

    response = requests.post(f"{BASE_URL}/add_removed_text", json={
        "user": "support_log",
        "removed_text": chat_log
    })
    print("ログ登録結果:", response.json())

# removed_text形式で検索
def search_support_cases():
    response = requests.post(f"{BASE_URL}/search_removed_text", json={
        "user": "support_log",
        "search_text": "ログイン問題",
        "r_num": 2,
        "return_format": "removed_text"
    })
    
    result = response.json()
    print("類似サポートケース:")
    print(result["result"])

register_chat_log()
search_support_cases()
```

### ログ形式の相互変換

```python
def demonstrate_format_conversion():
    # removed_text形式で登録
    removed_text = """2024-01-20 14:30:00 ユーザー: APIの使い方を教えて
2024-01-20 14:30:01 アシスタント: REST APIの基本的な使い方をご説明します。"""

    # removed_text形式で登録
    requests.post(f"{BASE_URL}/add_removed_text", json={
        "user": "format_demo",
        "removed_text": removed_text
    })

    # history形式で検索結果を取得
    history_response = requests.post(f"{BASE_URL}/search_removed_text", json={
        "user": "format_demo",
        "search_text": "API",
        "r_num": 1,
        "return_format": "history"
    })

    # removed_text形式で検索結果を取得
    removed_response = requests.post(f"{BASE_URL}/search_removed_text", json={
        "user": "format_demo",
        "search_text": "API", 
        "r_num": 1,
        "return_format": "removed_text"
    })

    print("History形式の結果:")
    print(history_response.json()["result"])
    print("\nRemoved_text形式の結果:")
    print(removed_response.json()["result"])

demonstrate_format_conversion()
```

## バッチ処理の活用

### 大量データの効率的な登録

```python
def batch_register_learning_data():
    # 学習データを複数のバッチに分けて登録
    learning_batches = [
        # Python基礎バッチ
        [
            {
                "user_message": "Pythonの変数について教えて",
                "ai_message": "Pythonでは変数の型宣言は不要です。動的に型が決まります。"
            },
            {
                "user_message": "リストの使い方は？",
                "ai_message": "リストは[]で作成し、append()で要素追加、pop()で削除できます。"
            }
        ],
        # Web開発バッチ
        [
            {
                "user_message": "FastAPIとは何ですか？",
                "ai_message": "FastAPIは高性能なPython WebフレームワークでAPIを簡単に作れます。"
            },
            {
                "user_message": "SQLAlchemyの使い方は？",
                "ai_message": "SQLAlchemyはPythonのORMで、データベース操作を簡素化します。"
            }
        ],
        # データサイエンスバッチ
        [
            {
                "user_message": "pandasでCSVを読み込むには？",
                "ai_message": "pd.read_csv('ファイル名.csv')でCSVファイルを読み込めます。"
            }
        ]
    ]

    response = requests.post(f"{BASE_URL}/add_batch_db", json={
        "user": "learning_system",
        "histories": learning_batches
    })
    
    print("バッチ登録結果:")
    print(f"追加された会話数: {response.json()['added_conversations']}")
    print(f"処理されたテキスト数: {response.json()['total_texts_processed']}")
    print(f"バッチ数: {response.json()['batch_count']}")

batch_register_learning_data()
```

## 実用的なユースケース

### 1. カスタマーサポートシステム

```python
class CustomerSupportSystem:
    def __init__(self, base_url="http://localhost:8010"):
        self.base_url = base_url
        self.support_user = "customer_support"

    def register_support_case(self, customer_id, conversation):
        """サポートケースを登録"""
        response = requests.post(f"{self.base_url}/add_db", json={
            "user": f"{self.support_user}_{customer_id}",
            "history": conversation,
            "text": "",
            "r_num": 0
        })
        return response.json()

    def find_similar_cases(self, issue_description, max_results=5):
        """類似のサポートケースを検索"""
        response = requests.post(f"{self.base_url}/search_db", json={
            "user": self.support_user,
            "history": [],
            "text": issue_description,
            "r_num": max_results
        })
        return response.json()

    def register_bulk_support_logs(self, log_file_content):
        """サポートログを一括登録"""
        response = requests.post(f"{self.base_url}/add_removed_text", json={
            "user": self.support_user,
            "removed_text": log_file_content
        })
        return response.json()

# 使用例
support = CustomerSupportSystem()

# サポートケース登録
case = [
    {
        "user_message": "商品が届かない",
        "ai_message": "配送状況を確認いたします。追跡番号はお分かりですか？"
    },
    {
        "user_message": "追跡番号は ABC123です",
        "ai_message": "確認しました。現在配送中で、明日到着予定です。"
    }
]

support.register_support_case("CUST001", case)

# 類似ケース検索
similar_cases = support.find_similar_cases("商品 配送 遅延")
print("類似ケース:", similar_cases)
```

### 2. 学習管理システム

```python
class LearningManagementSystem:
    def __init__(self, base_url="http://localhost:8010"):
        self.base_url = base_url

    def register_student_session(self, student_id, session_data):
        """学生の学習セッションを登録"""
        response = requests.post(f"{self.base_url}/add_db", json={
            "user": f"student_{student_id}",
            "history": session_data,
            "text": "",
            "r_num": 0
        })
        return response.json()

    def find_relevant_materials(self, student_id, topic, max_results=3):
        """関連する学習資料を検索"""
        response = requests.post(f"{self.base_url}/search_db", json={
            "user": f"student_{student_id}",
            "history": [],
            "text": topic,
            "r_num": max_results
        })
        return response.json()

    def get_learning_progress(self, student_id):
        """学習進捗を取得"""
        response = requests.get(f"{self.base_url}/get_stats/student_{student_id}")
        return response.json()

# 使用例
lms = LearningManagementSystem()

# 学習セッション登録
session = [
    {
        "user_message": "機械学習のアルゴリズムを教えて",
        "ai_message": "機械学習には教師あり学習、教師なし学習、強化学習があります。"
    },
    {
        "user_message": "線形回帰について詳しく",
        "ai_message": "線形回帰は最もシンプルな教師あり学習で、連続値を予測します。"
    }
]

lms.register_student_session("STU001", session)

# 関連資料検索
materials = lms.find_relevant_materials("STU001", "回帰分析")
print("関連資料:", materials)

# 進捗確認
progress = lms.get_learning_progress("STU001")
print("学習進捗:", progress)
```

### 3. 知識ベースシステム

```python
class KnowledgeBaseSystem:
    def __init__(self, base_url="http://localhost:8010"):
        self.base_url = base_url
        self.kb_user = "knowledge_base"

    def add_knowledge_from_faq(self, faq_data):
        """FAQ形式の知識を追加"""
        knowledge_entries = []
        for faq in faq_data:
            knowledge_entries.append({
                "user_message": faq["question"],
                "ai_message": faq["answer"]
            })
        
        response = requests.post(f"{self.base_url}/add_db", json={
            "user": self.kb_user,
            "history": knowledge_entries,
            "text": "",
            "r_num": 0
        })
        return response.json()

    def search_knowledge(self, query, max_results=5, format_type="history"):
        """知識ベースを検索"""
        if format_type == "removed_text":
            response = requests.post(f"{self.base_url}/search_removed_text", json={
                "user": self.kb_user,
                "search_text": query,
                "r_num": max_results,
                "return_format": "removed_text"
            })
        else:
            response = requests.post(f"{self.base_url}/search_db", json={
                "user": self.kb_user,
                "history": [],
                "text": query,
                "r_num": max_results
            })
        return response.json()

# 使用例
kb = KnowledgeBaseSystem()

# FAQ知識の追加
faq_data = [
    {
        "question": "パスワードを忘れた場合の対処法",
        "answer": "ログイン画面の「パスワードを忘れた」リンクをクリックして、メールアドレスを入力してください。"
    },
    {
        "question": "アカウントロック時の解除方法",
        "answer": "管理者に連絡するか、24時間待つとロックが自動解除されます。"
    }
]

kb.add_knowledge_from_faq(faq_data)

# 知識検索
result = kb.search_knowledge("パスワード リセット")
print("検索結果:", result)
```

## エラーハンドリング

### 堅牢なエラーハンドリングの実装

```python
import requests
from requests.exceptions import RequestException, ConnectionError, Timeout

class FaissAPIClient:
    def __init__(self, base_url="http://localhost:8010", timeout=30):
        self.base_url = base_url
        self.timeout = timeout

    def safe_request(self, method, endpoint, **kwargs):
        """安全なリクエスト実行"""
        try:
            url = f"{self.base_url}{endpoint}"
            response = requests.request(method, url, timeout=self.timeout, **kwargs)
            
            # HTTPエラーをチェック
            response.raise_for_status()
            
            return {"success": True, "data": response.json()}
            
        except ConnectionError:
            return {"success": False, "error": "APIサーバーに接続できません"}
        except Timeout:
            return {"success": False, "error": "リクエストがタイムアウトしました"}
        except requests.exceptions.HTTPError as e:
            if response.status_code == 404:
                return {"success": False, "error": "データが見つかりません"}
            elif response.status_code == 400:
                return {"success": False, "error": f"リクエストエラー: {response.json().get('detail', '不明なエラー')}"}
            else:
                return {"success": False, "error": f"HTTPエラー: {e}"}
        except Exception as e:
            return {"success": False, "error": f"予期しないエラー: {str(e)}"}

    def add_conversation(self, user_id, history):
        """会話追加（エラーハンドリング付き）"""
        result = self.safe_request("POST", "/add_db", json={
            "user": user_id,
            "history": history,
            "text": "",
            "r_num": 0
        })
        
        if result["success"]:
            print(f"会話追加成功: {result['data']['added_count']}件")
        else:
            print(f"会話追加失敗: {result['error']}")
        
        return result

    def search_conversation(self, user_id, query, max_results=3):
        """会話検索（エラーハンドリング付き）"""
        result = self.safe_request("POST", "/search_db", json={
            "user": user_id,
            "history": [],
            "text": query,
            "r_num": max_results
        })
        
        if result["success"]:
            search_data = result["data"]
            print(f"検索成功: {search_data['result_count']}件見つかりました")
            return search_data["result"]
        else:
            print(f"検索失敗: {result['error']}")
            return []

# 使用例
client = FaissAPIClient()

# エラーケースのテスト
print("=== 正常ケース ===")
client.add_conversation("test_user", [
    {"user_message": "テスト", "ai_message": "テスト回答"}
])

print("\n=== 存在しないユーザーでの検索 ===")
client.search_conversation("nonexistent_user", "テスト")

print("\n=== 不正なデータ形式 ===")
result = client.safe_request("POST", "/add_db", json={
    "user": "test_user",
    "history": [{"invalid": "data"}],  # 不正な形式
    "text": "",
    "r_num": 0
})
print(f"不正データ結果: {result}")
```

## パフォーマンス最適化

### 効率的なデータ操作

```python
import time
import threading
from concurrent.futures import ThreadPoolExecutor

class OptimizedFaissClient:
    def __init__(self, base_url="http://localhost:8010"):
        self.base_url = base_url
        self.session = requests.Session()

    def batch_operations(self, operations):
        """複数操作の並列実行"""
        def execute_operation(operation):
            start_time = time.time()
            
            if operation["type"] == "add":
                response = self.session.post(f"{self.base_url}/add_db", 
                                           json=operation["data"])
            elif operation["type"] == "search":
                response = self.session.post(f"{self.base_url}/search_db", 
                                           json=operation["data"])
            
            end_time = time.time()
            return {
                "operation": operation["type"],
                "user": operation["data"]["user"],
                "time": end_time - start_time,
                "result": response.json()
            }

        # 並列実行
        with ThreadPoolExecutor(max_workers=5) as executor:
            results = list(executor.map(execute_operation, operations))
        
        return results

    def performance_test(self, user_id, num_operations=10):
        """パフォーマンステスト"""
        operations = []
        
        # 登録操作
        for i in range(num_operations):
            operations.append({
                "type": "add",
                "data": {
                    "user": f"{user_id}_{i}",
                    "history": [
                        {
                            "user_message": f"質問{i}",
                            "ai_message": f"回答{i}"
                        }
                    ],
                    "text": "",
                    "r_num": 0
                }
            })
        
        # 検索操作
        for i in range(num_operations):
            operations.append({
                "type": "search",
                "data": {
                    "user": f"{user_id}_{i}",
                    "history": [],
                    "text": f"質問{i}",
                    "r_num": 3
                }
            })

        print(f"=== パフォーマンステスト開始: {len(operations)}操作 ===")
        start_time = time.time()
        
        results = self.batch_operations(operations)
        
        end_time = time.time()
        
        # 結果分析
        add_times = [r["time"] for r in results if r["operation"] == "add"]
        search_times = [r["time"] for r in results if r["operation"] == "search"]
        
        print(f"総実行時間: {end_time - start_time:.2f}秒")
        print(f"登録操作平均時間: {sum(add_times)/len(add_times):.3f}秒")
        print(f"検索操作平均時間: {sum(search_times)/len(search_times):.3f}秒")
        
        return results

# 使用例
optimizer = OptimizedFaissClient()
performance_results = optimizer.performance_test("perf_test", 5)
```

### メモリ効率的な大量データ処理

```python
def process_large_dataset(file_path, batch_size=100):
    """大量データの効率的な処理"""
    
    def read_data_in_chunks(file_path, chunk_size):
        """ファイルをチャンクごとに読み込み"""
        with open(file_path, 'r', encoding='utf-8') as f:
            chunk = []
            for line in f:
                chunk.append(line.strip())
                if len(chunk) >= chunk_size:
                    yield chunk
                    chunk = []
            if chunk:
                yield chunk

    def convert_to_history(lines):
        """行データをhistory形式に変換"""
        history = []
        for i in range(0, len(lines), 2):
            if i + 1 < len(lines):
                history.append({
                    "user_message": lines[i],
                    "ai_message": lines[i + 1]
                })
        return history

    # データを分割して処理
    total_processed = 0
    for chunk_num, chunk in enumerate(read_data_in_chunks(file_path, batch_size * 2)):
        history_data = convert_to_history(chunk)
        
        if history_data:
            response = requests.post("http://localhost:8010/add_db", json={
                "user": "large_dataset",
                "history": history_data,
                "text": "",
                "r_num": 0
            })
            
            if response.status_code == 200:
                added = response.json().get("added_count", 0)
                total_processed += added
                print(f"チャンク {chunk_num + 1}: {added}件追加 (累計: {total_processed}件)")
            else:
                print(f"チャンク {chunk_num + 1}の処理でエラー: {response.text}")
    
    print(f"処理完了: 総計 {total_processed}件のデータを追加")

# 使用例（大きなデータセットがある場合）
# process_large_dataset("large_conversation_data.txt", batch_size=50)
```

## まとめ

この使用例集では、Faiss JSON APIの様々な活用方法を紹介しました：

1. **基本操作**: シンプルな登録・検索パターン
2. **removed_text形式**: ログ形式データの効率的な処理
3. **バッチ処理**: 大量データの一括操作
4. **実用システム**: サポート、学習管理、知識ベースシステム
5. **エラーハンドリング**: 堅牢なアプリケーション開発
6. **パフォーマンス最適化**: 効率的なデータ処理

これらの例を参考に、あなたのユースケースに適した実装を行ってください。
