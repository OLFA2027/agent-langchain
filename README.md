# Agent LangChain, LangServe et Gradio

`app.py` (interface, port 7860) -> `server.py` (API LangServe, port 8000) -> `agent.py` (agent et outils)

## Lancer

```
pip install -r requirements.txt
python server.py
```

Dans un **second** terminal :

```
python app.py
```

Ouvrir http://localhost:7860. La documentation de l'API est sur http://localhost:8000/docs.

## Utiliser un vrai LLM

Sans clé, l'application tourne en mode démo : un faux LLM à règles fixes appelle les outils.
Pour un vrai LLM, copier `.env.example` sous le nom `.env`, puis remplir `OPENAI_API_KEY` et `MODELE`.

## Docker

```
docker build -t langchain-agent .
docker run --rm -p 8000:8000 -p 7860:7860 langchain-agent
```

Avec une clé, ajouter `--env-file .env` après `--rm`. L'image ne contient jamais la clé.

L'application n'a pas d'authentification : ne pas l'exposer sur Internet telle quelle.
