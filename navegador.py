import os
import re
import sys
import html
import threading
import subprocess
from pathlib import Path
from urllib.parse import quote_plus
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor

# ---------- Configuração ----------
BASE = Path(__file__).resolve().parent          # pasta do KODA (funciona com qualquer nome)
PERFIL = str(BASE / "perfil_koda")              # Chrome do KODA, com os logins salvos
PASTA_BU = BASE / "teste_bu"                    # pasta do agente_bu.py
PY_BU = PASTA_BU / "venv_bu" / "Scripts" / "python.exe"

LARG, ALT = 1280, 800
LIMITE = 8000
FECHAR_DEPOIS = 60  # segundos sem uso até fechar o Chrome
PERIGOSAS = ("comprar", "finalizar", "pagar", "confirmar", "enviar", "publicar",
             "postar", "excluir", "apagar", "assinar", "aceito", "concordo")

_exec = ThreadPoolExecutor(max_workers=1)  # o Playwright roda sempre na mesma thread
_estado = {"p": None, "nav": None, "page": None}
_timer = {"t": None}


# ---------- Funções internas ----------
def _tem_playwright():
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return False


def _ler_http(endereco):
    """Lê uma página sem navegador (usado na nuvem)."""
    if not endereco.startswith("http"):
        endereco = "https://" + endereco
    req = Request(endereco, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    try:
        with urlopen(req, timeout=20) as r:
            bruto = r.read().decode(r.headers.get_content_charset() or "utf-8", errors="replace")
    except Exception as e:
        return f"ERRO ao abrir {endereco}: {e}"
    bruto = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", bruto)
    titulo = re.search(r"(?is)<title>(.*?)</title>", bruto)
    titulo = html.unescape(titulo.group(1).strip()) if titulo else ""
    texto = html.unescape(re.sub(r"(?s)<[^>]+>", "\n", bruto))
    linhas = [l.strip() for l in texto.splitlines() if l.strip()]
    return f"Página: {titulo}\nEndereço: {endereco}\n\n" + "\n".join(linhas)[:LIMITE]


def _agendar_fechar():
    if _timer["t"] is not None:
        _timer["t"].cancel()
    if _estado["nav"] is None:
        return
    t = threading.Timer(FECHAR_DEPOIS, lambda: _exec.submit(_fechar))
    t.daemon = True
    t.start()
    _timer["t"] = t


def _no_thread(funcao, *args):
    if not _tem_playwright():
        return "O navegador só funciona no PC. Aqui na nuvem não dá pra abrir."
    try:
        resultado = _exec.submit(funcao, *args).result(timeout=120)
    except Exception as e:
        resultado = f"ERRO no navegador: {type(e).__name__}: {e}"
    if funcao is not _fechar:
        _agendar_fechar()
    return resultado


def _pagina():
    """Abre o Chrome do KODA (ou reaproveita o que já está aberto)."""
    page = _estado["page"]
    if page is not None and not page.is_closed():
        return page
    from playwright.sync_api import sync_playwright
    if _estado["p"] is None:
        _estado["p"] = sync_playwright().start()
    if _estado["nav"] is not None:
        try:
            _estado["nav"].close()
        except Exception:
            pass
    nav = _estado["p"].chromium.launch_persistent_context(
        PERFIL,
        channel="chrome",
        headless=False,
        viewport={"width": LARG, "height": ALT},
        args=["--disable-blink-features=AutomationControlled"],
        ignore_default_args=["--no-sandbox", "--enable-automation"],
    )
    _estado["nav"] = nav
    _estado["page"] = nav.pages[0] if nav.pages else nav.new_page()
    return _estado["page"]


def _ler(page):
    """Devolve título, endereço e o texto visível da página."""
    try:
        page.wait_for_load_state("domcontentloaded", timeout=15000)
        page.wait_for_timeout(1500)
    except Exception:
        pass
    linhas = [l.strip() for l in page.inner_text("body").splitlines() if l.strip()]
    texto = "\n".join(linhas)
    return f"Página: {page.title()}\nEndereço: {page.url}\n\n{texto[:LIMITE]}"


def _abrir(endereco):
    if not endereco.startswith("http"):
        endereco = "https://" + endereco
    page = _pagina()
    page.goto(endereco, timeout=30000)
    return _ler(page)


def _clicar(texto):
    page = _pagina()
    tentativas = [
        page.get_by_role("button", name=texto),
        page.get_by_role("link", name=texto),
        page.get_by_text(texto),
    ]
    for alvo in tentativas:
        try:
            alvo.first.click(timeout=4000)
            return _ler(page)
        except Exception:
            continue
    return f"Não achei nada clicável com o texto '{texto}'."


def _digitar(campo, texto, enter):
    page = _pagina()
    tentativas = [
        page.get_by_label(campo),
        page.get_by_placeholder(campo),
        page.get_by_role("textbox", name=campo),
        page.get_by_role("searchbox"),
    ]
    for alvo in tentativas:
        try:
            alvo.first.fill(texto, timeout=4000)
            if enter:
                alvo.first.press("Enter")
            return _ler(page)
        except Exception:
            continue
    return f"Não achei o campo '{campo}'."


def _fechar():
    try:
        if _estado["nav"] is not None:
            _estado["nav"].close()
    except Exception:
        pass
    try:
        if _estado["p"] is not None:
            _estado["p"].stop()
    except Exception:
        pass
    _estado.update(p=None, nav=None, page=None)


# ---------- Ferramentas que o KODA usa ----------
def abrir_site(endereco: str) -> str:
    """Abre um site e devolve o texto da página.
    Use o endereço oficial do site (ex.: mercadolivre.com.br)."""
    if not _tem_playwright():
        return _ler_http(endereco)
    return _no_thread(_abrir, endereco)


def pesquisar_na_web(termo: str) -> str:
    """Pesquisa um termo na internet (DuckDuckGo) e devolve a lista de resultados."""
    url = "html.duckduckgo.com/html/?q=" + quote_plus(termo)
    if not _tem_playwright():
        texto = _ler_http(url)
    else:
        texto = _no_thread(_abrir, url)
    if "Past Year" in texto:  # tira a lista de países e filtros do topo
        cabeca = "\n".join(texto.splitlines()[:2])
        texto = cabeca + "\n\n" + texto.split("Past Year", 1)[1].strip()
    return texto


def clicar(texto: str, confirmado: bool = False) -> str:
    """Clica num botão ou link da página aberta pelo texto que aparece nele e devolve
    a página nova. Para botões de comprar, pagar, enviar, publicar ou apagar, só use
    confirmado=True depois que o usuário disser claramente que pode."""
    if not confirmado and any(p in texto.lower() for p in PERIGOSAS):
        return (f"Parei antes de clicar em '{texto}'. Pergunte ao usuário se pode "
                "continuar e, se ele disser sim, chame de novo com confirmado=True.")
    return _no_thread(_clicar, texto)


def digitar(campo: str, texto: str, enter: bool = False) -> str:
    """Escreve um texto num campo da página aberta (pelo nome ou dica do campo, ex.:
    'Buscar') e, se enter=True, aperta Enter. Devolve a página nova. Nunca digite senha."""
    return _no_thread(_digitar, campo, texto, enter)


def fechar_navegador() -> str:
    """Fecha o navegador do KODA quando o usuário pedir."""
    _no_thread(_fechar)
    return "Navegador fechado."


def _achar_chrome():
    caminhos = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
    ]
    return next((c for c in caminhos if c.exists()), None)


def fazer_login(site: str) -> str:
    """Abre um site num Chrome normal (sem automação) com o perfil do KODA, pra o
    USUÁRIO fazer login ele mesmo. O login fica salvo pras próximas vezes.
    Nunca digite senha."""
    if not _tem_playwright():
        return "Login só funciona no PC."
    chrome = _achar_chrome()
    if chrome is None:
        return "Não achei o Google Chrome instalado no PC."
    fechar_navegador()  # libera o perfil_koda
    if not site.startswith("http"):
        site = "https://" + site
    subprocess.Popen([str(chrome), f"--user-data-dir={PERFIL}", "--no-first-run", site])
    return ("Abri o site num Chrome normal com o perfil do KODA. Faça o login você "
            "mesmo e depois FECHE essa janela. Aí eu já entro logado nas próximas vezes.")


def modo_agente(tarefa: str) -> str:
    """Faz uma tarefa longa na web sozinho, com muitos passos (comparar, filtrar,
    ordenar, navegar por várias páginas). Usa os sites onde o usuário já está
    logado. Demora alguns minutos. Nunca para comprar, pagar ou digitar senha."""
    if not PY_BU.exists():
        return f"O modo agente só funciona no PC (não achei {PY_BU})."
    script = PASTA_BU / "agente_bu.py"
    if not script.exists():
        return f"Não achei o script do agente em: {script}"
    fechar_navegador()  # libera o perfil_koda pro agente
    try:
        r = subprocess.run(
            [str(PY_BU), str(script), tarefa],
            cwd=PASTA_BU, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=600,
        )
    except subprocess.TimeoutExpired:
        return "O modo agente demorou mais de 10 minutos e eu parei."
    saida = r.stdout.strip()
    if "RESULTADO:" in saida:
        return saida.split("RESULTADO:", 1)[1].strip()[:4000]
    return "ERRO no modo agente: " + (r.stderr or saida)[-1500:]


if __name__ == "__main__":
    print(modo_agente("abra google.com e diga o título da página"))
