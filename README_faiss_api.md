# Faiss JSON API - Quick Start Guide

## 概要

Faiss JSON APIは、Facebookが開発したベクトル検索ライブラリ「Faiss」と多言語文章埋め込みモデルを使用して、チャット履歴の意味的検索を提供するFastAPIサーバーです。

## インストールと起動

```bash
# 依存関係のインストール
pip install sentence-transformers faiss-cpu fastapi uvicorn

# サーバー起動
python faiss_json_api.py
```

サーバーは `http://localhost:8010` で起動します。

## 基本的な使い方

### 1. 履歴の登録

```bash
curl -X POST "http://localhost:8010/add_db" \
     -H "Content-Type: application/json" \
     -d '{
       "user": "test_user",
       "history": [
         {
           "user_message": "今日の天気はどう？",
           "ai_message": "今日は晴れです。"
         }
       ],
       "text": "",
       "r_num": 0
     }'
```

### 2. 検索

```bash
curl -X POST "http://localhost:8010/search_db" \
     -H "Content-Type: application/json" \
     -d '{
       "user": "test_user",
       "history": [],
       "text": "天気について",
       "r_num": 3
     }'
```

### 3. removed_text形式での登録

```bash
curl -X POST "http://localhost:8010/add_removed_text" \
     -H "Content-Type: application/json" \
     -d '{
       "user": "test_user",
       "removed_text": "2024-01-01 12:00:00 ユーザー: こんにちは\n2024-01-01 12:00:01 アシスタント: こんにちは！\n"
     }'
```

### 4. removed_text形式での検索

```bash
curl -X POST "http://localhost:8010/search_removed_text" \
     -H "Content-Type: application/json" \
     -d '{
       "user": "test_user",
       "search_text": "挨拶",
       "r_num": 2,
       "return_format": "removed_text"
     }'
```

## 主要エンドポイント

| エンドポイント | メソッド | 説明 |
|---------------|----------|------|
| `/add_db` | POST | 通常の履歴登録 |
| `/add_removed_text` | POST | removed_text形式の登録 |
| `/add_batch_db` | POST | バッチ登録 |
| `/search_db` | POST | 通常の検索 |
| `/search_removed_text` | POST | removed_text形式検索 |
| `/get_stats/{user_id}` | GET | 統計情報取得 |

## データ形式

### history形式
```json
{
  "user_message": "ユーザーの質問",
  "ai_message": "AIの回答",
  "timestamp": "2024-01-01 12:00:00"
}
```

### removed_text形式
```
2024-01-01 12:00:00 ユーザー: 質問内容
2024-01-01 12:00:01 アシスタント: 回答内容
```

## Pythonでの使用例

```python
import requests

# 履歴登録
response = requests.post("http://localhost:8010/add_db", json={
    "user": "python_user",
    "history": [
        {
            "user_message": "Pythonとは？",
            "ai_message": "Pythonはプログラミング言語です。"
        }
    ],
    "text": "",
    "r_num": 0
})

# 検索
search_response = requests.post("http://localhost:8010/search_db", json={
    "user": "python_user",
    "history": [],
    "text": "プログラミング",
    "r_num": 2
})

print(search_response.json())
```

## API仕様書

詳細なAPI仕様は `http://localhost:8010/docs` でSwagger UIとして確認できます。

## 詳細ドキュメント

詳細な使用方法は [faiss_json_api_documentation.md](./faiss_json_api_documentation.md) を参照してください。
