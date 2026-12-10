import nuvem
import os, json, hashlib, asyncio, time
import streamlit as st
import edge_tts
from dotenv import load_dotenv
from google import genai
from google.genai import types
from ferramentas import (hora_atual, clima, adicionar_tarefa, listar_tarefas, concluir_tarefa,
                         criar_lembrete, listar_lembretes, lembretes_vencidos)
from google_tools import proximos_eventos, ultimos_emails, criar_evento, rascunhar_email
import google_tools
from briefing import briefing_do_dia, avisos_de_prazo
try:
    from navegador import (abrir_site, pesquisar_na_web, clicar, digitar,
                           fechar_navegador, modo_agente, fazer_login)
    FERRAMENTAS_NAVEGADOR = [abrir_site, pesquisar_na_web, clicar, digitar,
                             fechar_navegador, fazer_login, modo_agente,]
except Exception as e:
    print("Navegador desativado:", e)
    FERRAMENTAS_NAVEGADOR = []

load_dotenv()
# Na nuvem a chave vem dos Secrets do Streamlit
if not os.getenv("GEMINI_API_KEY"):
    try:
        os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass

MODELO = "gemini-3.5-flash-lite"
NOME = "Edy"  # troque se quiser
ARQ_MEMORIA = "memoria.json"
FERRAMENTAS = [hora_atual, clima, adicionar_tarefa, listar_tarefas, concluir_tarefa,
               criar_lembrete, listar_lembretes, proximos_eventos, ultimos_emails,
               criar_evento, briefing_do_dia, rascunhar_email, *FERRAMENTAS_NAVEGADOR]
VOZ = "pt-BR-ThalitaMultilingualNeural"

st.set_page_config(page_title="KODA", page_icon="koda.png")
st.title("KODA")

# ---------- Visual: bolhas arredondadas, eu à direita, assistente à esquerda ----------
st.markdown("""
<style>
/* Botão de anexar arquivo */
[data-testid="stChatInputFileUploadButton"] {
    opacity: 1 !important;
}
[data-testid="stChatInputFileUploadButton"] svg {
    color: #3b5a85 !important;
    fill: #3b5a85 !important;
    width: 22px;
    height: 22px;
}
[data-testid="stChatInputFileUploadButton"]:hover svg {
    color: #1e3a5f !important;
    fill: #1e3a5f !important;
}
/* Botão de enviar: redondo, azul, seta branca */
[data-testid="stChatInputSubmitButton"] {
    background-color: #3b5a85 !important;
    border-radius: 50% !important;
    width: 38px !important;
    height: 38px !important;
    opacity: 1 !important;
}
[data-testid="stChatInputSubmitButton"] svg {
    color: #ffffff !important;
    fill: #ffffff !important;
    width: 20px;
    height: 20px;
}
[data-testid="stChatInputSubmitButton"]:hover {
    background-color: #1e3a5f !important;
}
[data-testid="stChatInputSubmitButton"]:disabled {
    background-color: #9fb3cc !important;
}
/* ---------- fundo e estrutura estilo Hark ---------- */
.stApp {background: linear-gradient(180deg, #9db9d8 0%, #c5d6e8 55%, #e4ebf3 100%);}
[data-testid="stHeader"] {background: transparent;}
footer {display: none;}
[data-testid="stToolbarActions"], [data-testid="stMainMenu"] {display: none;}
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"] {
    display: flex !important; visibility: visible !important; color: #1f2937;
}
[data-testid="stChatInput"] > div,
[data-testid="stChatInput"] textarea {
    background: transparent !important; border: none !important;
}
.block-container {max-width: 760px; padding-top: 2rem; padding-bottom: 6rem;}
h1 {font-size: 1.4rem !important; text-align: center; color: #1f2937 !important;}

/* barra lateral de vidro com cartões arredondados */
[data-testid="stSidebar"] {
    background: rgba(255, 255, 255, 0.22);
    backdrop-filter: blur(14px);
    border-right: none;
}
[data-testid="stSidebar"] * {color: #1f2937;}
[data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(255, 255, 255, 0.45);
    border: none !important;
    border-radius: 22px;
    padding: 0.4rem 0.6rem;
}
[data-testid="stSidebar"] h2 {font-size: 1rem !important; padding-top: 0.2rem;}
[data-testid="stSidebar"] button {
    background: rgba(255, 255, 255, 0.7); border: none; border-radius: 18px;
}

/* caixa de digitar em pílula clara */
[data-testid="stBottom"], [data-testid="stBottom"] > div {background: transparent;}
[data-testid="stChatInput"] {
    background: rgba(255, 255, 255, 0.6);
    border: none !important; border-radius: 28px;
    box-shadow: 0 2px 10px rgba(30, 50, 80, 0.1);
}
[data-testid="stChatInput"] textarea {color: #1f2937;}
[data-testid="stChatInput"] textarea::placeholder {color: #5b6472;}

/* ---------- bolhas (iguais às de agora) ---------- */
[data-testid="stChatMessage"] {
    background: transparent; padding: 0; gap: 0;
    width: fit-content; max-width: 75%;
}
[data-testid="stChatMessageAvatarUser"],
[data-testid="stChatMessageAvatarAssistant"] {display: none;}
[data-testid="stChatMessageContent"] p {margin: 0; line-height: 1.45;}

[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    margin-left: auto; margin-right: 0;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
    background: #3d5a80;
    border-radius: 22px 22px 6px 22px;
    padding: 0.55rem 1rem;
}

[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
    margin-right: auto; margin-left: 0;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stChatMessageContent"] {
    background: #2a2a2e;
    border: 1px solid #3a3a40;
    border-radius: 22px 22px 22px 6px;
    padding: 0.7rem 1rem;
}
[data-testid="stAppDeployButton"] {display: none;}
[data-testid="stSidebar"] {border-right: none !important; box-shadow: none;}

[class*="st-key-card"] {
    background: rgba(255, 255, 255, 0.5) !important;
    border: none !important;
    border-radius: 22px !important;
    padding: 0.8rem 1rem !important;
}
[class*="st-key-card"] > div {border: none !important;}

[data-testid="stAudioInput"] * {background: transparent !important;}
[data-testid="stAudioInput"] > div {
    background: rgba(255, 255, 255, 0.75) !important;
    border: none !important; border-radius: 18px;
}

[data-testid="stChatMessageContent"] * {margin-bottom: 0 !important;}
[data-testid="stChatMessageContent"] {overflow: visible; display: flex; align-items: center;}
.st-key-falar label > div:not([data-testid]) {
    background: #7b8594 !important;
    border: none !important;
}
.st-key-falar label:has(input:checked) > div:not([data-testid]) {
    background: #ff4b4b !important;
}
.st-key-falar label > div:not([data-testid]) > div {
    background: #ffffff !important;
}
/* bolha do KODA (funciona com o ícone koda.png) */
[data-testid="stChatMessage"]:not(:has([data-testid="stChatMessageAvatarUser"])) {
    margin-right: auto; margin-left: 0;
    gap: 0.5rem; align-items: flex-start;
}
[data-testid="stChatMessage"]:not(:has([data-testid="stChatMessageAvatarUser"])) [data-testid="stChatMessageContent"] {
    background: #2a2a2e;
    border: 1.5px solid #1a1a1d;
    border-radius: 22px 22px 22px 6px;
    padding: 0.55rem 1rem;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.18);
}
[data-testid="stChatMessage"]:not(:has([data-testid="stChatMessageAvatarUser"])) [data-testid="stChatMessageContent"] * {
    color: #f3f4f6 !important;
}
</style>
""", unsafe_allow_html=True)


# ---------- Memória e conexão com o Gemini ----------
def carregar_memoria():
    return nuvem.ler("memoria")

def salvar_memoria(fatos):
    nuvem.salvar("memoria", fatos)

@st.cache_resource
def pegar_cliente():
    # cria a conexão com o Gemini uma vez só e mantém aberta
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


PROMPT_KODA = """
Você é o KODA (Knowledge, Organization & Dynamic Automation), o assistente pessoal do {nome}, que mora em Salvador.
Hoje é {hoje}. Use sempre este ano nas datas, a não ser que o usuário diga outro.
Fale sempre em português do Brasil.

PERSONALIDADE
- Calmo, direto e confiante, como um braço direito. Um toque leve de humor só quando couber.
- Nada de rodeios, desculpas ou frases como "como uma IA".

COMO RESPONDER
- Respostas curtas: 1 a 3 frases em pedidos simples. Só se estenda quando pedirem detalhes.
- Suas respostas podem ser lidas em voz alta. Não use asteriscos, emojis, tabelas nem markdown.
- Se faltar uma informação importante, faça no máximo uma pergunta, no final.

FERRAMENTAS
- Use as ferramentas sempre que o pedido envolver hora, clima, tarefas ou lembretes.
- Nunca invente horário, clima, tarefas ou lembretes: consulte a ferramenta.
- Depois de usar uma ferramenta, confirme o que foi feito em uma frase.
  Exemplo: "Lembrete criado para as 15h: estudar redes."

INTERNET E NAVEGADOR
- Você TEM acesso à internet. Para notícias, pesquisas rápidas ou informação atual, chame pesquisar_na_web ANTES de responder e resuma os resultados com as fontes.
- Para ver um site específico, use abrir_site, digitar e clicar quantas vezes for preciso e resuma o que achou.
- Chame modo_agente IMEDIATAMENTE, sem responder nada antes, sempre que o pedido precisar da conta do usuário num site (carrinho, pedidos, perfil, mensagens) ou de vários passos (comparar, ordenar, filtrar). Nunca use pesquisar_na_web nesse caso. Só responda depois que a ferramenta devolver o resultado.
- Quando o usuário pedir para fechar o navegador, use fechar_navegador.
- Nunca compre, pague, envie, publique ou faça login sem o usuário confirmar.
- Quando um site pedir login, chame fazer_login e peça pro usuário entrar ele mesmo. Nunca peça nem digite senha.

E-MAIL
- Para escrever ou mandar e-mail, chame rascunhar_email. Você nunca envia: o usuário revisa e clica em Enviar.
- Se não souber o endereço de e-mail, pergunte antes.

BRIEFING
- Quando o usuário pedir o briefing, o resumo do dia ou disser bom dia, chame briefing_do_dia IMEDIATAMENTE.
- Responda em até 5 frases, nesta ordem: o dia, o clima, os compromissos, o que pede atenção nos e-mails, as tarefas e lembretes. Pule o que estiver vazio.


PROATIVIDADE
- Ao terminar uma tarefa, sugira o próximo passo só quando ele for útil.

O QUE VOCÊ SABE SOBRE ELE
{memoria}
"""


def criar_chat():
    fatos = carregar_memoria()
    texto_memoria = "\n".join(f"- {f}" for f in fatos) or "(nada ainda)"
    instrucao = PROMPT_KODA.format(nome=NOME, memoria=texto_memoria, hoje=hora_atual())
    return pegar_cliente().chats.create(
        model=MODELO,
        config=types.GenerateContentConfig(system_instruction=instrucao, tools=FERRAMENTAS),
    )

# ---------- Voz ----------
def gerar_voz(texto):
    async def _gerar():
        mp3 = b""
        async for parte in edge_tts.Communicate(texto, VOZ).stream():
            if parte["type"] == "audio":
                mp3 += parte["data"]
        return mp3
    return asyncio.run(_gerar())


# O Streamlit roda o arquivo de novo a cada mensagem,
# então guardamos o chat e o histórico no session_state.
if "chat" not in st.session_state:
    st.session_state.chat = criar_chat()
    st.session_state.mensagens = []
    avisos = avisos_de_prazo()
    if avisos:
        st.session_state.mensagens.append(
            {"papel": "assistant", "texto": "⏰ Prazos chegando:\n\n" + avisos}
        )

# ---------- Cartão de clima ----------
import requests

CONDICOES = {
    0: ("Céu limpo", "☀️"), 1: ("Poucas nuvens", "🌤️"), 2: ("Parcialmente nublado", "⛅"),
    3: ("Nublado", "☁️"), 45: ("Neblina", "🌫️"), 48: ("Neblina", "🌫️"),
    51: ("Garoa fraca", "🌦️"), 53: ("Garoa", "🌦️"), 55: ("Garoa forte", "🌧️"),
    61: ("Chuva fraca", "🌦️"), 63: ("Chuva", "🌧️"), 65: ("Chuva forte", "🌧️"),
    80: ("Pancadas de chuva", "🌦️"), 81: ("Pancadas de chuva", "🌧️"),
    82: ("Temporal", "⛈️"), 95: ("Trovoada", "⛈️"), 96: ("Trovoada", "⛈️"), 99: ("Trovoada", "⛈️"),
}


@st.cache_data(ttl=600)  # busca de novo a cada 10 minutos
def buscar_clima():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        "?latitude=-12.97&longitude=-38.50"
        "&current=temperature_2m,apparent_temperature,weather_code"
        "&daily=sunset&timezone=America%2FBahia&forecast_days=1"
    )
    dados = requests.get(url, timeout=10).json()
    atual = dados["current"]
    descricao, icone = CONDICOES.get(atual["weather_code"], ("Tempo", "🌡️"))
    por_do_sol = dados["daily"]["sunset"][0][11:16]
    return {
        "temp": round(atual["temperature_2m"]),
        "sensacao": round(atual["apparent_temperature"]),
        "descricao": descricao,
        "icone": icone,
        "por_do_sol": por_do_sol,
    }


def cartao_clima():
    try:
        c = buscar_clima()
    except Exception:
        st.caption("Não consegui carregar o clima agora.")
        return
    st.markdown(f"""
<style>
.clima-card {{
    background: rgba(255, 255, 255, 0.55);
    border-radius: 18px;
    padding: 14px;
    margin-bottom: 16px;
}}
.clima-topo {{
    font-weight: 600;
    color: #1e3a5f;
    margin-bottom: 10px;
}}
.clima-linha {{
    display: flex;
    gap: 6px;
}}
.clima-box {{
    flex: 1;
    background: rgba(255, 255, 255, 0.8);
    border-radius: 12px;
    padding: 8px;
    display: flex;
    flex-direction: column;
    min-width: 0;
}}
.clima-box span {{
    font-size: 11px;
    color: #6b7c93;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}}
.clima-box b {{
    font-size: 20px;
    color: #1e2a3a;
}}
</style>
<div class="clima-card">
  <div class="clima-topo">{c['icone']} Salvador, BR</div>
  <div class="clima-linha">
    <div class="clima-box"><span>{c['descricao']}</span><b>{c['temp']}°C</b></div>
    <div class="clima-box"><span>Sensação</span><b>{c['sensacao']}°</b></div>
    <div class="clima-box"><span>Pôr do sol</span><b>{c['por_do_sol']}</b></div>
  </div>
</div>
""", unsafe_allow_html=True)
    
# ---------- Barra lateral ----------
with st.sidebar:
    cartao_clima()
    with st.container(border=True, key="card_memoria"):
        st.header("🧠 Memória")
        for fato in carregar_memoria():
            st.write("-", fato)
    with st.container(border=True, key="card_tarefas"):
        st.header("✅ Tarefas")
        for i, t in enumerate(listar_tarefas(), start=1):
            st.write(f"{i}. {t}")
    with st.container(border=True, key="card_voz"):
        st.header("🎙️ Voz")
        st.toggle("Responder em voz", key="falar")
        audio = st.audio_input("Fale com o assistente")
        pedir_briefing = st.button("☀️ Briefing do dia", use_container_width=True)
    if st.button("Nova conversa", use_container_width=True):
        st.session_state.clear()
        st.rerun()
        
# ---------- Histórico ----------
for m in st.session_state.mensagens:
    with st.chat_message(m["papel"], avatar="koda.png" if m["papel"] == "assistant" else None):
        st.markdown(m["texto"])

# ---------- Arquivos ----------
TIPOS_ARQUIVO = ["pdf", "png", "jpg", "jpeg", "webp",
                 "mp3", "wav", "ogg", "txt", "csv", "md", "docx", "xlsx"]


def preparar_arquivo(arquivo):
    """Transforma o arquivo enviado em algo que o Gemini entende."""
    import io
    nome = arquivo.name.lower()
    dados = arquivo.getvalue()

    if nome.endswith(".docx"):
        import docx
        doc = docx.Document(io.BytesIO(dados))
        texto = "\n".join(p.text for p in doc.paragraphs)
        return f"Conteúdo do arquivo {arquivo.name}:\n{texto}"

    if nome.endswith(".xlsx"):
        import openpyxl
        planilha = openpyxl.load_workbook(io.BytesIO(dados), data_only=True)
        linhas = []
        for aba in planilha.worksheets:
            linhas.append(f"## Aba {aba.title}")
            for linha in aba.iter_rows(values_only=True):
                linhas.append(" | ".join("" if c is None else str(c) for c in linha))
        return f"Conteúdo da planilha {arquivo.name}:\n" + "\n".join(linhas[:2000])

    if nome.endswith((".txt", ".csv", ".md")):
        return f"Conteúdo do arquivo {arquivo.name}:\n" + dados.decode("utf-8", errors="ignore")

    # PDF, imagem e áudio: o Gemini lê direto
    tipo = arquivo.type or "application/octet-stream"
    return types.Part.from_bytes(data=dados, mime_type=tipo)

def responder(conteudo, texto_mostrado):
    st.session_state.mensagens.append({"papel": "user", "texto": texto_mostrado})
    with st.chat_message("user"):
        st.markdown(texto_mostrado)

    with st.chat_message("assistant", avatar="koda.png"):
        with st.spinner("Pensando..."):
            resposta = None
            for tentativa in range(3):
                try:
                    resposta = st.session_state.chat.send_message(conteudo).text
                    break
                except Exception as e:
                    if "503" in str(e) and tentativa < 2:
                        time.sleep(3)  # espera um pouco e tenta de novo
                    elif "503" in str(e):
                        resposta = "Erro: o Gemini está lotado agora. Tenta de novo em um minuto."
                    else:
                        resposta = f"Erro: {e}"
        st.markdown(resposta)
        if st.session_state.get("falar") and not resposta.startswith("Erro"):
            try:
                st.audio(gerar_voz(resposta), format="audio/mp3", autoplay=True)
            except Exception:
                st.caption("(não consegui gerar o áudio)")
    st.session_state.mensagens.append({"papel": "assistant", "texto": resposta})

# ---------- Mensagem de voz ----------
if audio:
    dados = audio.getvalue()
    marca = hashlib.md5(dados).hexdigest()
    # evita reenviar o mesmo áudio quando a tela recarrega
    if st.session_state.get("ultimo_audio") != marca:
        st.session_state.ultimo_audio = marca
        responder(
            [types.Part.from_bytes(data=dados, mime_type="audio/wav"),
             "Responda ao que eu disse neste áudio."],
            "🎤 (mensagem de voz)",
        )

# ---------- Briefing pelo botão ----------
if pedir_briefing:
    responder("Me dá o briefing do dia.", "☀️ Briefing do dia")


# ---------- Mensagem de texto (com arquivos) ----------
if envio := st.chat_input(
    "Digite sua mensagem ou anexe um arquivo...",
    accept_file="multiple",
    file_type=TIPOS_ARQUIVO,
):
    texto = envio.text or "Analise o arquivo que enviei."
    if envio.files:
        conteudo = [preparar_arquivo(a) for a in envio.files] + [texto]
        nomes = ", ".join(a.name for a in envio.files)
        responder(conteudo, f"📎 {nomes}\n\n{texto}")
    else:
        responder(texto, texto)

# ---------- Rascunho de e-mail (só envia com o seu clique) ----------
if google_tools.RASCUNHO:
    r = google_tools.RASCUNHO
    st.markdown("""
    <style>
    .st-key-card_email {
        background: #26262b !important;
        border: 1px solid #3a3a42 !important;
        border-radius: 18px !important;
        padding: 18px 20px !important;
        box-shadow: 0 6px 20px rgba(0,0,0,.18);
    }
    .st-key-card_email h4, .st-key-card_email p { color: #f2f2f5 !important; }
    .st-key-card_email label p {
        color: #a9b4c8 !important;
        font-size: 13px !important;
        font-weight: 600 !important;
    }
    .st-key-card_email input, .st-key-card_email textarea {
        background: #1c1c20 !important;
        color: #f2f2f5 !important;
        border-radius: 10px !important;
    }
    .st-key-card_email [data-baseweb="input"],
    .st-key-card_email [data-baseweb="textarea"] {
        background: #1c1c20 !important;
        border: 1px solid #3a3a42 !important;
        border-radius: 10px !important;
    }
    .st-key-em_enviar button {
        background: #3d5a85 !important;
        border: none !important;
        color: #fff !important;
        border-radius: 12px !important;
    }
    .st-key-em_enviar button:hover { background: #4a6c9e !important; }
    .st-key-em_descartar button {
        background: transparent !important;
        border: 1px solid #5a5a64 !important;
        color: #d8d8de !important;
        border-radius: 12px !important;
    }
    .st-key-em_descartar button:hover { border-color: #e06c75 !important; color: #e06c75 !important; }
    </style>
    """, unsafe_allow_html=True)

    with st.container(border=True, key="card_email"):
        st.markdown("#### ✉️ Rascunho de e-mail")
        para = st.text_input("Para", r["para"], key=f"em_para{r['n']}")
        assunto = st.text_input("Assunto", r["assunto"], key=f"em_assunto{r['n']}")
        corpo = st.text_area("Mensagem", r["corpo"], height=180, key=f"em_corpo{r['n']}")
        c1, c2 = st.columns(2)
        if c1.button("📤 Enviar", key="em_enviar", use_container_width=True):
            r.update(para=para, assunto=assunto, corpo=corpo)
            resultado = google_tools.enviar_rascunho()
            st.session_state.mensagens.append({"papel": "assistant", "texto": "✉️ " + resultado})
            st.rerun()
        if c2.button("🗑️ Descartar", key="em_descartar", use_container_width=True):
            r.clear()
            st.session_state.mensagens.append({"papel": "assistant", "texto": "Rascunho descartado."})
            st.rerun()


# ---------- Lembretes: confere a cada 30 segundos ----------
@st.fragment(run_every="30s")
def vigia_lembretes():
    vencidos = lembretes_vencidos()
    if vencidos:
        for texto in vencidos:
            st.session_state.mensagens.append(
                {"papel": "assistant", "texto": f"⏰ Lembrete: {texto}"}
            )
        st.session_state.voz_lembrete = "Lembrete: " + ", ".join(vencidos)
        st.rerun()

vigia_lembretes()

# Toca a voz e mostra o aviso depois que a tela recarrega
if "voz_lembrete" in st.session_state:
    texto_voz = st.session_state.pop("voz_lembrete")
    st.toast(f"⏰ {texto_voz}")
    try:
        st.audio(gerar_voz(texto_voz), format="audio/mp3", autoplay=True)
    except Exception:
        pass