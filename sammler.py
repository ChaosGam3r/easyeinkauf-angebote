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

    Erstelle eine große JSON-Datenbank mit 160 bis 220 Produkten, die SOWOHL aktuelle Wochenangebote ALS AUCH reguläre Standard-Supermarktpreise für Alltagsprodukte enthält!
    WICHTIG: Nimm unbedingt sowohl Marken- als auch Eigenmarken-Begriffe und typische Synonyme auf, z.B.:
    - Getränke: wasser, mineralwasser, cola, coca-cola, fanta, sprite, spezi, cola-mix, mezzo mix, apfelschorle, orangensaft, apfelsaft, eistee, kaffee, espresso, kakao, tee, bier, pils, weizenbier, radler, energy drink, red bull
    - Fleisch, Wurst & Fisch: schweinebraten, rinderbraten, schnitzel, schweineschnitzel, putenschnitzel, hähnchenbrust, hackfleisch, rinderhack, bratwurst, wiener würstchen, salami, schinken, kochschinken, leberwurst, speck, lachs, thunfisch
    - Kühlregal & Molkerei: milch, h-milch, frischmilch, hafermilch, butter, margarine, käse, gouda, emmentaler, mozzarella, frischkäse, quark, joghurt, fruchtjoghurt, sahne, schlagsahne, schmand, eier
    - Obst & Gemüse: äpfel, bananen, birnen, trauben, erdbeeren, orangen, mandarinen, zitronen, tomaten, cherrytomaten, gurke, salat, eisbergsalat, paprika, zwiebeln, knoblauch, karotten, möhren, kartoffeln, champignons, zucchini, brokkoli
    - Backwaren & Frühstück: brot, mischbrot, vollkornbrot, toast, toastbrot, brötchen, aufbackbrötchen, croissants, müsli, cornflakes, haferflocken, marmelade, konfitüre, nutella, honig
    - Vorrat & Kochen: nudeln, spaghetti, penne, reis, basmatireis, mehl, zucker, salz, pfeffer, öl, olivenöl, sonnenblumenöl, essig, tomatenmark, passierte tomaten, pesto, brühe, ketchup, mayonnaise, senf
    - Tiefkühl, Süßigkeiten & Haushalt: pizza, tiefkühlpizza, pommes, fischstäbchen, spinat, eis, schokolade, milka, gummibärchen, haribo, chips, kekse, toilettenpapier, küchenrolle, taschentücher, waschmittel, weichspüler, spülmittel, geschirrspültabs, duschgel, shampoo, zahnpasta, seife, müllbeutel

    Wenn ein Artikel diese Woche im Angebot ist, nutze den Angebotspreis und den Angebots-Supermarkt. Wenn er nicht im Angebot ist, nutze den realistischen aktuell günstigsten Normalpreis in deutschen Supermärkten (z.B. Aldi Süd, Lidl, Kaufland).
    Antworte AUSSCHLIESSLICH mit validem JSON in exakt diesem Format (ohne Markdown-Codeblöcke, alle Artikelnamen komplett kleingeschrieben):
    {{
      "fanta": {{"preis": 1.29, "supermarkt": "Lidl"}},
      "spezi": {{"preis": 1.19, "supermarkt": "Aldi Süd"}},
      "cola-mix": {{"preis": 0.79, "supermarkt": "Aldi Süd"}},
      "schweinebraten": {{"preis": 6.99, "supermarkt": "Kaufland"}}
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
    print(f"Erfolgreich {len(neue_angebote)} Produkte gespeichert!")
else:
    print("Keine Aktualisierung durchgeführt.")
