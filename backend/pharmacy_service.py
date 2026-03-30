import json
import logging
import math
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

from database import get_connection

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

logger = logging.getLogger("pharmacy_service")

KST = timezone(timedelta(hours=9))
ALLOWED_NUM_OF_ROWS = 100
CACHE_TTL_MINUTES = 10
API_ENDPOINT = "/ErmctInsttInfoInqireService/getParmacyListInfoInqire"


def build_cache_key(params: dict[str, Any]) -> str:
    ordered = {key: params[key] for key in sorted(params) if params[key] not in (None, "")}
    return urlencode(ordered, doseq=True)


def format_time(value: str | int | None) -> str:
    if value in (None, ""):
        return "-"
    raw = str(value).strip()
    if raw.isdigit() and len(raw) < 4:
        raw = raw.zfill(4)
    if len(raw) != 4 or not raw.isdigit():
        return raw
    # "0830" -> "08:30" conversion
    return f"{raw[:2]}:{raw[2:]}"


def get_day_fields(item: dict[str, Any], day_code: str | None) -> dict[str, str]:
    if not day_code or day_code not in {"1", "2", "3", "4", "5", "6", "7", "8"}:
        return {"start": "-", "end": "-", "label": "선택 안 됨"}

    start_key = f"dutyTime{day_code}s"
    end_key = f"dutyTime{day_code}c"
    labels = {
        "1": "월요일",
        "2": "화요일",
        "3": "수요일",
        "4": "목요일",
        "5": "금요일",
        "6": "토요일",
        "7": "일요일",
        "8": "공휴일",
    }
    return {
        "start": format_time(item.get(start_key)),
        "end": format_time(item.get(end_key)),
        "label": labels[day_code],
    }


def normalize_pharmacy(item: dict[str, Any], day_code: str | None) -> dict[str, Any]:
    day_fields = get_day_fields(item, day_code)
    lat = item.get("wgs84Lat")
    lon = item.get("wgs84Lon")
    # Public API field names are mapped without changing source meaning.
    return {
        "hpid": item.get("hpid", ""),
        "name": item.get("dutyName") or "이름 정보 없음",
        "address": item.get("dutyAddr") or "주소 정보 없음",
        "tel": item.get("dutyTel1") or "전화번호 정보 없음",
        "lat": float(lat) if lat not in (None, "") else None,
        "lon": float(lon) if lon not in (None, "") else None,
        "dutyName": item.get("dutyName") or "이름 정보 없음",
        "dutyAddr": item.get("dutyAddr") or "주소 정보 없음",
        "dutyTel1": item.get("dutyTel1") or "전화번호 정보 없음",
        "wgs84Lat": float(lat) if lat not in (None, "") else None,
        "wgs84Lon": float(lon) if lon not in (None, "") else None,
        "operatingHours": day_fields,
    }


def get_current_day_code() -> str:
    weekday = datetime.now(KST).isoweekday()
    return str(weekday)


def is_open_now(pharmacy: dict[str, Any]) -> bool:
    operating_hours = pharmacy.get("operatingHours", {})
    start = operating_hours.get("start", "-").replace(":", "")
    end = operating_hours.get("end", "-").replace(":", "")
    if not start.isdigit() or not end.isdigit():
        return False
    # Compare current KST time with the formatted operating range.
    current_time = datetime.now(KST).strftime("%H%M")
    # TODO: 공휴일 운영시간 별도 처리
    return start <= current_time <= end


def cache_response(cache_key: str, payload: dict[str, Any]) -> None:
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO pharmacy_cache (cache_key, response_json, created_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(cache_key) DO UPDATE SET
                response_json=excluded.response_json,
                created_at=CURRENT_TIMESTAMP
            """,
            (cache_key, json.dumps(payload, ensure_ascii=False)),
        )
        connection.commit()


def load_cached_response(cache_key: str) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT response_json, created_at
            FROM pharmacy_cache
            WHERE cache_key = ?
            """,
            (cache_key,),
        ).fetchone()
        if not row:
            return None

        created_at = datetime.fromisoformat(row["created_at"]).replace(tzinfo=KST)
        if datetime.now(KST) - created_at > timedelta(minutes=CACHE_TTL_MINUTES):
            return None
        return json.loads(row["response_json"])


def save_pharmacies(items: list[dict[str, Any]]) -> None:
    with get_connection() as connection:
        for item in items:
            connection.execute(
                """
                INSERT INTO pharmacy (hpid, name, address, tel, lat, lon)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(hpid) DO UPDATE SET
                    name=excluded.name,
                    address=excluded.address,
                    tel=excluded.tel,
                    lat=excluded.lat,
                    lon=excluded.lon
                """,
                (
                    item.get("hpid", ""),
                    item.get("dutyName") or "이름 정보 없음",
                    item.get("dutyAddr") or "주소 정보 없음",
                    item.get("dutyTel1") or "전화번호 정보 없음",
                    float(item["wgs84Lat"]) if item.get("wgs84Lat") not in (None, "") else None,
                    float(item["wgs84Lon"]) if item.get("wgs84Lon") not in (None, "") else None,
                ),
            )
        connection.commit()


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def find_nearest(pharmacies: list[dict[str, Any]], lat: float, lon: float) -> dict[str, Any] | None:
    closest = None
    for pharmacy in pharmacies:
        p_lat = pharmacy.get("wgs84Lat")
        p_lon = pharmacy.get("wgs84Lon")
        if p_lat is None or p_lon is None:
            continue
        distance = haversine_distance(lat, lon, p_lat, p_lon)
        if closest is None or distance < closest["distanceKm"]:
            closest = {**pharmacy, "distanceKm": round(distance, 2)}
    return closest


def filter_by_radius(
    pharmacies: list[dict[str, Any]],
    lat: float,
    lon: float,
    radius_km: float,
) -> list[dict[str, Any]]:
    filtered = []
    for pharmacy in pharmacies:
        p_lat = pharmacy.get("wgs84Lat")
        p_lon = pharmacy.get("wgs84Lon")
        if p_lat is None or p_lon is None:
            continue
        distance = haversine_distance(lat, lon, p_lat, p_lon)
        if distance <= radius_km:
            filtered.append({**pharmacy, "distanceKm": round(distance, 2)})
    return sorted(filtered, key=lambda item: item["distanceKm"])


def fetch_pharmacies(
    q0: str = "",
    q1: str = "",
    qt: str = "",
    qn: str = "",
    page_no: int = 1,
    num_of_rows: int = 10,
) -> dict[str, Any]:
    """
    약국 목록 조회 API 호출
    Q0, Q1, QT, QN 조건 기반 조회
    """
    base_url = os.getenv("PHARMACY_API_BASE_URL", "https://apis.data.go.kr/B552657")
    service_key = os.getenv("PHARMACY_API_SERVICE_KEY", "")
    safe_num_of_rows = max(1, min(num_of_rows, ALLOWED_NUM_OF_ROWS))

    params = {
        "serviceKey": service_key,
        "Q0": q0,
        "Q1": q1,
        "QT": qt,
        "QN": qn,
        "pageNo": page_no,
        "numOfRows": safe_num_of_rows,
        "_type": "json",
    }

    cache_key = build_cache_key(params)
    cached = load_cached_response(cache_key)
    if cached:
        return cached

    try:
        response = requests.get(
            f"{base_url}{API_ENDPOINT}",
            params=params,
            timeout=10,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        logger.exception("Network error during pharmacy API call: %s", error)
        return {
            "ok": False,
            "message": "데이터를 불러올 수 없습니다.",
            "debug": {
                "error": str(error),
                "params": {key: value for key, value in params.items() if key != "serviceKey"},
            },
        }

    payload = response.json()
    response_root = payload.get("response", {}) if isinstance(payload, dict) else {}
    header = response_root.get("header", {}) if isinstance(response_root, dict) else {}
    body = response_root.get("body", {}) if isinstance(response_root, dict) else {}
    result_code = header.get("resultCode")

    if result_code != "00":
        logger.error(
            "API business error resultCode=%s params=%s",
            result_code,
            {key: value for key, value in params.items() if key != "serviceKey"},
        )
        return {
            "ok": False,
            "message": "데이터를 불러올 수 없습니다.",
            "debug": {
                "resultCode": result_code,
                "resultMsg": header.get("resultMsg", ""),
                "params": {key: value for key, value in params.items() if key != "serviceKey"},
            },
        }

    items_container = body.get("items", {}) if isinstance(body, dict) else {}
    if isinstance(items_container, dict):
        raw_items = items_container.get("item")
    else:
        raw_items = None
    if not raw_items:
        result = {
            "ok": True,
            "message": "검색 결과 없음",
            "items": [],
            "pageNo": body.get("pageNo", page_no),
            "numOfRows": body.get("numOfRows", safe_num_of_rows),
            "totalCount": body.get("totalCount", 0),
        }
        cache_response(cache_key, result)
        return result

    if isinstance(raw_items, dict):
        raw_items = [raw_items]

    normalized = [normalize_pharmacy(item, qt) for item in raw_items]
    save_pharmacies(raw_items)

    result = {
        "ok": True,
        "message": "정상 조회",
        "items": normalized,
        "pageNo": int(body.get("pageNo", page_no)),
        "numOfRows": int(body.get("numOfRows", safe_num_of_rows)),
        "totalCount": int(body.get("totalCount", len(normalized))),
    }
    cache_response(cache_key, result)
    return result
