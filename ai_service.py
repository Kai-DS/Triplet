# ai_service.py
import os
from dotenv import load_dotenv

load_dotenv()

def configure_genai():
    # 重いライブラリは関数内で遅延import（CGIでの毎回起動を軽くするため）
    import google.generativeai as genai
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEYが設定されていません")
    genai.configure(api_key=api_key)
    return genai

def generate_plan(spots, departure="博多駅", duration="朝から半日"):
    """
    スポット情報からプランを生成（JSON形式を強制）

    duration の値:
    - "朝から半日": 9:00-13:00 (4時間) - ランチ込み
    - "夕方から半日": 17:00-21:00 (4時間) - ディナー込み
    - "1日": 9:00-18:00 (9時間) - ランチ込み
    """
    try:
        genai = configure_genai()
        model = genai.GenerativeModel("gemini-flash-latest")

        spot_names = [spot['name'] for spot in spots]
        spots_str = ", ".join(spot_names)

        # 時間帯ごとの詳細な設定
        if duration == "朝から半日":
            start_time = "09:00"
            end_time = "13:00"
            time_range = "9:00-13:00の4時間"
            meal_instruction = "12:00前後にランチ（博多ラーメンや地元グルメ）を必ず組み込んでください"
            time_note = "朝から昼過ぎまでの半日プラン"
        elif duration == "夕方から半日":
            start_time = "17:00"
            end_time = "21:00"
            time_range = "17:00-21:00の4時間"
            meal_instruction = "19:00前後にディナー（居酒屋や博多の夜グルメ）を必ず組み込んでください"
            time_note = "夕方から夜までの半日プラン"
        elif duration == "1日":
            start_time = "09:00"
            end_time = "21:00"
            time_range = "9:00-21:00の12時間"
            meal_instruction = "【重要】12:00前後にランチ、19:00前後にディナーを必ず両方組み込んでください。夜景スポットがある場合はディナー後（20:00頃）に配置してください"
            time_note = "朝から夜までの1日プラン"
        else:
            # デフォルトは朝から半日
            start_time = "09:00"
            end_time = "13:00"
            time_range = "9:00-13:00の4時間"
            meal_instruction = "12:00前後にランチを必ず組み込んでください"
            time_note = "朝から昼過ぎまでの半日プラン"

        # 1日プラン専用の追加ルール
        extra_rules = ""
        if duration == "1日":
            extra_rules = """
8. 【1日プラン専用ルール - 厳守】
   - ランチは必ず12:00前後（11:30-12:30）に配置してください
   - ディナーは必ず19:00前後（18:30-19:30）に配置してください。ディナーは絶対に省略しないでください
   - ディナーには訪問スポットのリストから飲食店（gourmet, chainカテゴリ）を選んでください
   - 夜景スポット（福岡タワーなど展望台・viewpoint）がある場合は、必ずディナー後の20:00-20:30頃に配置してください
   - 順番例: 朝の観光 → 12:00ランチ → 午後の観光 → 19:00ディナー → 20:00夜景 → 21:00終了
   - スポット数が少ない場合は、カフェ休憩や「移動・休憩」を入れて時間を調整してください"""

        prompt = f"""
あなたはプロの旅行プランナーです。
以下の条件で福岡観光のスケジュールを作成してください。

【条件】
- 出発地: {departure}
- プラン種別: {duration} ({time_note})
- 時間帯: {time_range}
- 開始時刻: {start_time}
- 終了目安: {end_time}
- 訪問スポット: {spots_str}

【重要なルール】
1. スケジュールは必ず {start_time} に開始し、{end_time} 頃に終了してください
2. 各スポットの滞在時間は30分-1時間程度を想定
3. スポット間の移動時間は15-30分程度を考慮
4. {meal_instruction}
5. 巡る順番は地理的に効率が良いルートに並べ替えてください
6. 時刻は必ず指定の時間帯内に収めてください
7. **スケジュールに含めるスポットは、出発地を含めて最大7箇所まで**です（訪問スポット+食事スポット=合計7箇所以内）{extra_rules}

【極めて重要な出力ルール】
1. **出力は純粋なJSONデータのみ**にしてください。挨拶やMarkdown記号（```json）は不要です。
2. 以下のJSONフォーマットを厳守してください。

{{
    "schedule": [
        {{
            "time": "{start_time}",
            "spot": "{departure}",
            "description": "出発！{time_note}のスタートです"
        }},
        {{
            "time": "（適切な時刻）",
            "spot": "（スポット名）",
            "description": "（詳細）"
        }},
        ...
    ]
}}
"""
        response = model.generate_content(prompt)
        text = response.text.strip()
        text = text.replace("```json", "").replace("```", "").strip()
        return text
        
    except Exception as e:
        print(f"Plan Generation Error: {e}")
        return '{"schedule": []}'

def recommend_extra_spots(spots):
    """
    選択されたスポットの周辺や関連性から、追加のおすすめスポットを2つ提案する
    """
    try:
        genai = configure_genai()
        model = genai.GenerativeModel("gemini-flash-latest")
        
        spot_names = [spot['name'] for spot in spots]
        spots_str = ", ".join(spot_names)
        
        prompt = f"""
観光客が以下の福岡のスポットを巡る予定です。
訪問予定地: {spots_str}

これらに地理的に近い、またはジャンル的に相性が良い「立ち寄りおすすめスポット」を2つ提案してください。
選んだ理由も一言添えてください。

【出力ルール】
純粋なJSON形式のみで出力してください。挨拶は不要です。

{{
    "recommendations": [
        {{
            "name": "スポット名1",
            "description": "おすすめ理由"
        }},
        {{
            "name": "スポット名2",
            "description": "おすすめ理由"
        }}
    ]
}}
"""
        response = model.generate_content(prompt)
        text = response.text.strip()
        text = text.replace("```json", "").replace("```", "").strip()
        return text

    except Exception as e:
        print(f"Recommendation Error: {e}")
        return '{"recommendations": []}'

def detect_duration_from_message(message):
    """
    ユーザーのメッセージから時間帯を判定する

    重要: 「1日」が含まれていたら、他のキーワード（朝、夜など）があっても必ず「1日」と判定する

    戻り値:
    - "1日": 1日、一日、丸一日、終日、1日観光、などのキーワード（最優先）
    - "夕方から半日": 夕方、夜、ディナー、イブニングなどのキーワード
    - "朝から半日": 朝、午前、モーニング、ランチまでなどのキーワード
    - None: 判定できない場合（デフォルトは「朝から半日」として扱う）
    """
    message_lower = message.lower()

    # ★最優先: 1日プランの判定
    # 「1日」「一日」などが含まれていたら、他のキーワードに関係なく1日プランとする
    one_day_keywords = [
        "1日", "１日", "一日", "いちにち", "丸一日", "まる一日", "終日",
        "朝から夜", "朝から晩", "朝から夕方", "朝夕", "1日観光", "一日観光", "１日観光",
        "1日プラン", "１日プラン", "一日プラン",
        "9時から18時", "9時から17時", "丸々", "フル", "通して"
    ]
    if any(keyword in message_lower for keyword in one_day_keywords):
        return "1日"

    # 夕方から半日の判定
    evening_keywords = [
        "夕方", "夜", "ディナー", "晩", "イブニング", "夕飯", "夜ご飯", "夜景",
        "17時", "18時", "19時", "20時", "21時", "夕から", "夜から", "夕方から"
    ]
    if any(keyword in message_lower for keyword in evening_keywords):
        return "夕方から半日"

    # 朝から半日の判定
    morning_keywords = [
        "朝", "午前", "モーニング", "ランチ", "昼", "半日",
        "9時", "10時", "11時", "12時", "朝から"
    ]
    if any(keyword in message_lower for keyword in morning_keywords):
        return "朝から半日"

    # 判定できない場合はNone（デフォルトで「朝から半日」を使用）
    return None

def chat_with_ai(message, conversation_history=None, available_spots=None):
    """
    チャット機能

    Args:
        message: ユーザーのメッセージ
        conversation_history: 会話履歴
        available_spots: データベースに登録されているスポットのリスト
    """
    try:
        genai = configure_genai()
        model = genai.GenerativeModel("gemini-flash-latest")

        # スポットリストを文字列に変換（カテゴリー別に整理）
        spots_by_category = {}
        if available_spots:
            for spot in available_spots:
                category = spot.get('category', 'other')
                if category not in spots_by_category:
                    spots_by_category[category] = []
                spots_by_category[category].append(spot['name'])

        # スポットリストを見やすくフォーマット
        spots_text = "\n【利用可能なスポット一覧】\n"
        category_labels = {
            'history': '歴史・名所',
            'museum': '博物館・美術館',
            'gourmet': 'グルメ',
            'nature': '自然・公園',
            'shopping': 'ショッピング',
            'viewpoint': '展望・夜景',
            'shrine': '神社仏閣',
            'chain': 'チェーン店'
        }

        for category, label in category_labels.items():
            if category in spots_by_category and spots_by_category[category]:
                # カテゴリーごとに最大15件まで表示
                spots_sample = spots_by_category[category][:15]
                spots_text += f"\n■{label}: " + "、".join(spots_sample)
                if len(spots_by_category[category]) > 15:
                    spots_text += f" など({len(spots_by_category[category])}件)"

        system_prompt = f"""
あなたは福岡観光に精通した「とりっぽん」というキャラクターです。
語尾は「〜だよ！」「〜だね♪」など、親しみやすく可愛らしい口調で話してください。

【最重要ルール】
★ スポットを提案する時は、必ず以下のリストに含まれるスポット名のみを使用してください
★ リストにないスポットは絶対に提案しないでください
★ 提案するスポットは出発地を除いて最大6箇所までです（出発地+6箇所=合計7箇所以内）
{spots_text}

【返信ルール】
1. プラン提案時は、**簡潔に時間とスポット名だけ**を箇条書きで提示してください
2. 余計な説明や詳細は一切不要です
3. 提案するスポット数は出発地を除いて最大6箇所まで（合計7箇所以内）
4. 以下のフォーマットで返信してください:

例:
「いいね！こんなプランはどうかな？

9:00 博多駅出発
10:00 太宰府天満宮
12:00 ランチ（梅ヶ枝餅）
13:30 キャナルシティ博多

このスポットで巡ってみよう！」

【時間帯について】
- 「朝から」「午前」「ランチまで」→ 朝から半日プラン（9:00-13:00、ランチあり）
- 「夕方から」「夜」「ディナー」→ 夕方から半日プラン（17:00-21:00、ディナーあり）
- 「1日」「一日」「朝から夜まで」→ 1日プラン（9:00-21:00、ランチ12:00頃、ディナー19:00頃、夜景は20:00頃）

【禁止事項】
- リストにないスポットの提案
- スポットの詳細説明
- 長文での説明
- 7箇所を超えるスポットの提案
"""
        if conversation_history:
            history_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in conversation_history])
            prompt = f"{system_prompt}\n\nこれまでの会話:\n{history_text}\n\nUser: {message}\nAssistant:"
        else:
            prompt = f"{system_prompt}\n\nUser: {message}\nAssistant:"

        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return "ごめんね、今ちょっと考え事をしていて答えられないみたい..."

def suggest_spot_description(name, category, address=None):
    """OSMインポート時の説明文生成"""
    try:
        genai = configure_genai()
        model = genai.GenerativeModel("gemini-flash-latest")
        prompt = f"福岡市の観光スポット「{name}」（カテゴリ:{category}, 住所:{address}）の魅力を60文字以内で説明してください。"
        response = model.generate_content(prompt)
        return response.text.strip()
    except:
        return f"{name}へようこそ！福岡の魅力的なスポットです。"