import os
import json
import time
import base64
from email.mime.text import MIMEText
from datetime import datetime, timedelta, timezone

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Agenda: ler e criar eventos. Gmail: ler e enviar (só com o clique do usuário).
ESCOPOS = [
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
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
    data no formato AAAA-MM-DD, sempre com o ano certo (use a data de hoje do prompt).
    hora no formato HH:MM (vazia = evento de dia inteiro).
    """
    from zoneinfo import ZoneInfo
    try:
        dia = datetime.strptime(data, "%Y-%m-%d")
    except ValueError:
        return "ERRO: use a data no formato AAAA-MM-DD."
    hoje = datetime.now(ZoneInfo("America/Bahia")).date()
    if dia.date() < hoje:
        return (f"ERRO: a data {data} já passou (hoje é {hoje:%Y-%m-%d}). "
                "Corrija o ano e chame de novo.")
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
            corpo = {
                "summary": titulo,
                "start": {"date": dia.strftime("%Y-%m-%d")},
                "end": {"date": (dia + timedelta(days=1)).strftime("%Y-%m-%d")},
            }
        servico.events().insert(calendarId="primary", body=corpo).execute()
        quando = f"{dia:%d/%m/%Y} às {hora}" if hora else f"{dia:%d/%m/%Y} (dia inteiro)"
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


# ---------- E-mail com aprovação ----------
RASCUNHO = {}  # o rascunho que aparece na tela esperando o seu clique


def rascunhar_email(para: str, assunto: str, corpo: str) -> str:
    """Prepara um e-mail e mostra na tela pro usuário revisar. NÃO envia: quem envia
    é o usuário, clicando em Enviar. Use quando ele pedir pra escrever ou mandar um
    e-mail. para = endereço de e-mail completo."""
    if "@" not in para:
        return "ERRO: preciso do endereço de e-mail completo. Pergunte ao usuário."
    RASCUNHO.clear()
    RASCUNHO.update(para=para.strip(), assunto=assunto.strip(), corpo=corpo.strip(),
                    n=time.time_ns())
    return ("Rascunho pronto e mostrado na tela. Diga em uma frase que ele pode "
            "revisar e clicar em Enviar. Não repita o texto do e-mail.")


def enviar_rascunho() -> str:
    """Só para o botão Enviar da tela. Não é ferramenta do KODA."""
    if not RASCUNHO:
        return "Nenhum rascunho para enviar."
    try:
        msg = MIMEText(RASCUNHO["corpo"], "plain", "utf-8")
        msg["To"] = RASCUNHO["para"]
        msg["Subject"] = RASCUNHO["assunto"]
        bruto = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        servico = build("gmail", "v1", credentials=_credenciais())
        servico.users().messages().send(userId="me", body={"raw": bruto}).execute()
        para = RASCUNHO["para"]
        RASCUNHO.clear()
        return f"E-mail enviado para {para}."
    except Exception as erro:
        return f"Não consegui enviar: {erro}"


# Rodando este arquivo direto, ele faz o login e testa
if __name__ == "__main__":
    print(proximos_eventos())
    print()
    print(ultimos_emails(3))