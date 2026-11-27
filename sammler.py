import json
import urllib.request
import urllib.parse

# Deine wichtigsten Artikel, nach denen jede Woche automatisch gesucht wird
ARTIKEL = [
    "milch", "brot", "eier", "butter", "käse", "äpfel", "bananen",
    "wasser", "kaffee", "nudeln", "kartoffeln", "cola", "hackfleisch",
    "joghurt", "tomaten", "gurke", "reis", "mehl", "zucker", "öl"
]

PLZ = "91413"
ERLAUBTE_MAERKTE = ["aldi", "lidl", "rewe", "edeka", "kaufland", "netto", "penny", "norma"]

def suche_guenstigstes_angebot(artikel):
    url = f"https://marktguru.de{urllib.parse.quote(artikel)}&zipCode={PLZ}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "x-clientkey": "rW218281918291829182",
            "x-apikey": "8Kk2918291829182918"
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            daten = json.loads(response.read().decode("utf-8"))
            bestes_angebot = None

            for eintrag in daten.get("results", []):
                preis = eintrag.get("price")
                markt = eintrag.get("advertiser", {}).get("name", "")
                if preis and markt:
                    if any(m in markt.lower() for m in ERLAUBTE_MAERKTE):
                        if bestes_angebot is None or preis < bestes_angebot["preis"]:
                            bestes_angebot = {"preis": round(float(preis), 2), "supermarkt": markt}
            return bestes_angebot
    except Exception as e:
        print(f"Fehler bei {artikel}: {e}")
        return None

ergebnisse = {}
for item in ARTIKEL:
    treffer = suche_guenstigstes_angebot(item)
    if treffer:
        ergebnisse[item] = treffer

# Nur überschreiben, wenn tatsächlich neue Angebote gefunden wurden
if ergebnisse:
    with open("angebote.json", "w", encoding="utf-8") as f:
        json.dump(ergebnisse, f, ensure_ascii=False, indent=2)
    print(f"Erfolgreich {len(ergebnisse)} Angebote gespeichert!")
