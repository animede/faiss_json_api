# -*- coding: utf-8 -*-
"""
Faiss JSON API - チャット履歴のベクトル検索API

【改善履歴】2025/08/04
- エラーハンドリング強化: 詳細なバリデーションとエラーメッセージ
- バッチ処理機能追加: 大量履歴の効率的な一括登録
- 統計情報取得機能: データベース状態の可視化
- UTF-8エンコーディング対応: 日本語テキストの安全な処理
- removed_text形式データ登録: タイムスタンプ付き会話ログの直接登録機能
- removed_text形式検索: 検索結果をタイムスタンプ付きログ形式で返却
"""

from sentence_transformers import SentenceTransformer
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import faiss
import json
import os

os.makedirs("chat_histories", exist_ok=True)

# embeddingsモデルのロード
model = SentenceTransformer("intfloat/multilingual-e5-large")
model.max_seq_length = 1024

dim = 1024

app = FastAPI()

# 埋め込みベクトルへ変換
def to_emb(model, text):
    return model.encode(text, normalize_embeddings=True)

# removed_text形式を解析してhistory形式に変換
def parse_removed_text(removed_text: str):
    """
    removed_text形式 "2024-01-01 12:00:00 ユーザー: メッセージ\n2024-01-01 12:00:01 アシスタント: 回答\n"
    を history形式 [{"user_message": "メッセージ", "ai_message": "回答", "timestamp": "2024-01-01 12:00:00"}] に変換
    """
    lines = removed_text.strip().split('\n')
    conversations = []
    current_conversation = {}
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # タイムスタンプとロール、メッセージを分離
        # 形式: "2024-01-01 12:00:00 ユーザー: メッセージ" または "2024-01-01 12:00:00 アシスタント: 回答"
        try:
            # タイムスタンプ部分（日付 時刻）を抽出
            parts = line.split(' ')
            if len(parts) < 3:
                continue
                
            # タイムスタンプ（日付 時刻）を結合
            timestamp = f"{parts[0]} {parts[1]}"
            
            # ロールとメッセージ部分を取得
            role_and_message = ' '.join(parts[2:])
            
            if 'ユーザー:' in role_and_message:
                message = role_and_message.split('ユーザー:', 1)[1].strip()
                current_conversation['user_message'] = message
                current_conversation['timestamp'] = timestamp
            elif 'アシスタント:' in role_and_message:
                message = role_and_message.split('アシスタント:', 1)[1].strip()
                current_conversation['ai_message'] = message
                
                # ユーザーメッセージとアシスタントメッセージが揃ったら会話として追加
                if 'user_message' in current_conversation and 'ai_message' in current_conversation:
                    conversations.append(current_conversation.copy())
                    current_conversation = {}
                    
        except Exception as e:
            print(f"行の解析中にエラー: {line}, エラー: {e}")
            continue
    
    return conversations

# history形式をremoved_text形式に変換
def format_to_removed_text(history_data):
    """
    history形式のデータをremoved_text形式に変換
    history_data: {"user_message": "...", "ai_message": "...", "timestamp": "..."}
    戻り値: "2024-01-01 12:00:00 ユーザー: メッセージ\n2024-01-01 12:00:01 アシスタント: 回答\n"
    """
    removed_text = ""
    timestamp = history_data.get("timestamp", "")
    
    if not timestamp:
        # タイムスタンプがない場合は現在時刻を使用
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # ユーザーメッセージを追加
    user_message = history_data.get("user_message", "")
    if user_message:
        removed_text += f"{timestamp} ユーザー: {user_message}\n"
    
    # アシスタントメッセージを追加（タイムスタンプを1秒後に設定）
    ai_message = history_data.get("ai_message", "")
    if ai_message:
        # タイムスタンプから1秒後を計算
        try:
            from datetime import datetime, timedelta
            dt = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
            ai_timestamp = (dt + timedelta(seconds=1)).strftime("%Y-%m-%d %H:%M:%S")
        except:
            ai_timestamp = timestamp
        removed_text += f"{ai_timestamp} アシスタント: {ai_message}\n"
    
    return removed_text

class Query(BaseModel):
    user: str
    history: list
    text: str
    r_num: int

# バッチ処理用のモデル
class BatchQuery(BaseModel):
    user: str
    histories: list  # 複数の履歴を受け取る
    text: str = ""
    r_num: int = 1

# removed_text形式データ用のモデル
class RemovedTextQuery(BaseModel):
    user: str
    removed_text: str  # "2024-01-01 12:00:00 ユーザー: メッセージ\n2024-01-01 12:00:01 アシスタント: 回答\n" 形式
    text: str = ""
    r_num: int = 1

# removed_text検索用のモデル
class RemovedTextSearchQuery(BaseModel):
    user: str
    search_text: str  # 検索したいテキスト
    r_num: int = 1
    return_format: str = "removed_text"  # "removed_text" または "history"

# 履歴とindexの追加
@app.post("/add_db")
async def add_db(query: Query):
    try:
        # 入力バリデーション
        if not query.user or not query.user.strip():
            raise HTTPException(status_code=400, detail="ユーザーIDが必要です")
        
        if not query.history or len(query.history) == 0:
            raise HTTPException(status_code=400, detail="履歴データが必要です")
        
        # 履歴データの形式チェック
        for i, hist in enumerate(query.history):
            if not isinstance(hist, dict):
                raise HTTPException(status_code=400, detail=f"履歴[{i}]の形式が不正です")
            if "user_message" not in hist or "ai_message" not in hist:
                raise HTTPException(status_code=400, detail=f"履歴[{i}]にuser_messageまたはai_messageがありません")
        
        index_name = "chat_histories/index_"+ query.user +".faiss"
        filename = "chat_histories/"+ query.user +".json"

        # 既にファイルがあるならそのままロード 無ければ新規作成
        if os.path.isfile(index_name):
            try:
                index = faiss.read_index(index_name)
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Faissインデックスの読み込みに失敗: {str(e)}")
        else:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    d = {"history": []}
                    json.dump(d, f, indent=4, ensure_ascii=False)
                index = faiss.IndexFlatL2(dim)
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"新規ファイル作成に失敗: {str(e)}")

        print(query.history)
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                d = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise HTTPException(status_code=500, detail=f"履歴ファイルの読み込みに失敗: {str(e)}")
        
        # jsonに履歴を追加
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                for i in range(len(query.history)):
                    d["history"].append(query.history[i])
                json.dump(d, f, indent=4, ensure_ascii=False)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"履歴ファイルの更新に失敗: {str(e)}")

        # 履歴をベクトルへ変換しindexに追加
        try:
            # テキストデータを準備
            texts = []
            for hist in query.history:
                texts.append(hist["user_message"])
                texts.append(hist["ai_message"])
            
            embeds_array = to_emb(model, texts)
            index.add(embeds_array)
            faiss.write_index(index, index_name)
            print("Chat message inserted.")
            
            return {"message": "履歴が正常に追加されました", "added_count": len(query.history)}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"ベクトル化またはインデックス更新に失敗: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"予期しないエラー: {str(e)}")

# 検索
@app.post("/search_db")
async def search_db(query: Query):
    try:
        # 入力バリデーション
        if not query.user or not query.user.strip():
            raise HTTPException(status_code=400, detail="ユーザーIDが必要です")
        
        if not query.text or not query.text.strip():
            raise HTTPException(status_code=400, detail="検索テキストが必要です")
        
        index_name = "chat_histories/index_"+ query.user +".faiss"
        filename = "chat_histories/"+ query.user +".json"
        
        # ファイル存在チェック
        if not os.path.exists(index_name):
            raise HTTPException(status_code=404, detail="ユーザーのインデックスデータが見つかりません")
        
        if not os.path.exists(filename):
            raise HTTPException(status_code=404, detail="ユーザーの履歴データが見つかりません")
        
        try:
            index = faiss.read_index(index_name)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Faissインデックスの読み込みに失敗: {str(e)}")

        # テキストをベクトルに変換
        try:
            embed_array = to_emb(model, [query.text])
            print(f"検索クエリ: {query.text}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"テキストのベクトル化に失敗: {str(e)}")

        # 類似度上位からk個のindexを取得
        if query.r_num is None or query.r_num <= 0:
            k = 1
        else:
            k = min(query.r_num, index.ntotal)  # インデックス内の総数を超えないように制限

        try:
            D, I = index.search(embed_array, k)
            print(f"距離: {D}, インデックス: {I}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"ベクトル検索に失敗: {str(e)}")

        # 履歴をロード
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                d = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise HTTPException(status_code=500, detail=f"履歴ファイルの読み込みに失敗: {str(e)}")

        # 類似度の高い履歴を取得
        try:
            result = []
            for i in range(k):
                if I[0][i] < len(d['history']) * 2:  # インデックス範囲チェック
                    hist_idx = I[0][i] // 2
                    if I[0][i] % 2 == 0:
                        result.append(d['history'][hist_idx]['user_message'])
                    else:
                        result.append(d['history'][hist_idx]['ai_message'])
                else:
                    print(f"警告: インデックス {I[0][i]} が範囲外です")
            
            print(f"検索結果: {result}")
            return {
                "result": result if result else [],
                "message": "検索が完了しました" if result else "該当するデータが見つかりませんでした",
                "result_count": len(result)
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"検索結果の処理に失敗: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"予期しないエラー: {str(e)}")

# removed_text形式での検索
@app.post("/search_removed_text")
async def search_removed_text(query: RemovedTextSearchQuery):
    """
    removed_text形式で検索結果を返すエンドポイント
    検索結果をタイムスタンプ付きのremoved_text形式で返却する
    """
    try:
        # 入力バリデーション
        if not query.user or not query.user.strip():
            raise HTTPException(status_code=400, detail="ユーザーIDが必要です")
        
        if not query.search_text or not query.search_text.strip():
            raise HTTPException(status_code=400, detail="検索テキストが必要です")
        
        index_name = "chat_histories/index_"+ query.user +".faiss"
        filename = "chat_histories/"+ query.user +".json"
        
        # ファイル存在チェック
        if not os.path.exists(index_name):
            raise HTTPException(status_code=404, detail="ユーザーのインデックスデータが見つかりません")
        
        if not os.path.exists(filename):
            raise HTTPException(status_code=404, detail="ユーザーの履歴データが見つかりません")
        
        try:
            index = faiss.read_index(index_name)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Faissインデックスの読み込みに失敗: {str(e)}")

        # テキストをベクトルに変換
        try:
            embed_array = to_emb(model, [query.search_text])
            print(f"removed_text検索クエリ: {query.search_text}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"テキストのベクトル化に失敗: {str(e)}")

        # 類似度上位からk個のindexを取得
        if query.r_num is None or query.r_num <= 0:
            k = 1
        else:
            k = min(query.r_num, index.ntotal)  # インデックス内の総数を超えないように制限

        try:
            D, I = index.search(embed_array, k)
            print(f"removed_text検索 - 距離: {D}, インデックス: {I}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"ベクトル検索に失敗: {str(e)}")

        # 履歴をロード
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                d = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise HTTPException(status_code=500, detail=f"履歴ファイルの読み込みに失敗: {str(e)}")

        # 類似度の高い履歴を取得してremoved_text形式に変換
        try:
            result_conversations = []
            removed_text_results = []
            
            for i in range(k):
                if I[0][i] < len(d['history']) * 2:  # インデックス範囲チェック
                    hist_idx = I[0][i] // 2
                    
                    # 会話ペア全体を取得
                    if hist_idx < len(d['history']):
                        conversation = d['history'][hist_idx]
                        
                        # 重複チェック（同じ会話を複数回追加しない）
                        if conversation not in result_conversations:
                            result_conversations.append(conversation)
                            
                            # removed_text形式に変換
                            if query.return_format == "removed_text":
                                removed_text = format_to_removed_text(conversation)
                                removed_text_results.append(removed_text.strip())
                            else:
                                # history形式のまま返す
                                removed_text_results.append(conversation)
                else:
                    print(f"警告: インデックス {I[0][i]} が範囲外です")
            
            print(f"removed_text検索結果: {len(removed_text_results)}件")
            
            # 結果の形式を決定
            if query.return_format == "removed_text":
                # removed_text形式で結果を結合
                combined_result = "\n".join(removed_text_results) if removed_text_results else ""
                
                return {
                    "result": combined_result,
                    "individual_results": removed_text_results,
                    "message": "removed_text形式での検索が完了しました" if removed_text_results else "該当するデータが見つかりませんでした",
                    "result_count": len(removed_text_results),
                    "format": "removed_text",
                    "search_query": query.search_text
                }
            else:
                # history形式で返す
                return {
                    "result": removed_text_results if removed_text_results else [],
                    "message": "history形式での検索が完了しました" if removed_text_results else "該当するデータが見つかりませんでした",
                    "result_count": len(removed_text_results),
                    "format": "history",
                    "search_query": query.search_text
                }
                
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"検索結果の処理に失敗: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"予期しないエラー: {str(e)}")

# removed_text形式データの登録
@app.post("/add_removed_text")
async def add_removed_text(query: RemovedTextQuery):
    """
    removed_text形式（タイムスタンプ付き会話ログ）をFaissデータベースに登録する
    
    removed_text形式例:
    "2024-01-01 12:00:00 ユーザー: こんにちは\n2024-01-01 12:00:01 アシスタント: こんにちは！\n"
    """
    try:
        # 入力バリデーション
        if not query.user or not query.user.strip():
            raise HTTPException(status_code=400, detail="ユーザーIDが必要です")
        
        if not query.removed_text or not query.removed_text.strip():
            raise HTTPException(status_code=400, detail="removed_textデータが必要です")
        
        # removed_textを解析してhistory形式に変換
        try:
            conversations = parse_removed_text(query.removed_text)
            if not conversations:
                raise HTTPException(status_code=400, detail="removed_textから有効な会話データを抽出できませんでした")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"removed_textの解析に失敗: {str(e)}")
        
        index_name = "chat_histories/index_"+ query.user +".faiss"
        filename = "chat_histories/"+ query.user +".json"

        # 既存データの読み込み
        if os.path.isfile(index_name):
            try:
                index = faiss.read_index(index_name)
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Faissインデックスの読み込みに失敗: {str(e)}")
        else:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    d = {"history": []}
                    json.dump(d, f, indent=4, ensure_ascii=False)
                index = faiss.IndexFlatL2(dim)
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"新規ファイル作成に失敗: {str(e)}")

        # JSONデータの読み込み
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                d = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise HTTPException(status_code=500, detail=f"履歴ファイルの読み込みに失敗: {str(e)}")
        
        # 履歴をJSONに追加
        try:
            texts = []
            for conversation in conversations:
                # タイムスタンプ情報も保持
                hist_with_timestamp = {
                    "user_message": conversation["user_message"],
                    "ai_message": conversation["ai_message"],
                    "timestamp": conversation.get("timestamp", ""),
                    "source": "removed_text"  # データソースを識別
                }
                d["history"].append(hist_with_timestamp)
                texts.append(conversation["user_message"])
                texts.append(conversation["ai_message"])
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(d, f, indent=4, ensure_ascii=False)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"履歴ファイルの更新に失敗: {str(e)}")

        # ベクトル化してインデックスに追加
        try:
            print(f"removed_text処理: {len(texts)}個のテキストをベクトル化中...")
            embeds_array = to_emb(model, texts)
            index.add(embeds_array)
            faiss.write_index(index, index_name)
            print(f"removed_text処理完了: {len(conversations)}個の会話を追加")
            
            # 統計情報を計算
            user_messages = len([c for c in conversations if 'user_message' in c])
            ai_messages = len([c for c in conversations if 'ai_message' in c])
            
            return {
                "message": "removed_text形式のデータが正常に追加されました",
                "added_conversations": len(conversations),
                "total_texts_processed": len(texts),
                "statistics": {
                    "user_messages": user_messages,
                    "ai_messages": ai_messages,
                    "original_text_length": len(query.removed_text),
                    "parsed_conversations": len(conversations)
                }
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"ベクトル化またはインデックス更新に失敗: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"予期しないエラー: {str(e)}")

# バッチ処理：大量履歴の一括追加
@app.post("/add_batch_db")
async def add_batch_db(query: BatchQuery):
    """
    大量の履歴データを効率的に一括追加する
    """
    try:
        # 入力バリデーション
        if not query.user or not query.user.strip():
            raise HTTPException(status_code=400, detail="ユーザーIDが必要です")
        
        if not query.histories or len(query.histories) == 0:
            raise HTTPException(status_code=400, detail="履歴データが必要です")
        
        # 各履歴データの形式チェック
        total_conversations = 0
        for batch_idx, history_batch in enumerate(query.histories):
            if not isinstance(history_batch, list):
                raise HTTPException(status_code=400, detail=f"履歴バッチ[{batch_idx}]の形式が不正です")
            
            for i, hist in enumerate(history_batch):
                if not isinstance(hist, dict):
                    raise HTTPException(status_code=400, detail=f"履歴バッチ[{batch_idx}][{i}]の形式が不正です")
                if "user_message" not in hist or "ai_message" not in hist:
                    raise HTTPException(status_code=400, detail=f"履歴バッチ[{batch_idx}][{i}]にuser_messageまたはai_messageがありません")
            total_conversations += len(history_batch)
        
        index_name = "chat_histories/index_"+ query.user +".faiss"
        filename = "chat_histories/"+ query.user +".json"

        # 既存データの読み込み
        if os.path.isfile(index_name):
            try:
                index = faiss.read_index(index_name)
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Faissインデックスの読み込みに失敗: {str(e)}")
        else:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    d = {"history": []}
                    json.dump(d, f, indent=4, ensure_ascii=False)
                index = faiss.IndexFlatL2(dim)
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"新規ファイル作成に失敗: {str(e)}")

        # JSONデータの読み込み
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                d = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise HTTPException(status_code=500, detail=f"履歴ファイルの読み込みに失敗: {str(e)}")
        
        # バッチごとに処理
        all_texts = []
        processed_count = 0
        
        for history_batch in query.histories:
            # JSONに履歴を追加
            for hist in history_batch:
                d["history"].append(hist)
                all_texts.append(hist["user_message"])
                all_texts.append(hist["ai_message"])
                processed_count += 1
        
        # JSONファイルを更新
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(d, f, indent=4, ensure_ascii=False)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"履歴ファイルの更新に失敗: {str(e)}")

        # 一括でベクトル化
        try:
            print(f"バッチ処理: {len(all_texts)}個のテキストをベクトル化中...")
            embeds_array = to_emb(model, all_texts)
            index.add(embeds_array)
            faiss.write_index(index, index_name)
            print(f"バッチ処理完了: {processed_count}個の会話を追加")
            
            return {
                "message": "バッチ履歴が正常に追加されました",
                "added_conversations": processed_count,
                "total_texts_processed": len(all_texts),
                "batch_count": len(query.histories)
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"ベクトル化またはインデックス更新に失敗: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"予期しないエラー: {str(e)}")

# データベース統計情報を取得
@app.get("/get_stats/{user_id}")
async def get_stats(user_id: str):
    """
    指定ユーザーのデータベース統計情報を取得
    """
    try:
        if not user_id or not user_id.strip():
            raise HTTPException(status_code=400, detail="ユーザーIDが必要です")
        
        index_name = f"chat_histories/index_{user_id}.faiss"
        filename = f"chat_histories/{user_id}.json"
        
        stats = {
            "user_id": user_id,
            "index_exists": os.path.exists(index_name),
            "json_exists": os.path.exists(filename),
            "conversation_count": 0,
            "vector_count": 0,
            "file_sizes": {}
        }
        
        # JSONファイルの統計
        if os.path.exists(filename):
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    d = json.load(f)
                stats["conversation_count"] = len(d.get("history", []))
                stats["file_sizes"]["json_bytes"] = os.path.getsize(filename)
            except Exception as e:
                stats["json_error"] = str(e)
        
        # Faissインデックスの統計
        if os.path.exists(index_name):
            try:
                index = faiss.read_index(index_name)
                stats["vector_count"] = index.ntotal
                stats["vector_dimension"] = index.d
                stats["file_sizes"]["index_bytes"] = os.path.getsize(index_name)
            except Exception as e:
                stats["index_error"] = str(e)
        
        return stats
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"統計情報の取得に失敗: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010)

