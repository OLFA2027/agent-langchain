"""Étape 1 : agent LangChain avec deux outils (calculatrice et Wikipédia)."""
import ast
import math
import operator
import os
import re

import requests
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda
from langchain_core.tools import tool

load_dotenv()  # lit le fichier .env

CONSIGNE = ("Tu es un assistant qui répond en français, brièvement. Utilise la calculatrice "
            "pour tout calcul et wikipedia pour vérifier un fait. Si un outil échoue, dis-le "
            "et n'invente pas son résultat.")

OPERATEURS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
              ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow,
              ast.USub: operator.neg}


def _evaluer(n):
    """Arithmétique seulement : eval() exécuterait n'importe quel code."""
    if isinstance(n, ast.Constant) and type(n.value) in (int, float):
        return n.value
    if isinstance(n, ast.BinOp) and type(n.op) in OPERATEURS:
        a, b = _evaluer(n.left), _evaluer(n.right)
        if isinstance(n.op, ast.Pow) and (abs(a) > 1e6 or abs(b) > 100):
            raise ValueError("puissance trop grande")
        return OPERATEURS[type(n.op)](a, b)
    if isinstance(n, ast.UnaryOp) and type(n.op) in OPERATEURS:
        return OPERATEURS[type(n.op)](_evaluer(n.operand))
    if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
            and n.func.id == "sqrt" and len(n.args) == 1):
        return math.sqrt(_evaluer(n.args[0]))
    raise ValueError("expression non autorisée")


@tool
def calculatrice(expression: str) -> str:
    """Calcule une expression, par exemple "12 * 8" ou "sqrt(144) + 5"."""
    try:
        return f"{_evaluer(ast.parse(expression.strip(), mode='eval').body):.12g}"
    except Exception as e:
        return f"Erreur de calcul : {e}"


@tool
def wikipedia(sujet: str) -> str:
    """Donne le début de l'article Wikipédia en français sur un sujet."""
    try:
        r = requests.get(
            "https://fr.wikipedia.org/w/api.php", timeout=10,
            headers={"User-Agent": "agent-langchain-exercice/1.0"},
            params={"action": "query", "format": "json", "prop": "extracts", "exintro": 1,
                    "explaintext": 1, "generator": "search", "gsrsearch": sujet, "gsrlimit": 1})
        r.raise_for_status()
        pages = r.json().get("query", {}).get("pages", {})
        for page in pages.values():
            return f"{page['title']} : {page.get('extract', '')[:1500]}"
        return "Aucun article trouvé."
    except Exception as e:
        return f"Wikipédia est inaccessible ({type(e).__name__})."


class ModeleDemo(BaseChatModel):
    """Faux LLM à règles fixes, pour tester l'application sans clé API."""

    @property
    def _llm_type(self):
        return "demo"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        dernier = messages[-1]
        if isinstance(dernier, ToolMessage):
            message = AIMessage(f"[Mode démo] Résultat de l'outil {dernier.name} : {dernier.content}")
        else:
            texte = str(dernier.content)
            calcul = re.search(r"(sqrt\(|\(|\d)[\d\s.+\-*/()]*\d\)?", texte)
            sujet = re.search(r"parle[zr]?-moi (?:de |du |d')(.+)", texte, re.I)
            if calcul and re.search(r"sqrt|\d\s*[+\-*/]", calcul.group()):
                appel = ("calculatrice", {"expression": calcul.group()})
            elif sujet:
                appel = ("wikipedia", {"sujet": sujet.group(1).strip(" ?.")})
            else:
                appel = None
            message = (AIMessage("", tool_calls=[{"name": appel[0], "args": appel[1], "id": "demo"}])
                       if appel else AIMessage("[Mode démo] Aucun LLM n'est configuré : ajoutez "
                                               "une clé dans .env pour une vraie réponse."))
        return ChatResult(generations=[ChatGeneration(message=message)])


def charger_llm():
    if not os.environ.get("OPENAI_API_KEY"):
        print("OPENAI_API_KEY absente : mode démo, sans vrai LLM.")
        return ModeleDemo()
    if not os.environ.get("MODELE"):
        raise SystemExit("Indiquez le nom du modèle avec MODELE dans le fichier .env.")
    from langchain_openai import ChatOpenAI
    # OPENAI_BASE_URL, si elle est définie, permet un autre service compatible.
    return ChatOpenAI(model=os.environ["MODELE"], timeout=60)


agent_brut = create_agent(charger_llm(), tools=[calculatrice, wikipedia], system_prompt=CONSIGNE)


def interroger(question: str) -> str:
    etat = agent_brut.invoke({"messages": [HumanMessage(question)]},
                             config={"recursion_limit": 12})
    for m in etat["messages"]:  # équivalent de verbose=True
        for appel in getattr(m, "tool_calls", None) or []:
            print(f"[outil] {appel['name']}({appel['args']})", flush=True)
    return etat["messages"][-1].text


# Entrée et sortie en texte simple, pour l'API et l'interface.
agent = RunnableLambda(interroger).with_types(input_type=str, output_type=str)

if __name__ == "__main__":
    print(agent.invoke("Combien font sqrt(144) + 5 ?"))
