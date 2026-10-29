"""File `./decodage.py`"""
import re
import ast 

EXPRESSION_ACTION = re.compile(r"^\s*\**Action\**\s*:\s*([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)\s*$", re.MULTILINE)
EXPRESSION_REPONSE = re.compile(r"^\s*\**Réponse\**\s*:\s*(.*)", re.MULTILINE | re.DOTALL)
EXPRESSION_OBSERVATION = re.compile(r"^\s*\**Observation\**\s*:", re.MULTILINE)


def couperAvantObservation(texte):
    """Le modèle a tendance à inventer la suite : on ne garde que ce qui précède la première Observation."""
    return EXPRESSION_OBSERVATION.split(texte, maxsplit=1)[0].strip()


def analyserArguments(texteArguments):
    """Transforme le contenu des parenthèses en tuple de textes : "clavier" -> ("clavier",)."""
    texteArguments = texteArguments.strip()
    if not texteArguments:
        return ()
    try:
        valeurs = ast.literal_eval("(" + texteArguments + ",)")
    except (ValueError, SyntaxError):
        return (texteArguments.strip("\"' "),)
    return tuple(str(valeur) for valeur in valeurs)


def extraireAction(texte):
    """Renvoie (nomOutil, arguments) pour la première Action du texte, ou None."""
    correspondance = EXPRESSION_ACTION.search(texte)
    if not correspondance:
        return None
    return correspondance.group(1), analyserArguments(correspondance.group(2))


def extraireReponse(texte):
    correspondance = EXPRESSION_REPONSE.search(texte)
    return correspondance.group(1).strip() if correspondance else None