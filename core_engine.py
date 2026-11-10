# -*- coding: utf-8 -*-
"""
Urbex Grand Est - Core Engine & Business Logic
Gestion des spots, filtres, calculs géodésiques, exports GPX et modération d'avis.
"""
import os
import json
import math

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "spots_database.json")

def load_spots():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_spots(spots):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(spots, f, ensure_ascii=False, indent=2)

def calculate_distance_km(coord1, coord2):
    """Calcul de distance Haversine en kilomètres"""
    lat1, lon1 = math.radians(coord1[0]), math.radians(coord1[1])
    lat2, lon2 = math.radians(coord2[0]), math.radians(coord2[1])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(6371.0 * c, 2)

def filter_spots(spots, query=None, department=None, typology=None, min_score=0.0, max_danger=5):
    """Filtre les spots selon des critères avancés"""
    results = []
    q = query.lower().strip() if query else None

    for s in spots:
        if q:
            match_name = q in s.get("name", "").lower()
            match_code = q in s.get("code_name", "").lower()
            match_city = q in s.get("city", "").lower()
            match_desc = q in s.get("description", "").lower()
            if not (match_name or match_code or match_city or match_desc):
                continue

        if department and department != "ALL":
            if s.get("department") != str(department):
                continue

        if typology and typology != "ALL":
            if s.get("typology") != typology:
                continue

        if s.get("score_20", 0.0) < float(min_score):
            continue

        if s.get("danger_level", 1) > int(max_danger):
            continue

        results.append(s)

    return sorted(results, key=lambda x: x.get("score_20", 0), reverse=True)

def add_spot_review(spot_id, author, rating, comment):
    """Ajoute un avis d'explorateur sur un spot spécifique"""
    spots = load_spots()
    found = False
    for s in spots:
        if s.get("id") == spot_id:
            review = {
                "author": author.strip() or "Explorateur Anonyme",
                "date": "Récemment",
                "rating": float(rating),
                "comment": comment.strip()
            }
            if "reviews" not in s:
                s["reviews"] = []
            s["reviews"].insert(0, review)
            
            # Recalcul de la moyenne du score
            all_ratings = [r.get("rating", 15.0) for r in s["reviews"]]
            if all_ratings:
                s["score_20"] = round((s["score_20"] * 0.7) + ((sum(all_ratings)/len(all_ratings)) * 0.3), 1)
            found = True
            break

    if found:
        save_spots(spots)
        return True, "Avis enregistré avec succès"
    return False, "Spot non trouvé"

def generate_gpx_export(spots):
    """Génère un flux XML au standard GPS Exchange Format (GPX 1.1)"""
    gpx_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<gpx version="1.1" creator="UrbexGrandEst" xmlns="http://www.topografix.com/GPX/1/1">',
        '  <metadata>',
        '    <name>Guide Urbex du Grand Est</name>',
        '    <desc>Répertoire analytique et coordonnées GPS des friches et monuments</desc>',
        '  </metadata>'
    ]

    for s in spots:
        lat = s.get("lat", 0.0)
        lon = s.get("lon", 0.0)
        name = s.get("name", "Spot Urbex").replace("&", "&amp;")
        code = s.get("code_name", "").replace("&", "&amp;")
        desc = f"Note: {s.get('score_20')}/20 | Accès: {s.get('accessibility_score')}/5 | {s.get('city')}".replace("&", "&amp;")
        
        gpx_lines.append(f'  <wpt lat="{lat}" lon="{lon}">')
        gpx_lines.append(f'    <name>{name} ({code})</name>')
        gpx_lines.append(f'    <desc>{desc}</desc>')
        gpx_lines.append(f'    <sym>{s.get("typology", "Waypoint")}</sym>')
        gpx_lines.append('  </wpt>')

    gpx_lines.append('</gpx>')
    return "\n".join(gpx_lines)
