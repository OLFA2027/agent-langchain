"""Étape 3 : interface Gradio qui appelle l'API LangServe."""
import os

import gradio as gr
import requests

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000/invoke")


def chat_with_agent(question):
    if not question or not question.strip():
        return "Écrivez d'abord une question."
    try:
        r = requests.post(API_URL, json={"input": question}, timeout=120)
        r.raise_for_status()
        return r.json()["output"]
    except requests.ConnectionError:
        return "L'API ne répond pas. Lancez d'abord : python server.py"
    except requests.Timeout:
        return "L'agent a mis trop de temps à répondre."
    except (requests.RequestException, KeyError, ValueError) as e:
        return f"Erreur de l'API : {e}. Consultez le terminal du serveur."


demo = gr.Interface(
    fn=chat_with_agent,
    inputs=gr.Textbox(lines=2, label="Question", placeholder="Posez-moi une question..."),
    outputs=gr.Textbox(label="Réponse", lines=6),
    title="Agent LangChain avec Gradio",
    examples=["Combien font sqrt(144) + 5 ?", "Parlez-moi de la Tunisie"],
    flagging_mode="never",
)

if __name__ == "__main__":
    demo.launch(server_name=os.environ.get("HOTE", "127.0.0.1"), server_port=7860)
