"""
Urbex Grand Est - Multi-threaded Backend Server & API
Port: 8098
"""
import os
import sys
import json
import time
import threading
import subprocess
import webbrowser
import urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import core_engine

PORT = 8098
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def send_json(handler, status_code, obj):
    data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    handler.send_response(status_code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
    handler.send_header("Pragma", "no-cache")
    handler.send_header("Expires", "0")
    handler.end_headers()
    handler.wfile.write(data)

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
        send_json(handler, 200, {"spots": filtered, "total": len(filtered)})
        return True

    if path.startswith("/api/spots/"):
        spot_id = path.replace("/api/spots/", "").strip()
        spots = core_engine.load_spots()
        spot = next((s for s in spots if s.get("id") == spot_id), None)
        if spot:
            send_json(handler, 200, spot)
        else:
            send_json(handler, 404, {"error": "Spot not found"})
        return True

    if path == "/api/export/gpx":
        spots = core_engine.load_spots()
        gpx_content = core_engine.generate_gpx_export(spots).encode("utf-8")
        handler.send_response(200)
        handler.send_header("Content-Type", "application/gpx+xml; charset=utf-8")
        handler.send_header("Content-Length", str(len(gpx_content)))
        handler.send_header("Content-Disposition", 'attachment; filename="urbex_grand_est.gpx"')
        handler.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        handler.end_headers()
        handler.wfile.write(gpx_content)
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
        send_json(handler, 200, stats)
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
        send_json(handler, 200 if success else 400, {"success": success, "message": msg})
        return True
    return False

class CustomHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health":
            send_json(self, 200, {"status": "healthy", "service": "Urbex_Grand_Est", "port": PORT, "spots": len(core_engine.load_spots())})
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

def free_port(port):
    """Tue automatiquement tout ancien processus bloquant le port"""
    try:
        out = subprocess.check_output(f'netstat -aon | findstr ":{port}" | findstr "LISTENING"', shell=True).decode()
        current_pid = os.getpid()
        for line in out.strip().splitlines():
            parts = line.split()
            if len(parts) >= 5:
                pid = int(parts[-1])
                if pid != current_pid and pid > 0:
                    subprocess.run(f"taskkill /F /PID {pid}", shell=True, capture_output=True)
    except Exception:
        pass

def launch_browser():
    """Ouvre le navigateur sur http://127.0.0.1:8098 une fois le serveur prêt"""
    time.sleep(0.4)
    url = f"http://127.0.0.1:{PORT}"
    try:
        webbrowser.open(url)
    except Exception:
        pass

if __name__ == "__main__":
    os.chdir(BASE_DIR)
    free_port(PORT)
    ThreadingHTTPServer.allow_reuse_address = True
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), CustomHandler)
    except OSError:
        server = ThreadingHTTPServer(("", PORT), CustomHandler)
    server.daemon_threads = True
    print(f"[Urbex Grand Est] Serveur actif sur http://127.0.0.1:{PORT}", flush=True)
    threading.Thread(target=launch_browser, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
