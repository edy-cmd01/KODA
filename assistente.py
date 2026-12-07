import os, json
from dotenv import load_dotenv
from google import genai
from google.genai import types
from ferramentas import hora_atual, clima, adicionar_tarefa, listar_tarefas, concluir_tarefa

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

MODELO = "gemini-3.5-flash-lite"
NOME = "Mauro"  # troque se quiser
ARQ_MEMORIA = "memoria.json"
FERRAMENTAS = [hora_atual, clima, adicionar_tarefa, listar_tarefas, concluir_tarefa]


def carregar_memoria():
    if os.path.exists(ARQ_MEMORIA):
        with open(ARQ_MEMORIA, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def salvar_memoria(fatos):
    with open(ARQ_MEMORIA, "w", encoding="utf-8") as f:
        json.dump(fatos, f, ensure_ascii=False, indent=2)


def criar_chat(fatos):
    texto_memoria = "\n".join(f"- {f}" for f in fatos) or "(nada ainda)"
    instrucao = (
        f"Você é o assistente pessoal do {NOME}, que mora em Salvador. "
        "Responda em português, curto e direto. "
        "Use as ferramentas sempre que precisar de hora, clima ou tarefas, em vez de inventar.\n"
        f"O que você sabe sobre ele:\n{texto_memoria}"
    )
    return client.chats.create(
        model=MODELO,
        config=types.GenerateContentConfig(
            system_instruction=instrucao,
            tools=FERRAMENTAS,  # a biblioteca chama as funções sozinha
        ),
    )


fatos = carregar_memoria()
chat = criar_chat(fatos)

print("Comandos: 'lembre: <fato>', 'memoria', 'esquecer', 'sair'")
while True:
    msg = input("Você: ").strip()
    if not msg:
        continue
    if msg.lower() == "sair":
        break
    if msg.lower().startswith("lembre:"):
        fatos.append(msg[7:].strip())
        salvar_memoria(fatos)
        chat = criar_chat(fatos)
        print("Assistente: Anotado!")
        continue
    if msg.lower() == "memoria":
        print("\n".join(f"- {f}" for f in fatos) or "Memória vazia.")
        continue
    if msg.lower() == "esquecer":
        fatos = []
        salvar_memoria(fatos)
        chat = criar_chat(fatos)
        print("Assistente: Memória apagada.")
        continue

    try:
        resposta = chat.send_message(msg)
        print("Assistente:", resposta.text)
    except Exception as e:
        print("Erro:", e)  # mostra o erro sem fechar o programa