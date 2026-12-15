# KODA – Assistente pessoal com IA

![KODA](koda.png)

O KODA é um assistente pessoal que eu estou desenvolvendo em Python. Ele conversa por texto e voz, usa a API do Google Gemini e consegue executar tarefas no navegador sozinho, no "modo agente".

Projeto pessoal, em desenvolvimento, feito para estudar IA aplicada, integração com APIs e automação.

## O que ele faz

- **Conversa com IA** usando o Google Gemini
- **Responde em voz** com edge-tts
- **Integra com serviços do Google** <!-- CONFIRA: quais? ex.: Agenda, Gmail -->
- **Modo agente:** abre o navegador e executa tarefas sozinho com Playwright
- **Briefing do dia:** resumo com os últimos e-mails e o clima
- **Acesso pelo celular** na rede local, protegido por senha

## Tecnologias

- Python
- Streamlit (interface web)
- Google Gemini API (`google-genai`)
- edge-tts (voz)
- Playwright (automação do navegador)
- python-dotenv (variáveis de ambiente)

## Estrutura

| Arquivo | Função |
|---|---|
| `app.py` | Interface web em Streamlit |
| `assistente.py` | Lógica principal do assistente |
| `modelos.py` | Configuração dos modelos de IA |
| `ferramentas.py` | Ferramentas que a IA pode usar |
| `google_tools.py` | Integração com serviços do Google |
| `navegador.py` | Modo agente com Playwright |
|  `briefing.py` |  Monta o resumo do dia (e-mails e clima) |
|  `nuvem.py` |  Roda na nuvem a parte pesada, como o modo agente do navegador |
| `teste.py` | Teste rápido da conexão com o Gemini |

## Como rodar

1. Clone o repositório e entre na pasta.
2. Crie e ative um ambiente virtual:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   ```
3. Instale as dependências:
   ```
   pip install -r requirements.txt
   playwright install
   ```
4. Crie um arquivo `.env` na raiz:
   ```
   GEMINI_API_KEY=sua_chave_aqui
   KODA_SENHA=sua_senha_aqui
   ```
5. Rode:
   ```
   streamlit run app.py
   ```

Para abrir pelo celular na mesma rede:
```
streamlit run app.py --server.address 0.0.0.0
```
E acesse `http://IP-DO-PC:8501` no navegador do celular.

## Próximos passos

- Servidor próprio com FastAPI
- Modelos de IA rodando localmente
- Login por usuário

## Autor

**Edelmário dos Santos Pugas**
Estudante de Análise e Desenvolvimento de Sistemas
[LinkedIn](https://www.linkedin.com/in/edelmario-pugas-801207439/)
