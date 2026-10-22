"""./agent.py"""
import os
import requests

from outils import OUTILS
from decodage import couperAvantObservation, extraireAction

PROMPT_SYSTEME = open("prompt-systeme.txt", encoding="utf-8").read()
MODELE = os.environ.get("MODELE", "qwen2.5:7b-instruct")
URL_OLLAMA = "http://localhost:11434/api/chat"

def executerOutil(nomOutil, arguments):
    print("outil", nomOutil)
    outil = OUTILS.get(nomOutil)
    if outil is None:
        return f"outil inconnu : {nomOutil}"
    resultat = str(outil(*arguments))
    return resultat


def interrogerModele(messages, sequencesArret=None):
    """Envoie la conversation au modèle et renvoie le texte de sa réponse."""
    cleApi = os.environ.get("CLE_API")
    if cleApi:  # plan B : un fournisseur en ligne compatible OpenAI (Hugging Face, Groq...)
        reponse = requests.post(
            os.environ["URL_MODELE"],
            headers={"Authorization": f"Bearer {cleApi}"},
            json={"model": MODELE, "messages": messages, "temperature": 0, "stop": sequencesArret or []},
            timeout=120,
        )
        reponse.raise_for_status()
        return reponse.json()["choices"][0]["message"]["content"]
    reponse = requests.post(  # plan A : Ollama sur votre portable
        URL_OLLAMA,
        json={"model": MODELE, "messages": messages, "stream": False,
              "options": {"temperature": 0, "stop": sequencesArret or []}},
        timeout=600,
    )
    reponse.raise_for_status()
    return reponse.json()["message"]["content"]


if __name__ == "__main__":
    question = "je veux acheter 3 casques et 2 webcame. ?"
    message = [{"role":"system", "content":PROMPT_SYSTEME},{"role":"user","content":question}]
    reponse = interrogerModele(message, ["Observation"])
    print("REPONSE")
    print(reponse)

    decoupage = couperAvantObservation(reponse)
    # print("DECOUPAGE")
    # print(decoupage)
    action = extraireAction(decoupage)
    print("ACTIONS")
    print(action)

    nomOutil, arguments = action
    observation = executerOutil(nomOutil, arguments)
    print("OBSERVATION")
    print(observation)

    observationEnObjet = {"role":"user","content": f"Observation : {observation}"}
    print(observationEnObjet)
    message.append(observationEnObjet)
    reponse = interrogerModele(message)
    print("REPONSE")
    print(reponse)    