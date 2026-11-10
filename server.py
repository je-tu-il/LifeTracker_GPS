# -*- coding: utf-8 -*-
"""
LifeTracker GPS - Backend Server avec Authentification & Confidentialite Geographique (Payload JWT)
Port: 8092
"""
import os, sys, json, http.server, socketserver, urllib.parse, urllib.request

PORT = 8092
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from auth_engine import AuthEngine, handle_auth_routes, get_authenticated_user

auth_engine = AuthEngine(os.path.join(BASE_DIR, "accounts.db"))

PLACES_VISITED = [
    {"name": "Domicile", "category": "Maison", "time_spent_pct": 52, "visits_count": 84, "coords": [48.692, 6.184]},
    {"name": "IUT / Universite", "category": "Etudes", "time_spent_pct": 24, "visits_count": 42, "coords": [48.683, 6.161]},
    {"name": "Salle de Sport / Bad", "category": "Sport", "time_spent_pct": 8, "visits_count": 16, "coords": [48.711, 6.142]},
    {"name": "Lac Vosges", "category": "Detente", "time_spent_pct": 6, "visits_count": 4, "coords": [48.055, 6.871]},
    {"name": "Commerces & Autres", "category": "Divers", "time_spent_pct": 10, "visits_count": 28, "coords": [48.695, 6.178]}
]

DREAM_DESTINATIONS = [
    {"name": "Tokyo & Kyoto", "country": "Japon", "priority": "Haute", "status": "A visiter"},
    {"name": "Fjords de Tromso", "country": "Norvege", "priority": "Moyenne", "status": "A visiter"},
    {"name": "Parc National de Banff", "country": "Canada", "priority": "Haute", "status": "A visiter"}
]

def handle_get(handler, parsed):
    if parsed.path == "/api/places":
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({"visited": PLACES_VISITED, "bucket_list": DREAM_DESTINATIONS}).encode("utf-8"))
        return True

    if parsed.path == "/api/auth/me":
        ok, user_payload = get_authenticated_user(handler, auth_engine)
        if not ok:
            handler.send_response(401)
            handler.send_header("Content-Type", "application/json")
            handler.end_headers()
            handler.wfile.write(json.dumps({"success": False, "error": user_payload}).encode("utf-8"))
            return True
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({"success": True, "user": user_payload}).encode("utf-8"))
        return True

    return False

def handle_post(handler, parsed, payload):
    # 1. Routes Auth
    if handle_auth_routes(handler, parsed, payload, auth_engine):
        return True

    # 2. Ajout nouveau point GPS
    if parsed.path == "/api/add_place":
        name = payload.get("name", "Nouveau lieu")
        cat = payload.get("category", "Decouverte")
        coords = payload.get("coords", [48.692, 6.184])
        new_p = {"name": name, "category": cat, "time_spent_pct": 1, "visits_count": 1, "coords": coords}
        PLACES_VISITED.append(new_p)
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({"status": "success", "place": new_p}).encode("utf-8"))
        return True

    return False

class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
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
            self.wfile.write(json.dumps({"status": "healthy", "service": "LifeTracker_GPS", "port": PORT, "auth": "enabled"}).encode("utf-8"))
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
        print(f"[LifeTracker GPS] Serveur actif avec Auth sur http://localhost:{PORT}")
        httpd.serve_forever()
