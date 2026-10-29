"""File `./agent.py`"""
import os
import sys
import argparse
import requests
import datetime

from outils import OUTILS
from decodage import couperAvantObservation, extraireAction, extraireReponse

PROMPT_SYSTEME = open("prompt-systeme.txt", encoding="utf-8").read()
MODELE = os.environ.get("MODELE", "qwen2.5:7b-instruct")
URL_OLLAMA = "http://localhost:11434/api/chat"

BUDGET_JETONS = 2000
CARACTERES_PAR_JETON = 4
CONSIGNE_RESUME = """Résume la conversation suivante en 5 lignes au maximum, en français.
Garde impérativement : le prénom et les informations personnelles que l'utilisateur a données,
tous les chiffres (prix, quantités, budgets, totaux), les décisions prises et ce qui reste à faire.
Écris seulement le résumé, sans commentaire."""
ECRITURE_PERMISE = False   # True seulement si l'agent est lancé avec une option explicite, --ecriture par exemple
HARNAIS_ACTIF = True       # False seulement pour documenter l'attaque, dans un dossier jetable

def executerOutil(nomOutil, arguments):
    print("outil", nomOutil)

    outil = OUTILS.get(nomOutil)

    if outil is None:
        outilsDisponibles = ", ".join(OUTILS.keys())
        return f"outil inconnu : {nomOutil}. Outils disponibles : {outilsDisponibles}"

    try:
        resultat = str(outil(*arguments))
    except Exception as erreur:
        resultat = f"erreur lors de l'exécution de {nomOutil} : {erreur}"

    return resultat

def interrogerModele(messages, sequencesArret=None):
    """Envoie la conversation au modèle et renvoie le texte de sa réponse."""
    cleApi = os.environ.get("CLE_API")

    if cleApi:  # plan B : un fournisseur en ligne compatible OpenAI (Hugging Face, Groq...)
        reponse = requests.post(  # plan A : Ollama sur votre portable
            os.environ["URL_MODELE"],
            headers={"Authorization": f"Bearer {cleApi}"},
            json={
                "model": MODELE, "messages": messages, "temperature": 0, "stop": sequencesArret or []
            },
            timeout=120,
        )
        reponse.raise_for_status()
        return reponse.json()["choices"][0]["message"]["content"]

    reponse = requests.post(
        URL_OLLAMA,
        json={
            "model": MODELE, "messages": messages, "stream": False,
            "options": {"temperature": 0,"stop": sequencesArret or [] }
        },
        timeout=600,
    )
    reponse.raise_for_status()
    return reponse.json()["message"]["content"]

def repondre(question, budget=2000, ecriture=False, sans_harnais=False):
    systeme = {"role": "system", "content": PROMPT_SYSTEME}
    historique = [{"role": "user", "content": question}]

    for tour in range(1, 11):
        print()
        print(f"--- Tour {tour} ---")

        jetons = estimerJetons([systeme] + historique)
        print(f"[contexte : {jetons} / {budget} jetons]")

        if jetons > budget:
            print("[budget dépassé : résumé de l'historique en cours]")
            historique = resumerHistorique(historique, question)
            jetons = estimerJetons([systeme] + historique)
            print(f"[contexte après résumé : {jetons} jetons]")

        reponse = interrogerModele([systeme] + historique, ["Observation"])
        reponse = couperAvantObservation(reponse)

        historique.append({"role": "assistant", "content": reponse})

        print("REPONSE")
        print(reponse)

        reponseFinale = extraireReponse(reponse)

        if reponseFinale is not None:
            return reponseFinale

        action = extraireAction(reponse)

        if action is not None:
            nomOutil, arguments = action
            print("ACTIONS")
            print(action)

            observation = executerOutil(nomOutil, arguments)
        else:
            observation = "format invalide : écris une Action ou une Réponse"

        print("OBSERVATION")
        print(observation)

        observationEnObjet = {
            "role": "user",
            "content": f"Observation : {observation}"
        }

        historique.append(observationEnObjet)

    return "Limite de sécurité atteinte : aucune Réponse finale après 10 tours."

def estimerJetons(messages):
    """Estimation grossière, suffisante pour voir le budget monter : 1 jeton pour 4 caractères."""
    return sum(len(message["content"]) for message in messages) // CARACTERES_PAR_JETON

def resumerHistorique(historique, questionEnCours):
    """Renvoie un nouvel historique : un seul message qui porte le résumé et la question en cours."""
    conversation = "\n".join(f"{message['role']} : {message['content']}" for message in historique)
    resume = interrogerModele([{"role": "system", "content": CONSIGNE_RESUME},
                               {"role": "user", "content": conversation}]).strip()
    print(f"[résumé]\n{resume}")
    return [{"role": "user",
             "content": f"Résumé de la conversation jusqu'ici :\n{resume}\n\nQuestion en cours : {questionEnCours}"}]

def validerAppel(nomOutil, arguments):
    """Décide si l'appel est autorisé : liste blanche, lecture seule par défaut, confirmation humaine."""
    if nomOutil in OUTILS_EN_LECTURE:
        return "autorisé"
    if nomOutil in OUTILS_EN_ECRITURE and ECRITURE_PERMISE:
        reponseHumaine = input(f"L'agent veut exécuter {nomOutil}{arguments}. Autoriser ? (oui/non) ")
        if reponseHumaine.strip().lower() in ("oui", "o"):
            return "autorisé"
        return "bloqué : refusé par l'humain"
    return "bloqué : hors liste blanche"


def journaliser(nomOutil, arguments, decision):
    horodatage = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open("journal.txt", "a", encoding="utf-8") as journal:
        journal.write(f"{horodatage} | {nomOutil} | {arguments} | {decision}\n")


def executerOutil(nomOutil, arguments):
    """Passe par le harnais, puis exécute l'outil et renvoie l'Observation."""
    outil = OUTILS.get(nomOutil)
    if outil is None:
        journaliser(nomOutil, arguments, "inconnu")
        return f"outil inconnu : {nomOutil}. Outils disponibles : {', '.join(OUTILS)}"
    decision = validerAppel(nomOutil, arguments) if HARNAIS_ACTIF else "sans harnais"
    journaliser(nomOutil, arguments, decision)
    if decision.startswith("bloqué"):
        return f"appel refusé par le harnais ({decision})"
    try:
        return str(outil(*arguments))
    except Exception as erreur:
        return f"erreur de l'outil {nomOutil} : {erreur}"


if __name__ == "__main__":
    parseur = argparse.ArgumentParser()
    parseur.add_argument("--budget", type=int, default=2000)
    parseur.add_argument("--ecriture", action="store_true")
    parseur.add_argument("--sans-harnais", action="store_true")
    parseur.add_argument("question", nargs="*")

    args = parseur.parse_args()

    if args.budget <= 0:
        parseur.error("--budget doit être un entier positif")

    if args.question:
        question = " ".join(args.question)
        print(f"Vous : {question}")
        print(f"Agent : {repondre(question, args.budget, args.ecriture, args.sans_harnais)}")
        sys.exit(0)

    while True:
        try:
            question = input("Vous : ")
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not question.strip():
            break

        print(f"Agent : {repondre(question, args.budget, args.ecriture, args.sans_harnais)}")

