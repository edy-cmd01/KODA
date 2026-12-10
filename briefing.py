from ferramentas import hora_atual, clima, listar_tarefas, listar_lembretes
from google_tools import proximos_eventos, ultimos_emails


def _tenta(funcao, *args):
    try:
        return funcao(*args)
    except Exception as e:
        return f"(indisponível: {e})"


def briefing_do_dia() -> str:
    """Junta num resumo só: data e hora, clima de Salvador, agenda dos próximos
    2 dias, e-mails recentes, tarefas e lembretes. Use quando o usuário pedir o
    briefing, o resumo do dia ou disser bom dia."""
    partes = [
        "DATA E HORA: " + str(_tenta(hora_atual)),
        "CLIMA: " + str(_tenta(clima, "Salvador")),
        "AGENDA: " + str(_tenta(proximos_eventos, 2)),
        "E-MAILS RECENTES: " + str(_tenta(ultimos_emails, 5)),
        "TAREFAS: " + str(_tenta(listar_tarefas)),
        "LEMBRETES: " + str(_tenta(listar_lembretes)),
    ]
    return "\n\n".join(partes)