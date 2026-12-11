import html, json, pathlib, re, sys
import requests
from bs4 import BeautifulSoup

ELENCO = "https://www.crvenetorugby.it/crv/category/categorie/serie-c/"
UA = {"User-Agent": "Mozilla/5.0 (classifiche Serie C, uso amatoriale)"}
RIS = re.compile(r"^(.+?)\s+[–-]\s+(.+?)\s+—\s+(\d+)\s*-\s*(\d+)\s*\(mete\s+(\d+\s*-\s*\d+)\)")

def scarica(url):
    r = requests.get(url, headers=UA, timeout=30)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")

def leggi(pagina):
    corpo = pagina.select_one(".entry-content") or pagina
    gironi, g, data, attivo = [], None, None, False
    for el in corpo.find_all(["p", "h1", "h2", "h3", "h4", "li", "table"]):
        if el.name != "table" and el.find_parent("table"):
            continue
        if el.name == "table":
            if attivo and g and not g["s"]:
                for tr in el.find_all("tr")[1:]:
                    c = [x.get_text(" ", strip=True) for x in tr.find_all(["td", "th"])]
                    if len(c) == 10:  # Pos Squadra G V N P PF PS Bonus Punti
                        g["s"].append([html.escape(c[1])] + [int(x) for x in c[2:]])
            continue
        for riga in el.get_text("\n").split("\n"):
            riga = riga.strip()
            su = riga.upper()
            if su.startswith("SERIE C PROMOZIONE 20"):
                attivo = True
                m = re.search(r"(\d{1,2}) ([A-Z]+) (20\d\d)", su)
                data = " ".join([str(int(m[1])), m[2].lower(), m[3]]) if m else None
            elif su.startswith(("U18", "U16", "UNDER", "SERIE C TERR")):
                attivo = False
            elif attivo and re.match(r"GIRONE \d PROMOZIONE", su):
                g = {"s": [], "r": [], "o": ""}
                gironi.append(g)
            elif attivo and g:
                m = RIS.match(riga)
                if m:
                    g["r"].append([html.escape(m[1]), int(m[3]), html.escape(m[2]), int(m[4]), m[5]])
                elif "RINVIAT" in su or su.startswith("RIPOSA"):
                    g["o"] += html.escape(riga) + ". "
    ok = data and len(gironi) == 3 and all(len(x["s"]) >= 5 for x in gironi)
    return (data, gironi) if ok else None

def genera(data, gironi):
    t = pathlib.Path("modello.html").read_text(encoding="utf-8")
    nuovo = "const gironi=" + json.dumps(gironi, ensure_ascii=False) + ";\nconst nav="
    t = re.sub(r"const gironi=.*?const nav=", lambda m: nuovo, t, flags=re.S)
    t = re.sub(r"Dati aggiornati al [^<]*", f"Dati dell’ultima giornata disponibile: {data}.", t)
    t = re.sub(r"Risultati del [^<]*", f"Risultati del {data}", t)
    t = t.replace("senza aggiornamento automatico", "aggiornata in automatico")
    return t

def main():
    link = []
    for a in scarica(ELENCO).find_all("a", href=True):
        u = a["href"]
        if re.search(r"/crv/20\d\d/\d\d/\d\d/", u) and "designazioni" not in u and u not in link:
            link.append(u)
    for u in link[:8]:
        esito = leggi(scarica(u))
        if esito:
            t = genera(*esito).replace(
                "https://www.crvenetorugby.it/crv/2026/12/06/domenica-di-rugby-nel-triveneto-serie-c-promozione-e-rugby-giovanile-i-risultati-del-weekend/", u)
            pathlib.Path("site").mkdir(exist_ok=True)
            pathlib.Path("site/index.html").write_text(t, encoding="utf-8")
            return print("Aggiornato da", u)
    sys.exit("Nessun articolo leggibile: resta online la versione precedente.")

if __name__ == "__main__":
    main()
