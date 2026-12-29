#!/usr/bin/env python3
"""Applique au fichier d'annonces le résultat de outils/verif.js.

  python3 outils/liens.py appliquer resultat1.json [resultat2.json ...]

Chaque résultat : {"site": "bienici", "mortes": [liens], "vues": "id id id"}
- un lien mort est retiré de l'annonce ; l'annonce n'est retirée que s'il ne lui reste aucun lien ;
- l'identifiant des annonces retirées va dans data/expirees.json, pour ne pas les recréer depuis un agrégateur.
Écrit data/listings.json et data/expirees.json, et affiche un bilan. Ne commite rien.
"""
import json, sys, time, collections, pathlib
from urllib.parse import urlparse

R = pathlib.Path(__file__).resolve().parent.parent / "data"
HOTES = {"bienici": "bienici.com", "pap": "pap.fr", "seloger": "seloger.com"}

def norm(u):
    p = urlparse(u)
    return p.netloc.lower().removeprefix("www.") + p.path.rstrip("/")

def main():
    if len(sys.argv) < 3 or sys.argv[1] != "appliquer":
        sys.exit(__doc__)
    now = int(time.time() * 1000)
    d = json.load(open(R / "listings.json"))
    f = R / "expirees.json"
    exp = json.load(open(f)) if f.exists() else {}
    mortes, vues = {}, collections.defaultdict(set)
    for p in sys.argv[2:]:
        r = json.load(open(p))
        h = HOTES[r["site"]]
        for u in r["mortes"]:
            if urlparse(u).netloc.lower().removeprefix("www.") != h:
                sys.exit(f"Lien hors de {h} : {u}")
            mortes[norm(u)] = r["site"]
        vues[r["site"]] |= set(r["vues"].split())
    garde, retirees, liens = [], collections.Counter(), 0
    for l in d["listings"]:
        for s, ids in vues.items():
            if l["id"] in ids:
                l.setdefault("verif", {})[s] = now
        touches = [mortes[norm(u)] for u in l["urls"] if norm(u) in mortes]
        if touches:
            liens += len(touches)
            l["urls"] = [u for u in l["urls"] if norm(u) not in mortes]
            if not l["urls"]:
                exp[l["id"]] = now
                retirees[touches[0]] += 1
                continue
            for s in set(touches):
                if not any(HOTES[s] == urlparse(u).netloc.lower().removeprefix("www.") for u in l["urls"]):
                    l["sources"] = [x for x in l["sources"] if x != s]
                    if l.get("source") == s and l["sources"]:
                        l["source"] = l["sources"][0]
        garde.append(l)
    d["listings"] = garde
    exp = {k: v for k, v in exp.items() if v > now - 90 * 864e5}
    json.dump(d, open(R / "listings.json", "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(exp, open(f, "w"), separators=(",", ":"))
    print(f"Liens morts retirés : {liens}. Annonces retirées : {sum(retirees.values())} {dict(retirees)}. Restent : {len(garde)}.")

if __name__ == "__main__":
    main()
