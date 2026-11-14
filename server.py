"""
Urbex Grand Est - Backend Server & API
Port: 8098
"""
import os
import sys
import json
import urllib.parse
import http.server
import socketserver
import core_engine

PORT = 8098
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def handle_get(handler, parsed):
    path = parsed.path
    query_params = urllib.parse.parse_qs(parsed.query)

    if path == "/api/spots":
        spots = core_engine.load_spots()
        q = query_params.get("q", [None])[0]
        dept = query_params.get("dept", [None])[0]
        typ = query_params.get("typology", [None])[0]
        min_s = float(query_params.get("min_score", [0.0])[0])
        max_d = int(query_params.get("max_danger", [5])[0])

        filtered = core_engine.filter_spots(spots, query=q, department=dept, typology=typ, min_score=min_s, max_danger=max_d)
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.end_headers()
        handler.wfile.write(json.dumps({"spots": filtered, "total": len(filtered)}, ensure_ascii=False).encode("utf-8"))
        return True

    if path.startswith("/api/spots/"):
        spot_id = path.replace("/api/spots/", "").strip()
        spots = core_engine.load_spots()
        spot = next((s for s in spots if s.get("id") == spot_id), None)
        if spot:
            handler.send_response(200)
            handler.send_header("Content-Type", "application/json; charset=utf-8")
            handler.end_headers()
            handler.wfile.write(json.dumps(spot, ensure_ascii=False).encode("utf-8"))
            return True

    if path == "/api/export/gpx":
        spots = core_engine.load_spots()
        gpx_content = core_engine.generate_gpx_export(spots)
        handler.send_response(200)
        handler.send_header("Content-Type", "application/gpx+xml; charset=utf-8")
        handler.send_header("Content-Disposition", "attachment; filename=\"urbex_grand_est.gpx\"")
        handler.end_headers()
        handler.wfile.write(gpx_content.encode("utf-8"))
        return True

    if path == "/api/stats":
        spots = core_engine.load_spots()
        depts = {}
        typs = {}
        scores = [s.get("score_20", 0) for s in spots]
        for s in spots:
            d = s.get("department", "Autre")
            t = s.get("typology", "Autre")
            depts[d] = depts.get(d, 0) + 1
            typs[t] = typs.get(t, 0) + 1

        stats = {
            "total_spots": len(spots),
            "avg_score": round(sum(scores)/len(scores), 2) if scores else 0,
            "by_department": depts,
            "by_typology": typs
        }
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.end_headers()
        handler.wfile.write(json.dumps(stats, ensure_ascii=False).encode("utf-8"))
        return True

    return False

def handle_post(handler, parsed, payload):
    path = parsed.path
    if path.startswith("/api/spots/") and path.endswith("/review"):
        spot_id = path.replace("/api/spots/", "").replace("/review", "").strip()
        author = payload.get("author", "Anonyme")
        rating = payload.get("rating", 15.0)
        comment = payload.get("comment", "")
        success, msg = core_engine.add_spot_review(spot_id, author, rating, comment)
        
        handler.send_response(200 if success else 400)
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.end_headers()
        handler.wfile.write(json.dumps({"success": success, "message": msg}, ensure_ascii=False).encode("utf-8"))
        return True
    return False

class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy", "service": "Urbex_Grand_Est", "port": PORT}).encode("utf-8"))
            return
        if handle_get(self, parsed):
            return
        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        try:
            payload = json.loads(body)
        except Exception:
            payload = {}
        if handle_post(self, parsed, payload):
            return
        self.send_response(404)
        self.end_headers()

if __name__ == "__main__":
    socketserver.TCPServer.allow_reuse_address = True
    os.chdir(BASE_DIR)
    with socketserver.TCPServer(("", PORT), CustomHandler) as httpd:
        print(f"[Urbex Grand Est] Serveur actif sur http://localhost:{PORT}", flush=True)
        httpd.serve_forever()
