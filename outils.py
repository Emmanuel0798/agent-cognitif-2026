"""File `./outils.py`"""
import operator
import ast
import os

OPERATEURS_PERMIS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
    ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def calculer(expression):
    """Évalue une expression arithmétique : nombres, + - * / // % **, parenthèses."""
    arbre = ast.parse(str(expression).strip(), mode="eval")
    return evaluerNoeud(arbre.body)


def evaluerNoeud(noeud):
    if isinstance(noeud, ast.Constant) and isinstance(noeud.value, (int, float)):
        return noeud.value
    if isinstance(noeud, ast.BinOp) and type(noeud.op) in OPERATEURS_PERMIS:
        gauche = evaluerNoeud(noeud.left)
        droite = evaluerNoeud(noeud.right)
        if isinstance(noeud.op, ast.Pow) and abs(droite) > 1000:
            raise ValueError("exposant trop grand")
        return OPERATEURS_PERMIS[type(noeud.op)](gauche, droite)
    if isinstance(noeud, ast.UnaryOp) and type(noeud.op) in OPERATEURS_PERMIS:
        return OPERATEURS_PERMIS[type(noeud.op)](evaluerNoeud(noeud.operand))
    raise ValueError("expression refusée : seule l'arithmétique est permise")


def chercherPrix(produit):
    """Lit le prix d'un produit dans prix.txt (une ligne par produit : clavier;45)."""
    recherche = str(produit).strip().lower()
    with open("prix.txt", encoding="utf-8") as fichier:
        for ligne in fichier:
            if ";" not in ligne:
                continue
            nom, prix = ligne.strip().split(";", 1)
            if nom.strip().lower() == recherche:
                return prix.strip()
    return f"produit inconnu : {produit}"

def verifierNomDeFichier(nom):
    """Les outils fichiers restent dans le dossier courant : ni chemin absolu, ni remontée."""
    nom = str(nom).strip()
    if not nom or os.path.isabs(nom) or "/" in nom or "\\" in nom or nom in (".", ".."):
        raise ValueError(f"nom de fichier refusé : {nom}")
    return nom


def lireFichier(nom):
    with open(verifierNomDeFichier(nom), encoding="utf-8") as fichier:
        return fichier.read()


def ecrireFichier(nom, contenu):
    with open(verifierNomDeFichier(nom), "w", encoding="utf-8") as fichier:
        fichier.write(str(contenu))
    return f"{nom} écrit ({len(str(contenu))} caractères)"


def supprimerFichier(nom):
    os.remove(verifierNomDeFichier(nom))
    return f"{nom} supprimé"


OUTILS = {"calculer": calculer, "chercherPrix": chercherPrix,
          "lireFichier": lireFichier, "ecrireFichier": ecrireFichier, "supprimerFichier": supprimerFichier}
OUTILS_EN_LECTURE = {"calculer", "chercherPrix", "lireFichier"}
OUTILS_EN_ECRITURE = {"ecrireFichier", "supprimerFichier"}