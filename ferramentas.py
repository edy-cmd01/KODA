import json, os, requests
from datetime import datetime
from zoneinfo import ZoneInfo

ARQ_TAREFAS = "tarefas.json"


def hora_atual() -> str:
    """Retorna a data e a hora atuais em Salvador (Bahia)."""
    agora = datetime.now(ZoneInfo("America/Bahia"))
    return agora.strftime("%d/%m/%Y %H:%M")


def clima(cidade: str) -> dict:
    """Retorna a previsão dos próximos 3 dias de uma cidade: máxima, mínima e chance de chuva."""
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": cidade, "count": 1, "language": "pt"},
        timeout=10,
    ).json()
    if not geo.get("results"):
        return {"erro": "cidade não encontrada"}
    lugar = geo["results"][0]
    prev = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lugar["latitude"],
            "longitude": lugar["longitude"],
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "auto",
            "forecast_days": 3,
        },
        timeout=10,
    ).json()
    return {"cidade": lugar["name"], "previsao": prev["daily"]}


def _ler_tarefas() -> list:
    if os.path.exists(ARQ_TAREFAS):
        with open(ARQ_TAREFAS, encoding="utf-8") as f:
            return json.load(f)
    return []


def _salvar_tarefas(tarefas: list) -> None:
    with open(ARQ_TAREFAS, "w", encoding="utf-8") as f:
        json.dump(tarefas, f, ensure_ascii=False, indent=2)


def adicionar_tarefa(texto: str) -> str:
    """Adiciona uma tarefa na lista de afazeres do usuário."""
    tarefas = _ler_tarefas()
    tarefas.append(texto)
    _salvar_tarefas(tarefas)
    return f"Tarefa adicionada: {texto}"


def listar_tarefas() -> list:
    """Lista todas as tarefas pendentes do usuário, na ordem em que foram criadas."""
    return _ler_tarefas()


def concluir_tarefa(numero: int) -> str:
    """Remove da lista a tarefa de número informado (começando em 1), quando o usuário diz que terminou."""
    tarefas = _ler_tarefas()
    if numero < 1 or numero > len(tarefas):
        return "Número de tarefa inválido."
    feita = tarefas.pop(numero - 1)
    _salvar_tarefas(tarefas)
    return f"Concluída: {feita}"

import json, os
from datetime import datetime

ARQ_LEMBRETES = "lembretes.json"

def _ler_lembretes():
    if os.path.exists(ARQ_LEMBRETES):
        with open(ARQ_LEMBRETES, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def _salvar_lembretes(lista):
    with open(ARQ_LEMBRETES, "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=2)

def criar_lembrete(texto: str, data_hora: str) -> str:
    """Cria um lembrete. data_hora no formato 'AAAA-MM-DD HH:MM', horário de Salvador.
    Use hora_atual antes para saber a data e a hora de agora."""
    try:
        datetime.strptime(data_hora, "%Y-%m-%d %H:%M")
    except ValueError:
        return "Formato inválido. Use AAAA-MM-DD HH:MM."
    lista = _ler_lembretes()
    lista.append({"texto": texto, "quando": data_hora, "avisado": False})
    _salvar_lembretes(lista)
    return f"Lembrete criado: {texto} em {data_hora}"

def listar_lembretes() -> list:
    """Lista os lembretes que ainda não tocaram."""
    return [f"{l['quando']} - {l['texto']}" for l in _ler_lembretes() if not l["avisado"]]

def lembretes_vencidos() -> list:
    """Uso interno do app: devolve os lembretes que já passaram da hora."""
    agora = datetime.now().strftime("%Y-%m-%d %H:%M")
    lista = _ler_lembretes()
    vencidos = []
    for l in lista:
        if not l["avisado"] and l["quando"] <= agora:
            l["avisado"] = True
            vencidos.append(l["texto"])
    if vencidos:
        _salvar_lembretes(lista)
    return vencidos