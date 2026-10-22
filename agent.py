"""File `./agent.py`"""
import os
import requests

from outils import OUTILS
from decodage import couperAvantObservation, extraireAction, extraireReponse

PROMPT_SYSTEME = open("prompt-systeme.txt", encoding="utf-8").read()
MODELE = os.environ.get("MODELE", "qwen2.5:7b-instruct")
URL_OLLAMA = "http://localhost:11434/api/chat"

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


if __name__ == "__main__":
    question = "je veux acheter 3 casques et 2 webcame ?"

    message = [{"role": "system", "content": PROMPT_SYSTEME}, {"role": "user", "content": question}]

    for tour in range(1, 11):
        reponse = interrogerModele(message, ["Observation"])
        reponse = couperAvantObservation(reponse)

        message.append({"role": "assistant", "content": reponse})

        print("REPONSE")
        print(reponse)

        reponseFinale = extraireReponse(reponse)

        if reponseFinale is not None:
            print("RÉPONSE FINALE")
            print(reponseFinale)
            break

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

        message.append(observationEnObjet)

    else:
        print("Limite de sécurité atteinte : aucune Réponse finale après 10 tours.")
