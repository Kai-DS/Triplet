# osm_service.py - OpenStreetMap連携（Overpass API）
import requests
import time
from models_orm import db, Spot
from ai_service import suggest_spot_description

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

def fetch_fukuoka_spots():
    """
    福岡市内の観光スポットをOSMから取得
    """
    # 福岡市のバウンディングボックス
    # 南西(33.45, 130.20) - 北東(33.70, 130.55)
    
    query = """
    [out:json][timeout:60];
    (
      node["tourism"="attraction"](33.45,130.20,33.70,130.55);
      node["tourism"="museum"](33.45,130.20,33.70,130.55);
      node["tourism"="viewpoint"](33.45,130.20,33.70,130.55);
      node["amenity"="place_of_worship"]["religion"="shinto"](33.45,130.20,33.70,130.55);
      node["amenity"="place_of_worship"]["religion"="buddhist"](33.45,130.20,33.70,130.55);
      node["historic"](33.45,130.20,33.70,130.55);
      node["leisure"="park"](33.45,130.20,33.70,130.55);
      way["leisure"="park"](33.45,130.20,33.70,130.55);
      node["amenity"="restaurant"]["cuisine"~"ramen|japanese"](33.45,130.20,33.70,130.55);
    );
    out center tags;
    """
    
    try:
        response = requests.post(OVERPASS_URL, data={"data": query}, timeout=120)
        response.raise_for_status()
        data = response.json()
        return data.get("elements", [])
    except Exception as e:
        print(f"Overpass APIエラー: {e}")
        return []

def map_osm_to_category(tags: dict) -> str:
    """
    OSMタグからアプリのカテゴリに変換
    """
    if tags.get("tourism") == "museum":
        return "museum"
    if tags.get("tourism") == "viewpoint":
        return "viewpoint"
    if tags.get("amenity") == "place_of_worship":
        return "shrine"
    if tags.get("historic"):
        return "history"
    if tags.get("leisure") == "park" or tags.get("natural"):
        return "nature"
    if tags.get("amenity") in ["restaurant", "cafe"]:
        return "gourmet"
    if tags.get("shop") in ["mall", "department_store"]:
        return "shopping"
    if tags.get("tourism") == "attraction":
        return "history"
    return "other"

def parse_osm_element(element: dict) -> dict:
    """
    OSMのelementをSpotデータに変換
    """
    tags = element.get("tags", {})
    
    if element["type"] == "way":
        lat = element.get("center", {}).get("lat")
        lng = element.get("center", {}).get("lon")
    else:
        lat = element.get("lat")
        lng = element.get("lon")
    
    return {
        "osm_id": element["id"],
        "name": tags.get("name", tags.get("name:ja", "名称不明")),
        "lat": lat,
        "lng": lng,
        "category": map_osm_to_category(tags),
        "address": tags.get("addr:full", tags.get("addr:city", "")),
        "description": None,
        "image_url": None
    }

def import_osm_spots():
    """
    OSMからスポットを取得してDBに保存
    """
    print("福岡市の観光スポットを取得中...")
    elements = fetch_fukuoka_spots()
    
    if not elements:
        print("スポットが取得できませんでした。")
        return 0
    
    print(f"{len(elements)}件のスポット候補を取得しました。")
    
    imported_count = 0
    
    for element in elements:
        parsed = parse_osm_element(element)
        
        # 名前がないものはスキップ
        if parsed["name"] == "名称不明" or not parsed["name"]:
            continue
        
        # 既存チェック
        existing = Spot.query.filter_by(osm_id=parsed["osm_id"]).first()
        if existing:
            continue
        
        # 紹介文をAI生成
        print(f"紹介文を生成中: {parsed['name']}")
        try:
            parsed["description"] = suggest_spot_description(
                parsed["name"],
                parsed["category"]
            )
        except Exception as e:
            print(f"紹介文生成エラー ({parsed['name']}): {e}")
            parsed["description"] = f"{parsed['name']}は福岡の人気観光スポットです。"
        
        # レート制限対策（15回/分 → 4秒待つ）
        time.sleep(4)
        
        # DB保存
        spot = Spot(**parsed)
        db.session.add(spot)
        imported_count += 1
        
        if imported_count % 10 == 0:
            db.session.commit()
            print(f"{imported_count}件インポート完了...")
    
    db.session.commit()
    print(f"\n合計 {imported_count}件のスポットをインポートしました。")
    return imported_count

def get_sample_spots():
    """
    サンプルスポットデータを返す（OSMが使えない場合のフォールバック）
    """
    return [
        {
            "osm_id": 1001,
            "name": "太宰府天満宮",
            "lat": 33.5155,
            "lng": 130.5339,
            "category": "shrine",
            "description": "学問の神様・菅原道真を祀る、福岡を代表する神社です。",
            "address": "福岡県太宰府市宰府"
        },
        {
            "osm_id": 1002,
            "name": "福岡タワー",
            "lat": 33.5937,
            "lng": 130.3562,
            "category": "viewpoint",
            "description": "高さ234mの海浜タワー。展望室から福岡市街と博多湾を一望できます。",
            "address": "福岡市早良区百道浜"
        },
        {
            "osm_id": 1003,
            "name": "大濠公園",
            "lat": 33.5855,
            "lng": 130.3774,
            "category": "nature",
            "description": "福岡市中心部にある広大な水景公園。散策やジョギングに人気です。",
            "address": "福岡市中央区大濠公園"
        },
        {
            "osm_id": 1004,
            "name": "キャナルシティ博多",
            "lat": 33.5905,
            "lng": 130.4109,
            "category": "shopping",
            "description": "ショッピング、グルメ、エンターテイメントが楽しめる複合施設。",
            "address": "福岡市博多区住吉"
        },
        {
            "osm_id": 1005,
            "name": "櫛田神社",
            "lat": 33.5958,
            "lng": 130.4119,
            "category": "shrine",
            "description": "博多の総鎮守。博多祇園山笠で有名な歴史ある神社です。",
            "address": "福岡市博多区上川端町"
        }
    ]

def import_sample_spots():
    """
    サンプルスポットをDBにインポート
    """
    sample_spots = get_sample_spots()
    imported_count = 0
    
    for spot_data in sample_spots:
        existing = Spot.query.filter_by(osm_id=spot_data["osm_id"]).first()
        if existing:
            continue
        
        spot = Spot(**spot_data)
        db.session.add(spot)
        imported_count += 1
    
    db.session.commit()
    print(f"{imported_count}件のサンプルスポットをインポートしました。")
    return imported_count
