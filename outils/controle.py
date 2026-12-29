#!/usr/bin/env python3
"""Contrôle le résultat d'un passage avant publication.

python3 outils/controle.py <nouveau listings.json> <nouveau expirees.json>
Compare avec data/ du dépôt. Sort en erreur au moindre doute, sans rien écrire.
"""
import json, re, sys, time

CHAMPS = {"id", "urls", "url", "sources", "source", "prix", "charges", "surface", "pieces", "chambres",
          "arrondissement", "ville", "dept", "quartier", "etage", "ascenseur", "meuble", "dpe", "agence",
          "particulier", "honoraires", "disponibilite", "alertes", "pointsForts", "pointsFaibles",
          "resume", "createdAt", "verif"}
JOUR = 86400000
TEL = re.compile(r"(?<![\d.,])(?:\+33\s?|0)[1-9](?:[\s.\-]?\d{2}){4}(?!\d)")
MAIL = re.compile(r"[\w.+-]+@[\w-]+\.\w{2,}")


def controle(ancien, nouveau, exp_ancien, exp_nouveau, maintenant):
    err = []
    A = {l["id"]: l for l in ancien["listings"]}
    L = nouveau["listings"]
    N = {l["id"]: l for l in L}
    if len(N) != len(L):
        err.append(f"{len(L) - len(N)} identifiants en double")
    if not ancien["updatedAt"] < nouveau["updatedAt"] <= maintenant + 3600000:
        err.append("updatedAt n'est pas plus récent que celui du site")
    connus = {c for l in A.values() for c in l} | CHAMPS
    for l in L:
        inconnus = set(l) - connus
        if inconnus:
            err.append(f"{l['id']} : champs inattendus {sorted(inconnus)}")
        if l["id"] in A:
            continue
        if not l.get("urls") or not all(u.startswith("https://") for u in l["urls"]):
            err.append(f"{l['id']} : lien absent ou non https")
        if l.get("dept") not in (75, 92, 93, 94) or not 0 < (l.get("prix") or 0) <= 2500:
            err.append(f"{l['id']} : hors zone ou hors budget")
        texte = json.dumps({k: v for k, v in l.items() if k not in ("urls", "url", "id", "createdAt", "verif")}, ensure_ascii=False)
        if TEL.search(texte) or MAIL.search(texte):
            err.append(f"{l['id']} : téléphone ou adresse mail")
        if len(l.get("resume") or "") > 400:
            err.append(f"{l['id']} : résumé trop long, texte peut-être recopié")
    partis = set(A) - set(N)
    vieux = {i for i in partis if maintenant - A[i]["createdAt"] > 45 * JOUR}
    sans_raison = partis - vieux - set(exp_nouveau)
    if sans_raison:
        err.append(f"{len(sans_raison)} annonces disparues sans raison, ex. {sorted(sans_raison)[:3]}")
    if set(exp_ancien) - set(exp_nouveau):
        print("Note : d'anciennes entrées ont quitté expirees.json")
    if len(partis - vieux) > 0.4 * len(A):
        err.append(f"{len(partis - vieux)} annonces retirées sur {len(A)}, trop pour un passage normal")
    print(f"avant {len(A)}, après {len(N)}, nouvelles {len(set(N) - set(A))}, "
          f"expirées {len(partis - vieux)}, plus de 45 jours {len(vieux)}")
    return err


if __name__ == "__main__":
    lire = lambda p: json.load(open(p, encoding="utf-8"))
    try:
        exp = lire("data/expirees.json")
    except FileNotFoundError:
        exp = {}
    e = controle(lire("data/listings.json"), lire(sys.argv[1]), exp, lire(sys.argv[2]), time.time() * 1000)
    print("\n".join(e[:20]) if e else "Contrôle bon.")
    sys.exit(bool(e))
