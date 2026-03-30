import json
import logging
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from dotenv import load_dotenv

from database import ensure_database
from pharmacy_service import (
    fetch_pharmacies,
    filter_by_radius,
    find_nearest,
    get_current_day_code,
    is_open_now,
)

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("pharmacy_api_server")


class PharmacyRequestHandler(BaseHTTPRequestHandler):
    def _set_headers(self, status_code: int = 200) -> None:
        frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", frontend_origin)
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_OPTIONS(self):
        self._set_headers(204)

    def do_GET(self):
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)

        if parsed.path == "/health":
            self._set_headers(200)
            self.wfile.write(json.dumps({"ok": True}).encode("utf-8"))
            return

        if parsed.path != "/api/pharmacies":
            self._set_headers(404)
            self.wfile.write(
                json.dumps({"ok": False, "message": "Not found"}).encode("utf-8")
            )
            return

        page_no = int(query.get("pageNo", ["1"])[0])
        num_of_rows = min(int(query.get("numOfRows", ["10"])[0]), 100)
        lat = query.get("lat", [None])[0]
        lon = query.get("lon", [None])[0]
        radius_km = query.get("radiusKm", [None])[0]
        open_now = query.get("openNow", ["0"])[0] == "1"
        qt = query.get("QT", [""])[0] or (get_current_day_code() if open_now else "")
        effective_num_of_rows = 100 if open_now else num_of_rows

        result = fetch_pharmacies(
            q0=query.get("Q0", [""])[0],
            q1=query.get("Q1", [""])[0],
            qt=qt,
            qn=query.get("QN", [""])[0],
            page_no=page_no,
            num_of_rows=effective_num_of_rows,
        )

        if result.get("ok") and open_now:
            result["items"] = [item for item in result.get("items", []) if is_open_now(item)]
            result["totalCount"] = len(result["items"])
            result["numOfRows"] = min(num_of_rows, len(result["items"])) if result["items"] else num_of_rows
            result["items"] = result["items"][:num_of_rows]
            if not result["items"]:
                result["message"] = "검색 결과 없음"

        if result.get("ok") and lat and lon:
            try:
                if radius_km:
                    result["items"] = filter_by_radius(
                        result.get("items", []),
                        float(lat),
                        float(lon),
                        float(radius_km),
                    )
                    result["totalCount"] = len(result["items"])
                    result["numOfRows"] = min(num_of_rows, len(result["items"])) if result["items"] else num_of_rows
                    result["items"] = result["items"][:num_of_rows]
                    if not result["items"]:
                        result["message"] = "검색 결과 없음"

                nearest = find_nearest(result["items"], float(lat), float(lon))
                result["nearest"] = nearest
            except ValueError:
                logger.warning("Invalid location params lat=%s lon=%s", lat, lon)

        self._set_headers(200 if result.get("ok") else 502)
        self.wfile.write(json.dumps(result, ensure_ascii=False).encode("utf-8"))


def run() -> None:
    ensure_database()
    port = int(os.getenv("BACKEND_PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), PharmacyRequestHandler)
    logger.info("API server running on port %s", port)
    server.serve_forever()


if __name__ == "__main__":
    run()
