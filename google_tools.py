import os
import json
from datetime import datetime, timedelta, timezone

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Agenda: ler e criar eventos. Gmail: só leitura.
ESCOPOS = [
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/gmail.readonly",
]
ESCOPOS.append(ESCOPOS[0].rsplit("/", 1)[0] + "/drive.file")
FUSO = "America/Bahia"


def _credenciais():
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", ESCOPOS)
    else:
        # Na nuvem: lê o token guardado nos Secrets do Streamlit
        try:
            import streamlit as st
            if "GOOGLE_TOKEN" in st.secrets:
                info = json.loads(st.secrets["GOOGLE_TOKEN"])
                creds = Credentials.from_authorized_user_info(info, ESCOPOS)
        except Exception:
            pass

    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        return creds

    # Só no PC: abre o navegador pra fazer login
    flow = InstalledAppFlow.from_client_secrets_file("credentials.json", ESCOPOS)
    creds = flow.run_local_server(port=0)
    with open("token.json", "w") as f:
        f.write(creds.to_json())
    return creds

def proximos_eventos(dias: int = 7) -> str:
    """Lista os eventos da agenda do Google nos próximos dias."""
    try:
        servico = build("calendar", "v3", credentials=_credenciais())
        agora = datetime.now(timezone.utc)
        resultado = servico.events().list(
            calendarId="primary",
            timeMin=agora.isoformat(),
            timeMax=(agora + timedelta(days=dias)).isoformat(),
            singleEvents=True,
            orderBy="startTime",
            maxResults=10,
        ).execute()
        eventos = resultado.get("items", [])
        if not eventos:
            return f"Nenhum evento nos próximos {dias} dias."
        linhas = []
        for e in eventos:
            inicio = e["start"].get("dateTime", e["start"].get("date"))
            linhas.append(f"{inicio[:16].replace('T', ' ')} - {e.get('summary', '(sem título)')}")
        return "\n".join(linhas)
    except Exception as erro:
        return f"Não consegui ler a agenda: {erro}"


def criar_evento(titulo: str, data: str, hora: str = "", duracao_min: int = 60) -> str:
    """Cria um evento na agenda do Google.
    data no formato AAAA-MM-DD. hora no formato HH:MM (vazia = evento de dia inteiro).
    """
    try:
        servico = build("calendar", "v3", credentials=_credenciais())
        if hora:
            inicio = datetime.strptime(f"{data} {hora}", "%Y-%m-%d %H:%M")
            fim = inicio + timedelta(minutes=duracao_min)
            corpo = {
                "summary": titulo,
                "start": {"dateTime": inicio.isoformat(), "timeZone": FUSO},
                "end": {"dateTime": fim.isoformat(), "timeZone": FUSO},
            }
        else:
            dia = datetime.strptime(data, "%Y-%m-%d")
            corpo = {
                "summary": titulo,
                "start": {"date": dia.strftime("%Y-%m-%d")},
                "end": {"date": (dia + timedelta(days=1)).strftime("%Y-%m-%d")},
            }
        servico.events().insert(calendarId="primary", body=corpo).execute()
        quando = f"{data} às {hora}" if hora else f"{data} (dia inteiro)"
        return f"Evento criado: {titulo} em {quando}."
    except Exception as erro:
        return f"Não consegui criar o evento: {erro}"


def ultimos_emails(quantidade: int = 5) -> str:
    """Mostra remetente, assunto e um trecho dos e-mails mais recentes da caixa de entrada."""
    try:
        servico = build("gmail", "v1", credentials=_credenciais())
        lista = servico.users().messages().list(
            userId="me", q="in:inbox", maxResults=quantidade
        ).execute().get("messages", [])
        if not lista:
            return "Caixa de entrada vazia."
        linhas = []
        for m in lista:
            msg = servico.users().messages().get(
                userId="me", id=m["id"], format="metadata",
                metadataHeaders=["From", "Subject"],
            ).execute()
            cab = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
            linhas.append(
                f"De: {cab.get('From', '?')} | Assunto: {cab.get('Subject', '(sem assunto)')} | {msg.get('snippet', '')[:100]}"
            )
        return "\n".join(linhas)
    except Exception as erro:
        return f"Não consegui ler os e-mails: {erro}"


# Rodando este arquivo direto, ele faz o login e testa
if __name__ == "__main__":
    print(proximos_eventos())
    print()
    print(ultimos_emails(3))