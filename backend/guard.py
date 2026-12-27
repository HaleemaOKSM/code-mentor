"""Garde-fou : l'avatar ne peut pas affirmer un test réussi sans preuve d'exécution.

Latifa a déjà sa propre protection dans sanitize_reply. Celle-ci est une seconde couche,
appliquée au niveau du backend, sur toutes les réponses quelle que soit leur origine.
"""
import re

CLAIM = re.compile(r"(tests?|pytest).{0,40}(pass|réussi|ok|succès|nombre|réussite)", re.I)


def guard_claims(out: dict, report: dict | None) -> dict:
    has_proof = bool(report and report.get("executed") and report.get("sha256"))
    text = out.get("speech", "") + " " + out.get("display_md", "")
    if not has_proof and CLAIM.search(text):
        out["speech"] = "Je n'ai pas encore de preuve d'exécution des tests."
        out["display_md"] = "Aucun test n'a été exécuté pour l'instant."
        out["emotion"] = "concerned"
    return out
