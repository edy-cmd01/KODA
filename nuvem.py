import json
import os

from googleapiclient.discovery import build

from google_tools import _credenciais

NOME_PLANILHA = "KODA dados"
_cache = {"id": None}


def _sheets():
    return build("sheets", "v4", credentials=_credenciais())


def _id_planilha():
    """Acha a planilha do KODA no Drive, ou cria se não existir."""
    if _cache["id"]:
        return _cache["id"]
    drive = build("drive", "v3", credentials=_credenciais())
    busca = (f"name='{NOME_PLANILHA}' and trashed=false and "
             "mimeType='application/vnd.google-apps.spreadsheet'")
    achados = drive.files().list(q=busca, fields="files(id)").execute().get("files", [])
    if achados:
        _cache["id"] = achados[0]["id"]
    else:
        nova = _sheets().spreadsheets().create(
            body={"properties": {"title": NOME_PLANILHA}}, fields="spreadsheetId"
        ).execute()
        _cache["id"] = nova["spreadsheetId"]
    return _cache["id"]


def _linhas():
    r = _sheets().spreadsheets().values().get(
        spreadsheetId=_id_planilha(), range="A:B"
    ).execute()
    return r.get("values", [])


def _ler_local(nome):
    arq = f"{nome}.json"
    if os.path.exists(arq):
        with open(arq, encoding="utf-8") as f:
            return json.load(f)
    return []


def ler(nome):
    """Lê uma lista (tarefas, lembretes, memoria) da planilha."""
    try:
        for linha in _linhas():
            if linha and linha[0] == nome:
                return json.loads(linha[1]) if len(linha) > 1 else []
        # primeira vez: leva o que estava no arquivo local pra planilha
        dados = _ler_local(nome)
        if dados:
            salvar(nome, dados)
        return dados
    except Exception:
        return _ler_local(nome)


def salvar(nome, dados):
    """Grava a lista na planilha e guarda uma cópia local."""
    texto = json.dumps(dados, ensure_ascii=False)
    try:
        linhas = _linhas()
        posicao = len(linhas) + 1
        for i, linha in enumerate(linhas, start=1):
            if linha and linha[0] == nome:
                posicao = i
                break
        _sheets().spreadsheets().values().update(
            spreadsheetId=_id_planilha(),
            range=f"A{posicao}:B{posicao}",
            valueInputOption="RAW",
            body={"values": [[nome, texto]]},
        ).execute()
    except Exception:
        pass
    with open(f"{nome}.json", "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)