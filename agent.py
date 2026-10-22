import os
import requests

MODELE = os.environ.get("MODELE", "qwen2.5:7b-instruct")
URL_OLLAMA = "http://localhost:11434/api/chat"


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
    print(interrogerModele([{"role": "user", "content": "Réponds en un mot : quelle est la capitale du Québec ?"}]))