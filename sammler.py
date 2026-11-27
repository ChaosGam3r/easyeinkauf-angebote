import os
import json
import base64
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

API_KEY = os.environ.get("GEMINI_API_KEY", "")

NEWS_BASE = base64.b64decode("aHR0cHM6Ly9uZXdzLmdvb2dsZS5jb20vcnNzL3NlYXJjaD9xPQ==").decode("utf-8")
GEMINI_BASE = base64.b64decode("aHR0cHM6Ly9nZW5lcmF0aXZlbGFuZ3VhZ2UuZ29vZ2xlYXBpcy5jb20vdjFiZXRhL21vZGVscy9nZW1pbmktMy41LWZsYXNoLWxpdGU6Z2VuZXJhdGVDb250ZW50P2tleT0=").decode("utf-8")

def hole_aktuelle_angebots_infos():
    suchbegriffe = [
        "Aldi Süd Angebote Woche",
        "Lidl Angebote Woche",
        "Rewe Angebote Woche",
        "Edeka Angebote Woche",
        "Kaufland Angebote Woche",
        "Netto Marken-Discount Angebote Woche",
        "Penny Angebote Woche"
    ]
    gesammelte_texte = []

    for begriff in suchbegriffe:
        suchwort = urllib.parse.quote(begriff)
        url = NEWS_BASE + suchwort + "&hl=de&gl=DE&ceid=DE:de"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as response:
                xml_daten = response.read()
                root = ET.fromstring(xml_daten)
                eintraege = root.findall(".//item")
                for item in eintraege[:8]:
                    titel = item.find("title")
                    if titel is not None and titel.text:
                        gesammelte_texte.append(titel.text)
        except Exception as e:
            print(f"Feed-Fehler bei {begriff}: {e}")

    return "\n".join(gesammelte_texte)

def erstelle_angebots_json(rohdaten):
    if not API_KEY:
        print("Kein GEMINI_API_KEY gefunden!")
        return None

    prompt = f"""
    Du bist eine umfassende Supermarkt-Preisdatenbank für Deutschland (Aldi Süd, Lidl, Rewe, Edeka, Kaufland, Netto, Penny).
    Hier sind aktuelle Schlagzeilen zu den laufenden Wochenangeboten:
    {rohdaten}

    Erstelle eine große JSON-Datenbank mit 150 bis 200 Produkten (sowohl Wochenangebote als auch reguläre Alltagsprodukte inkl. Fanta, Sprite, Spezi, Cola-Mix, Schweinebraten, Schnitzel, Hackfleisch, Obst, Gemüse, Milchprodukte, Backwaren, Tiefkühl, Süßigkeiten, Drogerie).
    WICHTIG: Gib für JEDES Produkt eine Liste der 3 günstigsten unterschiedlichen Supermärkte (sortiert vom günstigsten zum drittgünstigsten) an, damit Nutzer Märkte ausfiltern können, die es in ihrer Stadt nicht gibt!
    Nutze exakt diese Supermarktnamen: "Aldi Süd", "Lidl", "Rewe", "Edeka", "Kaufland", "Netto", "Penny".

    Antworte AUSSCHLIESSLICH mit validem JSON in exakt diesem Format (ohne Markdown-Codeblöcke, alle Artikelnamen komplett kleingeschrieben):
    {{
      "fanta": [
        {{"preis": 1.19, "supermarkt": "Penny"}},
        {{"preis": 1.29, "supermarkt": "Lidl"}},
        {{"preis": 1.39, "supermarkt": "Rewe"}}
      ],
      "schweinebraten": [
        {{"preis": 6.49, "supermarkt": "Penny"}},
        {{"preis": 6.99, "supermarkt": "Kaufland"}},
        {{"preis": 7.49, "supermarkt": "Aldi Süd"}}
      ]
    }}
    """

    url = GEMINI_BASE + API_KEY
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}]
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            antwort = json.loads(response.read().decode("utf-8"))
            kandidat = antwort.get("candidates").pop(0)
            teil = kandidat.get("content").get("parts").pop(0)
            text = teil.get("text").strip()
            text = text.replace("```json", "").replace("```", "").strip()
            return json.loads(text)
    except Exception as e:
        print(f"Gemini-Fehler: {e}")
        return None

roh_infos = hole_aktuelle_angebots_infos()
neue_angebote = erstelle_angebots_json(roh_infos)

if neue_angebote and len(neue_angebote) > 0:
    with open("angebote.json", "w", encoding="utf-8") as f:
        json.dump(neue_angebote, f, ensure_ascii=False, indent=2)
    print(f"Erfolgreich {len(neue_angebote)} Produkte mit Alternativ-Märkten gespeichert!")
else:
    print("Keine Aktualisierung durchgeführt.")
