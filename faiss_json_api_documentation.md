# Faiss JSON API 詳細ドキュメント

## 概要

Faiss JSON APIは、Facebookが開発したベクトル検索ライブラリ「Faiss」と多言語文章埋め込みモデルを使用して、チャット履歴の意味的検索を提供するFastAPIサーバーです。

## 技術仕様

### 依存関係
```bash
pip install sentence-transformers faiss-cpu fastapi uvicorn
# GPU使用の場合: pip install faiss-gpu
```

### 埋め込みモデル
- **モデル**: `intfloat/multilingual-e5-large`
- **最大シーケンス長**: 1024トークン
- **ベクトル次元**: 1024次元
- **対応言語**: 日本語、英語など多言語対応

### サーバー設定
- **ホスト**: 0.0.0.0
- **ポート**: 8010
- **プロトコル**: HTTP

## データ構造

### ファイル構成
```
chat_histories/
├── {user_id}.json          # チャット履歴データ（JSON形式）
└── index_{user_id}.faiss   # Faissベクトルインデックス
```

### JSON履歴フォーマット
```json
{
  "history": [
    {
      "user_message": "ユーザーの質問内容",
      "ai_message": "AIの回答内容",
      "timestamp": "2024-01-01 12:00:00",
      "source": "removed_text"
    }
  ]
}
```

### removed_text形式
```
2024-01-01 12:00:00 ユーザー: こんにちは
2024-01-01 12:00:01 アシスタント: こんにちは！お元気ですか？
2024-01-01 12:01:00 ユーザー: 元気です
2024-01-01 12:01:01 アシスタント: それは良かったです
```

## API エンドポイント

### 1. 基本履歴登録: POST `/add_db`

**概要**: 通常のhistory形式でチャット履歴を登録

**リクエスト**:
```json
{
  "user": "user_id_string",
  "history": [
    {
      "user_message": "今日の天気はどうですか？",
      "ai_message": "今日は晴れで、気温は25度です。"
    },
    {
      "user_message": "明日はどうでしょう？",
      "ai_message": "明日は雨の予報です。"
    }
  ],
  "text": "",
  "r_num": 0
}
```

**レスポンス**:
```json
{
  "message": "履歴が正常に追加されました",
  "added_count": 2
}
```

**cURLコマンド例**:
```bash
curl -X POST "http://localhost:8010/add_db" \
     -H "Content-Type: application/json" \
     -d '{
       "user": "test_user",
       "history": [
         {
           "user_message": "Hello",
           "ai_message": "Hi there!"
         }
       ],
       "text": "",
       "r_num": 0
     }'
```

### 2. removed_text形式登録: POST `/add_removed_text`

**概要**: タイムスタンプ付きログ形式でチャット履歴を登録

**リクエスト**:
```json
{
  "user": "user_id_string",
  "removed_text": "2024-01-01 12:00:00 ユーザー: 天気について教えて\n2024-01-01 12:00:01 アシスタント: 今日は晴れです。\n2024-01-01 12:01:00 ユーザー: ありがとう\n2024-01-01 12:01:01 アシスタント: どういたしまして！\n",
  "text": "",
  "r_num": 1
}
```

**レスポンス**:
```json
{
  "message": "removed_text形式のデータが正常に追加されました",
  "added_conversations": 2,
  "total_texts_processed": 4,
  "statistics": {
    "user_messages": 2,
    "ai_messages": 2,
    "original_text_length": 150,
    "parsed_conversations": 2
  }
}
```

**Pythonスクリプト例**:
```python
import requests

removed_text = """2024-01-01 12:00:00 ユーザー: プログラミングについて教えて
2024-01-01 12:00:01 アシスタント: プログラミングは論理的思考を鍛える素晴らしい技術です。
2024-01-01 12:01:00 ユーザー: どの言語がおすすめ？
2024-01-01 12:01:01 アシスタント: 初心者にはPythonがおすすめです。"""

response = requests.post("http://localhost:8010/add_removed_text", json={
    "user": "student_001",
    "removed_text": removed_text
})

print(response.json())
```

### 3. バッチ登録: POST `/add_batch_db`

**概要**: 大量の履歴データを効率的に一括登録

**リクエスト**:
```json
{
  "user": "user_id_string",
  "histories": [
    [
      {
        "user_message": "質問1",
        "ai_message": "回答1"
      },
      {
        "user_message": "質問2", 
        "ai_message": "回答2"
      }
    ],
    [
      {
        "user_message": "質問3",
        "ai_message": "回答3"
      }
    ]
  ]
}
```

**レスポンス**:
```json
{
  "message": "バッチ履歴が正常に追加されました",
  "added_conversations": 3,
  "total_texts_processed": 6,
  "batch_count": 2
}
```

### 4. 基本検索: POST `/search_db`

**概要**: 通常の検索（個別メッセージを返却）

**リクエスト**:
```json
{
  "user": "user_id_string",
  "history": [],
  "text": "天気について",
  "r_num": 3
}
```

**レスポンス**:
```json
{
  "result": [
    "今日は晴れで、気温は25度です。",
    "明日は雨の予報です。",
    "天気予報を確認してみましょう。"
  ],
  "message": "検索が完了しました",
  "result_count": 3
}
```

### 5. removed_text形式検索: POST `/search_removed_text`

**概要**: 検索結果をremoved_text形式で返却

**リクエスト**:
```json
{
  "user": "user_id_string", 
  "search_text": "プログラミング学習",
  "r_num": 2,
  "return_format": "removed_text"
}
```

**removed_text形式レスポンス**:
```json
{
  "result": "2024-01-01 12:00:00 ユーザー: プログラミングについて教えて\n2024-01-01 12:00:01 アシスタント: プログラミングは論理的思考を鍛える素晴らしい技術です。\n2024-01-01 12:01:00 ユーザー: どの言語がおすすめ？\n2024-01-01 12:01:01 アシスタント: 初心者にはPythonがおすすめです。",
  "individual_results": [
    "2024-01-01 12:00:00 ユーザー: プログラミングについて教えて\n2024-01-01 12:00:01 アシスタント: プログラミングは論理的思考を鍛える素晴らしい技術です。",
    "2024-01-01 12:01:00 ユーザー: どの言語がおすすめ？\n2024-01-01 12:01:01 アシスタント: 初心者にはPythonがおすすめです。"
  ],
  "message": "removed_text形式での検索が完了しました",
  "result_count": 2,
  "format": "removed_text",
  "search_query": "プログラミング学習"
}
```

**history形式リクエスト**:
```json
{
  "user": "user_id_string",
  "search_text": "プログラミング学習", 
  "r_num": 2,
  "return_format": "history"
}
```

**history形式レスポンス**:
```json
{
  "result": [
    {
      "user_message": "プログラミングについて教えて",
      "ai_message": "プログラミングは論理的思考を鍛える素晴らしい技術です。",
      "timestamp": "2024-01-01 12:00:00",
      "source": "removed_text"
    },
    {
      "user_message": "どの言語がおすすめ？",
      "ai_message": "初心者にはPythonがおすすめです。",
      "timestamp": "2024-01-01 12:01:00",
      "source": "removed_text"
    }
  ],
  "message": "history形式での検索が完了しました",
  "result_count": 2,
  "format": "history",
  "search_query": "プログラミング学習"
}
```

### 6. 統計情報取得: GET `/get_stats/{user_id}`

**概要**: 指定ユーザーのデータベース統計を取得

**リクエスト**:
```bash
curl "http://localhost:8010/get_stats/test_user"
```

**レスポンス**:
```json
{
  "user_id": "test_user",
  "index_exists": true,
  "json_exists": true,
  "conversation_count": 50,
  "vector_count": 100,
  "file_sizes": {
    "json_bytes": 15420,
    "index_bytes": 524288
  },
  "vector_dimension": 1024
}
```

## 使用例とユースケース

### ユースケース1: チャットボットの記憶機能
```python
import requests

# 1. 過去の会話を登録
response = requests.post("http://localhost:8010/add_db", json={
    "user": "customer_123",
    "history": [
        {
            "user_message": "注文状況を教えて",
            "ai_message": "ご注文番号12345は発送済みです。明日お届け予定です。"
        }
    ],
    "text": "",
    "r_num": 0
})

# 2. 関連する過去の会話を検索
search_response = requests.post("http://localhost:8010/search_db", json={
    "user": "customer_123",
    "history": [],
    "text": "注文の件",
    "r_num": 3
})

print("関連する過去の会話:")
for result in search_response.json()["result"]:
    print(f"- {result}")
```

### ユースケース2: サポートログの検索
```python
# removed_text形式でサポートログを登録
support_log = """2024-01-15 10:30:00 ユーザー: ログインできません
2024-01-15 10:30:01 アシスタント: パスワードをリセットしてみてください。
2024-01-15 10:31:00 ユーザー: リセットメールが届きません
2024-01-15 10:31:01 アシスタント: 迷惑メールフォルダもご確認ください。"""

requests.post("http://localhost:8010/add_removed_text", json={
    "user": "support_db",
    "removed_text": support_log
})

# ログイン問題の類似ケースを検索
search_response = requests.post("http://localhost:8010/search_removed_text", json={
    "user": "support_db",
    "search_text": "ログイン エラー",
    "r_num": 5,
    "return_format": "removed_text"
})

print("類似サポートケース:")
print(search_response.json()["result"])
```

### ユースケース3: 学習履歴の管理
```python
# 学習セッションの履歴を登録
learning_sessions = [
    [
        {
            "user_message": "Pythonの基本文法を教えて",
            "ai_message": "Pythonでは変数宣言は不要で、動的型付けです。"
        },
        {
            "user_message": "リストの使い方は？",
            "ai_message": "リストは[]で作成し、append()で要素を追加できます。"
        }
    ],
    [
        {
            "user_message": "関数の定義方法は？",
            "ai_message": "def 関数名():で定義します。"
        }
    ]
]

requests.post("http://localhost:8010/add_batch_db", json={
    "user": "student_456",
    "histories": learning_sessions
})

# 過去の学習内容を検索
requests.post("http://localhost:8010/search_db", json={
    "user": "student_456",
    "history": [],
    "text": "Python リスト",
    "r_num": 3
})
```

## エラーハンドリング

### 一般的なエラーレスポンス形式
```json
{
  "detail": "エラーの詳細メッセージ"
}
```

### エラーコード一覧

| HTTPコード | 説明 | 原因例 |
|------------|------|--------|
| 400 | Bad Request | 必須パラメータ不足、不正な形式 |
| 404 | Not Found | ユーザーデータが存在しない |
| 500 | Internal Server Error | サーバー内部エラー、ファイルI/Oエラー |

### エラー例と対処法

**1. ユーザーIDが空の場合**
```json
{
  "detail": "ユーザーIDが必要です"
}
```
対処法: userフィールドに有効な文字列を設定

**2. データが見つからない場合**
```json
{
  "detail": "ユーザーのインデックスデータが見つかりません"
}
```
対処法: 事前にデータを登録するか、ユーザーIDを確認

**3. 形式エラー**
```json
{
  "detail": "履歴[0]にuser_messageまたはai_messageがありません"
}
```
対処法: historyの各要素にuser_messageとai_messageを含める

## パフォーマンス最適化

### ベストプラクティス

1. **バッチ処理の活用**
   - 大量データ登録時は`/add_batch_db`を使用
   - 1回のリクエストで複数の履歴を処理

2. **適切な検索件数設定**
   - `r_num`は必要最小限に設定
   - デフォルト値（1件）で十分な場合が多い

3. **キャッシュの活用**
   - 同じクエリの検索結果をアプリケーション側でキャッシュ
   - 統計情報は定期的な更新で十分

### パフォーマンス指標

| 操作 | 処理時間目安 | メモリ使用量 |
|------|-------------|-------------|
| 単一履歴登録 | 10-50ms | 低 |
| バッチ登録（100件） | 500ms-2s | 中 |
| 検索（r_num=1） | 5-20ms | 低 |
| 検索（r_num=10） | 10-30ms | 低-中 |

## トラブルシューティング

### よくある問題と解決方法

**Q: 検索結果が期待通りでない**
A: 以下を確認してください：
- 検索テキストが適切か
- データが正しく登録されているか（`/get_stats`で確認）
- ベクトル化が適切に行われているか

**Q: removed_textの解析が失敗する**
A: 形式を確認してください：
```
正しい形式: "2024-01-01 12:00:00 ユーザー: メッセージ"
間違った形式: "ユーザー: メッセージ" (タイムスタンプなし)
```

**Q: メモリ不足エラーが発生する**
A: 対処法：
- バッチサイズを小さくする
- 不要なデータを削除する
- サーバーのメモリを増やす

## 運用監視

### ログ監視ポイント
```bash
# サーバー起動ログの確認
tail -f server.log | grep "Chat message inserted"
tail -f server.log | grep "検索クエリ"
```

### ヘルスチェック
```bash
# サーバー生存確認
curl -I "http://localhost:8010/docs"

# 統計情報による動作確認
curl "http://localhost:8010/get_stats/test_user"
```

### データバックアップ
```bash
# 重要: chat_historiesディレクトリ全体をバックアップ
tar -czf backup_$(date +%Y%m%d).tar.gz chat_histories/
```

## セキュリティ考慮事項

1. **認証・認可**: 本APIには認証機能がありません。プロダクション環境では適切な認証を実装してください。

2. **入力サニタイゼーション**: ユーザー入力は適切にバリデーションされていますが、機密情報の取り扱いには注意してください。

3. **ファイルアクセス**: chat_historiesディレクトリへの適切な権限設定を行ってください。

## 開発環境セットアップ

### 1. 環境構築
```bash
# 仮想環境作成
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# 依存関係インストール
pip install sentence-transformers faiss-cpu fastapi uvicorn
```

### 2. サーバー起動
```bash
python faiss_json_api.py
```

### 3. API仕様確認
ブラウザで `http://localhost:8010/docs` にアクセスしてSwagger UIを確認

## 今後の拡張予定

1. **認証機能**: JWT認証の追加
2. **データ圧縮**: より効率的なストレージ形式
3. **分散処理**: 複数サーバーでの負荷分散
4. **リアルタイム更新**: WebSocketを使用したリアルタイム検索
5. **メトリクス**: Prometheus/Grafanaによる監視

---

**作成日**: 2025年8月4日  
**バージョン**: 1.0  
**対応APIバージョン**: faiss_json_api.py v2025.08.04
