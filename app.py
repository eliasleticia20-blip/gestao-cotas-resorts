import os
import html
import json
import hmac
import hashlib
import pickle
import re
import time
import uuid
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from datetime import date, datetime
import calendar
from decimal import Decimal

import pandas as pd
import streamlit as st

# Utilitários de exibição e exportação de fichas administrativas.
def data_br(valor):
    if not valor:
        return "—"
    try:
        return datetime.strptime(str(valor)[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except (ValueError, TypeError):
        return str(valor)


def gerar_pdf_reserva(ficha):
    """Gera ficha administrativa em memória, sem gravar dados pessoais em disco."""
    from io import BytesIO
    from xml.sax.saxutils import escape
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    fonte = "Helvetica"
    caminho_fonte = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    if os.path.isfile(caminho_fonte):
        if "SalinasSans" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("SalinasSans", caminho_fonte))
        fonte = "SalinasSans"
    azul = colors.HexColor("#102D52")
    dourado = colors.HexColor("#C5A26B")
    cinza = colors.HexColor("#65758B")
    fundo = colors.HexColor("#F3F7FB")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="SalTitle", fontName=fonte, fontSize=18, leading=24, textColor=azul, alignment=TA_CENTER, spaceAfter=8))
    styles.add(ParagraphStyle(name="SalSub", fontName=fonte, fontSize=9, leading=15, textColor=cinza, alignment=TA_CENTER, spaceAfter=14))
    styles.add(ParagraphStyle(name="SalHead", fontName=fonte, fontSize=11, leading=16, textColor=azul, spaceBefore=13, spaceAfter=8))
    styles.add(ParagraphStyle(name="SalBody", fontName=fonte, fontSize=9, leading=15, textColor=azul))
    styles.add(ParagraphStyle(name="SalFoot", fontName=fonte, fontSize=8, leading=12, textColor=cinza))
    def txt(v):
        return escape(str(v) if v not in (None, "") else "—")
    def linha(campo, valor):
        return [Paragraph(f"<b>{txt(campo)}</b>", styles["SalBody"]), Paragraph(txt(valor), styles["SalBody"])]
    def tabela(pares):
        t = Table([linha(k, v) for k, v in pares], colWidths=[48*mm, 126*mm], hAlign="LEFT")
        t.setStyle(TableStyle([("BACKGROUND", (0,0),(-1,-1),fundo), ("VALIGN",(0,0),(-1,-1),"TOP"), ("LEFTPADDING",(0,0),(-1,-1),10), ("RIGHTPADDING",(0,0),(-1,-1),10), ("TOPPADDING",(0,0),(-1,-1),7), ("BOTTOMPADDING",(0,0),(-1,-1),7), ("LINEBELOW",(0,0),(-1,-2),.4,colors.HexColor("#DCE5EF"))]))
        return t
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=20*mm, bottomMargin=18*mm, title="Ficha de reserva - Salinas Resorts")
    itens = [Paragraph("SALINAS RESORTS", styles["SalTitle"]), Paragraph("FICHA ADMINISTRATIVA DE RESERVA", styles["SalSub"])]
    faixa = Table([[""]], colWidths=[174*mm], rowHeights=[2*mm])
    faixa.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),dourado)]))
    itens += [faixa, Paragraph("Dados da hospedagem", styles["SalHead"]), tabela([("Resort", ficha.get("resort")), ("Cota", ficha.get("cota")), ("Check-in", data_br(ficha.get("checkin"))), ("Check-out", data_br(ficha.get("checkout"))), ("Situação", str(ficha.get("status") or "—").capitalize()), ("ID da reserva", ficha.get("id") or ficha.get("reserva_id"))])]
    hospede = ficha.get("hospede")
    if isinstance(hospede, dict):
        itens += [Paragraph("Hóspede principal", styles["SalHead"]), tabela([("Nome", hospede.get("nome")), ("CPF", hospede.get("cpf")), ("WhatsApp", hospede.get("whatsapp")), ("E-mail", hospede.get("email"))])]
        acompanhantes = ficha.get("acompanhantes") or []
        itens.append(Paragraph("Acompanhantes", styles["SalHead"]))
        if acompanhantes:
            for i, a in enumerate(acompanhantes, 1):
                itens.append(KeepTogether([tabela([("Acompanhante", str(i)), ("Nome", a.get("nome")), ("CPF", a.get("cpf"))]), Spacer(1, 3*mm)]))
        else:
            itens.append(Paragraph("Nenhum acompanhante cadastrado.", styles["SalBody"]))
        itens += [Spacer(1, 5*mm), Paragraph("Versão dos termos aceitos: " + txt(hospede.get("versao_termo")), styles["SalFoot"])]
    else:
        itens += [Spacer(1, 6*mm), Paragraph("Pré-check-in ainda não concluído.", styles["SalBody"])]
    itens += [Spacer(1, 12*mm), Paragraph("Documento gerado pelo sistema de gestão de cotas. Não substitui voucher, confirmação ou autorização oficial do resort.", styles["SalFoot"])]
    doc.build(itens)
    return buffer.getvalue()


# Ícones vetoriais discretos para os componentes HTML do painel.
_ICON_PATHS = {
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/>',
    "check": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="m8 12 3 3 5-6"/>',
    "link": '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7.1-7.1l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7.1 7.1l1.7-1.7"/>',
    "building": '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M9 22v-4h6v4M8 6h.01M12 6h.01M16 6h.01M8 10h.01M12 10h.01M16 10h.01M8 14h.01M12 14h.01M16 14h.01"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "waves": '<path d="M2 8c2.5 0 2.5 2 5 2s2.5-2 5-2 2.5 2 5 2 2.5-2 5-2M2 14c2.5 0 2.5 2 5 2s2.5-2 5-2 2.5 2 5 2 2.5-2 5-2"/>',
}


def icone(nome, tamanho=24, cor="currentColor"):
    caminho = _ICON_PATHS.get(nome, _ICON_PATHS["waves"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(tamanho)}" '
            f'height="{int(tamanho)}" viewBox="0 0 24 24" fill="none" '
            f'stroke="{cor}" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{caminho}</svg>')


# Leitor PDF incorporado ao arquivo original (sem módulo separado).
"""Leitura posicional dos cronogramas Salinas. Requer PyMuPDF."""
try:
    import pymupdf as fitz  # nome atual da biblioteca
except ImportError:  # versões antigas do PyMuPDF
    import fitz

ARQUIVOS_PDF = {
    'Beach Resort': 'Beath Resort.pdf',
    'Exclusive Resort': 'Exclusive Resort.pdf',
    'Park Resort': 'Park Resort.pdf',
    'Premium Resort': 'Premium Resort.pdf',
    'Aqualand': 'Aqualand.pdf',
}
DATA_RE = re.compile(r'^\d{2}/\d{2}/\d{4}$')


def _data_pdf(texto):
    # Equivale a strptime('%d/%m/%Y'), porém bem mais rápido; datas inválidas geram ValueError.
    return datetime(int(texto[6:10]), int(texto[3:5]), int(texto[0:2]))


def ler_pagina(page, resort, numero_pagina, palavras=None):
    if palavras is None:
        palavras = page.get_text('words')
    cabecalho = ' '.join(w[4] for w in sorted((w for w in palavras if 10 < w[1] < 67), key=lambda w:(round(w[1]/9),w[0])))
    if 'Cronograma' not in cabecalho or 'Resort' not in cabecalho:
        return [], None
    partes = re.search(r'(Bloco\s*\d+[^\n]*|Torre\s+[\wÀ-ÿ-]+)', cabecalho, re.I)
    local = partes.group(1).strip() if partes else 'Local não identificado'
    # Retirar textos alheios ao nome do bloco, como títulos de outras seções.
    if local.lower().startswith('bloco'):
        local = re.split(r'\s+(?:COTA|CHECK-IN|20\d{2})\b', local, maxsplit=1, flags=re.I)[0]
    # Identificar coordenadas do cabeçalho da tabela para estabelecer as colunas.
    heads = [w for w in palavras if w[4].upper() in ('COTA', 'CHECK-IN', 'CHECK-OUT') and 55 < w[1] < 105]
    hc = next((w for w in heads if w[4].upper() == 'COTA'), None)
    hi = next((w for w in heads if w[4].upper() == 'CHECK-IN'), None)
    ho = next((w for w in heads if w[4].upper() == 'CHECK-OUT'), None)
    if not all((hc,hi,ho)):
        return [], f'{resort}: página {numero_pagina}, cabeçalho da tabela não identificado'
    lim_cota = (hc[2] + hi[0])/2
    lim_entrada = (hi[2] + ho[0])/2
    lim_saida = ho[2] + 13
    # Rótulos de cotas são células mescladas, centralizadas verticalmente.
    cotas = sorted([((w[1]+w[3])/2, w[4]) for w in palavras if w[0] < lim_cota and w[1] > hc[3] and (w[4].isdigit() or w[4].upper() == 'ADM')])
    if not cotas:
        return [], f'{resort}: página {numero_pagina}, nenhuma cota identificada'
    entradas = sorted([w for w in palavras if lim_cota < (w[0]+w[2])/2 < lim_entrada + 8 and DATA_RE.fullmatch(w[4]) and w[1] > hc[3]], key=lambda w:w[1])
    saidas = [w for w in palavras if lim_entrada < (w[0]+w[2])/2 < lim_saida and DATA_RE.fullmatch(w[4]) and w[1] > hc[3]]
    linhas=[]
    for ent in entradas:
        cy=(ent[1]+ent[3])/2
        sai=min(saidas, key=lambda w:abs((w[1]+w[3])/2-cy), default=None)
        if sai is None or abs((sai[1]+sai[3])/2-cy)>5:
            return [], f'{resort}: página {numero_pagina}, check-out não encontrado'
        # Atribuir pela distância ao centro da célula mesclada, não por ffill.
        cota=min(cotas, key=lambda x:abs(x[0]-cy))[1]
        if cota.upper()=='ADM':
            continue
        try:
            di=_data_pdf(ent[4])
            df=_data_pdf(sai[4])
            if df<=di or (df-di).days>35:
                raise ValueError('intervalo inconsistente')
        except ValueError:
            return [], f'{resort}: página {numero_pagina}, intervalo inválido: {ent[4]} - {sai[4]}'
        outros=[w for w in palavras if w[0]>365 and abs((w[1]+w[3])/2-cy)<4.5 and w[1]>hc[3]]
        periodo=' '.join(w[4] for w in sorted(outros,key=lambda w:w[0]))
        linhas.append({'Cota':str(cota),'Check-in':di,'Check-out':df,'Período':periodo,'Local':local,'Página PDF':numero_pagina})
    if not linhas:
        return [], f'{resort}: página {numero_pagina}, nenhuma data identificada'
    # Todas as cotas numéricas precisam ter pelo menos uma data.
    faltantes={v for _,v in cotas if v.isdigit()}-{x['Cota'] for x in linhas}
    if faltantes:
        return [], f'{resort}: página {numero_pagina}, cotas sem datas: {sorted(faltantes)}'
    return linhas, None


def ler_aqualand(pagina, numero_pagina, palavras=None):
    """Extrai as 26 cotas A-Z das três tabelas anuais do Aqualand.

    Cada letra ocupa duas linhas (dois períodos por ano). A posição da
    letra é centralizada entre essas linhas; por isso usamos proximidade
    vertical em vez de exigir que a letra esteja na mesma linha da data.
    """
    meses = {"jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6,
             "jul": 7, "ago": 8, "set": 9, "out": 10, "nov": 11, "dez": 12}
    if palavras is None:
        palavras = pagina.get_text("words")
    registros = []
    problemas = []
    for inicio, fim in ((100, 232), (232, 364), (364, 500)):
        letras = [w for w in palavras if inicio <= w[0] < inicio + 16
                  and re.fullmatch(r"[A-Z]", w[4]) and w[1] > 80]
        anos = [w for w in palavras if inicio + 67 <= w[0] < inicio + 78
                and re.fullmatch(r"20\d{2}", w[4]) and w[1] > 80]
        datas = [w for w in palavras if inicio + 16 <= w[0] < inicio + 54
                 and re.fullmatch(r"\d{2}/[a-z]{3}", w[4].lower()) and w[1] > 80]
        for ano in anos:
            y = (ano[1] + ano[3]) / 2
            letra = min(letras, key=lambda w: abs((w[1] + w[3]) / 2 - y), default=None)
            if letra is None or abs((letra[1] + letra[3]) / 2 - y) > 10:
                continue
            linha_datas = sorted((w for w in datas if abs((w[1] + w[3]) / 2 - y) < 4.5), key=lambda w: w[0])
            if len(linha_datas) != 2:
                problemas.append(f"Aqualand: página {numero_pagina}, cota {letra[4]}, datas incompletas")
                continue
            try:
                def converter(valor, ano_base):
                    dia, mes = valor.lower().split("/")
                    return datetime(int(ano_base), meses[mes], int(dia))
                di = converter(linha_datas[0][4], ano[4])
                df = converter(linha_datas[1][4], ano[4])
                if df <= di:
                    df = converter(linha_datas[1][4], int(ano[4]) + 1)
                if not 0 < (df - di).days <= 35:
                    raise ValueError("intervalo fora do esperado")
            except (ValueError, KeyError) as exc:
                problemas.append(f"Aqualand: página {numero_pagina}, cota {letra[4]}, datas inválidas: {exc}")
                continue
            registros.append({"Cota": letra[4], "Check-in": di, "Check-out": df,
                              "Período": "", "Local": "Cronograma Aqualand",
                              "Página PDF": numero_pagina})
    return registros, problemas


def carregar_pdfs(diretorio='.'):
    dados={}
    avisos=[]
    for resort,arquivo in ARQUIVOS_PDF.items():
        caminho=os.path.join(diretorio,arquivo)
        if not os.path.isfile(caminho):
            dados[resort]={}
            avisos.append(f'Arquivo não encontrado: {arquivo}')
            continue
        registros=[]
        try:
            with fitz.open(caminho) as pdf:
                for indice,pagina in enumerate(pdf):
                    # Extrai o texto uma única vez por página (antes eram duas extrações).
                    palavras=pagina.get_text('words')
                    # Páginas de capa e divisórias não possuem tabelas.
                    if resort != 'Aqualand' and not any('CHECK-IN' in w[4] for w in palavras):
                        continue
                    if resort == 'Aqualand' and not re.search(r'\bCota\b', ' '.join(w[4] for w in palavras), re.I):
                        continue
                    if resort == 'Aqualand':
                        linhas, erros = ler_aqualand(pagina, indice+1, palavras)
                        avisos.extend(erros)
                        registros.extend(linhas)
                    else:
                        linhas,erro=ler_pagina(pagina,resort,indice+1,palavras)
                        if erro:
                            avisos.append(erro)
                        else:
                            registros.extend(linhas)
        except Exception as exc:
            avisos.append(f'Erro ao abrir {arquivo}: {exc}')
        if registros:
            df=pd.DataFrame(registros)
            dados[resort]={local:grupo.reset_index(drop=True) for local,grupo in df.groupby('Local',sort=False)}
        else:
            dados[resort]={}
    return dados,avisos


# ------------------------------------------------------------
# CONFIGURACAO
# ------------------------------------------------------------
st.set_page_config(
    page_title="Salinas Resorts | Gestão de Cotas",
    page_icon=":material/beach_access:",
    layout="wide",
    initial_sidebar_state="expanded",
)

ARQUIVOS_RESORTS = ARQUIVOS_PDF

# A chave secreta fica exclusivamente no servidor Streamlit.
def config_segura(nome):
    try:
        valor = st.secrets.get(nome)
    except Exception:
        # Sem arquivo secrets.toml: usa apenas variáveis de ambiente.
        valor = None
    return str(valor) if valor not in (None, "") else os.getenv(nome, "")


def chamar_supabase(funcao, dados):
    url = config_segura("SUPABASE_URL").rstrip("/")
    chave = config_segura("SUPABASE_KEY")
    if not url or not chave or "COLE_AQUI" in chave:
        raise RuntimeError("Configure SUPABASE_URL e SUPABASE_KEY nos Secrets do Streamlit.")
    req = Request(
        f"{url}/rest/v1/rpc/{funcao}",
        data=json.dumps(dados).encode("utf-8"),
        headers={"apikey": chave, "Authorization": f"Bearer {chave}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=20) as resposta:
            return json.loads(resposta.read().decode("utf-8"))
    except HTTPError as erro:
        try:
            detalhe = json.loads(erro.read().decode("utf-8")).get("message", "Erro no banco de dados")
        except Exception:
            detalhe = "Erro no banco de dados"
        raise RuntimeError(detalhe) from erro
    except URLError as erro:
        raise RuntimeError("Não foi possível conectar ao Supabase.") from erro


def listar_reservas_atual():
    """Lista atualizada das reservas, sem cache (usar antes de qualquer gravação)."""
    registros = chamar_supabase("listar_reservas_admin", {})
    if isinstance(registros, str):
        registros = json.loads(registros)
    if not isinstance(registros, list):
        raise RuntimeError("O Supabase não retornou uma lista de reservas válida.")
    return registros


@st.cache_data(ttl=15, show_spinner=False)
def listar_reservas_exibicao():
    """Mesma lista, reaproveitada por 15 s apenas para exibição.

    Evita uma chamada ao Supabase a cada clique. A criação de links sempre
    revalida no banco, e o cache é limpo após gerar, cancelar ou excluir.
    """
    return listar_reservas_atual()


def md_seguro(valor, padrao="—"):
    """Escapa texto digitado por usuários antes de exibi-lo como Markdown.

    Impede que um nome como "[clique](http://...)" ou "![](http://...)"
    vire link ou imagem externa dentro do painel administrativo.
    """
    texto = str(valor) if valor not in (None, "") else padrao
    texto = re.sub(r"([\\`*_{}\[\]()#+\-.!|<>~$=:])", r"\\\1", texto)
    return texto.replace("\n", " ")


def avisar_depois(mensagem):
    """Guarda uma mensagem de sucesso para exibir após st.rerun() (que apaga a tela)."""
    st.session_state["aviso_pendente"] = mensagem


def mostrar_aviso_pendente():
    mensagem = st.session_state.pop("aviso_pendente", None)
    if mensagem:
        st.success(mensagem)


def moeda_br(valor):
    return f"R$ {Decimal(str(valor)):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def dias_reserva(item):
    return (datetime.strptime(item["saida"], "%d/%m/%Y") - datetime.strptime(item["entrada"], "%d/%m/%Y")).days


def validar_cpf(cpf):
    digitos = re.sub(r"\D", "", cpf)
    if len(digitos) != 11 or len(set(digitos)) == 1:
        return False
    for tamanho in (9, 10):
        resto = (sum(int(digitos[i]) * (tamanho + 1 - i) for i in range(tamanho)) * 10) % 11
        if (0 if resto == 10 else resto) != int(digitos[tamanho]):
            return False
    return True


def tela_cliente(token):
    # Estilo exclusivo do link do hóspede; não modifica o painel administrativo.
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Playfair+Display:wght@600;700&display=swap');
    :root { color-scheme: light; }
    .stApp {
        background: linear-gradient(120deg,rgba(5,32,54,.23),rgba(9,45,67,.08) 42%,rgba(8,38,60,.30)),
          url('https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=1600&q=75') center center / cover fixed !important;
        font-family: 'DM Sans', sans-serif !important;
    }
    [data-testid="stHeader"] { background: transparent !important; }
    [data-testid="stDecoration"] { display:none; }
    [data-testid="stSidebar"] { display:none !important; }
    .block-container {
        max-width: 980px !important;
        margin: 70px auto 70px !important;
        padding: 35px clamp(20px,4vw,48px) 42px !important;
        background: rgba(255,255,255,.97) !important;
        border: 1px solid rgba(255,255,255,.75);
        border-radius: 26px;
        box-shadow: 0 26px 80px rgba(3,27,48,.25);
    }
    .client-brand { text-align:center; color:#10395a; font-size:.78rem; font-weight:800; letter-spacing:.28em; margin:0 0 16px; }
    .client-brand span { color:#ba9250; }
    .client-head { text-align:center; margin-bottom:24px; }
    .client-kicker { color:#b28a49; letter-spacing:.24em; font-size:.73rem; font-weight:800; text-transform:uppercase; }
    .client-head h1 { color:#0c3554 !important; font-family:'Playfair Display',Georgia,serif !important; font-size:clamp(2rem,4.2vw,3.1rem) !important; line-height:1.18 !important; margin:9px 0 !important; font-weight:700 !important; }
    .client-head p { color:#60768b; font-size:.95rem; margin:0; }
    .booking-summary { display:grid; grid-template-columns:1.2fr .65fr 1.4fr; background:#eaf3fa; border:1px solid #dcebf5; border-radius:16px; padding:19px 20px; margin:18px 0 17px; gap:14px; }
    .booking-detail { padding:0 12px; border-right:1px solid #cbdde9; min-width:0; }
    .booking-detail:last-child { border-right:none; }
    .booking-detail .small { font-size:.75rem; color:#637e93; margin-bottom:6px; }
    .booking-detail .value { font-size:1rem; font-weight:800; color:#10395a; overflow-wrap:anywhere; }
    .client-note { background:#f5f9fc; border-left:3px solid #c49a55; padding:11px 15px; border-radius:7px; font-size:.82rem; color:#4f6477; margin-bottom:23px; }
    .client-section { background:linear-gradient(90deg,#f4e8d3,#fbf7f0); color:#123c5d; border-radius:12px; padding:12px 17px; font-weight:800; font-size:1.05rem; margin:15px 0 15px; }
    .client-section .gold { color:#b38b4a; margin-right:8px; }
    [data-testid="stForm"] { border:none !important; padding:0 !important; background:transparent !important; }
    [data-testid="stWidgetLabel"] p, label p { font-family:'DM Sans',sans-serif !important; font-weight:600 !important; color:#173d5c !important; }
    div[data-baseweb="input"] > div { background:#fff !important; border:1px solid #d3dfe8 !important; border-radius:11px !important; min-height:51px; }
    div[data-baseweb="input"] input { color:#173d5c !important; }
    div[data-baseweb="input"] > div:focus-within { border-color:#2877a9 !important; box-shadow:0 0 0 2px rgba(40,119,169,.10); }
    [data-testid="stNumberInput"] { padding:12px 16px; background:#f5f9fc; border-radius:12px; margin-bottom:10px; }
    [data-testid="stFormSubmitButton"] button { background:linear-gradient(90deg,#07517d,#0d3d65) !important; color:#fff !important; border:none !important; border-radius:13px !important; min-height:58px !important; font-size:1.08rem !important; font-weight:800 !important; box-shadow:0 9px 24px rgba(5,64,102,.20); }
    [data-testid="stFormSubmitButton"] button:hover { background:#0c6594 !important; }
    [data-testid="stCheckbox"] { margin:12px 0; }
    .client-footer { text-align:center; color:#688094; font-size:.77rem; margin-top:20px; }
    @media(max-width:700px) {
      .stApp { background-attachment:scroll !important; background-position:60% center !important; }
      .block-container { margin:20px 10px 30px !important; padding:23px 17px 27px !important; border-radius:19px !important; }
      .booking-summary { grid-template-columns:1fr 1fr; gap:15px 8px; padding:16px 10px; }
      .booking-detail { padding:0 8px; }
      .booking-detail:nth-child(2) { border-right:none; }
      .booking-detail:last-child { grid-column:1 / -1; border-top:1px solid #cbdde9; padding-top:12px; }
      .client-head h1 { font-size:2rem !important; }
    }
    </style>
    """, unsafe_allow_html=True)
    st.markdown('<div class="client-brand">SALINAS <span>RESORTS</span></div><div class="client-head"><div class="client-kicker">Sua próxima experiência começa aqui</div><h1>Confirmação de Reserva</h1><p>Preencha seus dados para concluir sua hospedagem.</p></div>', unsafe_allow_html=True)
    try:
        token = str(uuid.UUID(str(token)))
    except ValueError:
        st.error("Link de reserva inválido. Confira se o endereço foi copiado por completo.")
        st.stop()
    try:
        reserva = chamar_supabase("consultar_link_reserva", {"p_token": token})
    except RuntimeError as erro:
        st.error(f"Não foi possível consultar o link: {erro}")
        st.stop()
    if not isinstance(reserva, dict) or not reserva.get("valido"):
        st.warning("Este link é inválido, expirou ou já foi utilizado.")
        st.stop()
    resort_html = html.escape(str(reserva.get('resort') or '—'))
    cota_html = html.escape(str(reserva.get('cota') or '—'))
    periodo_html = html.escape(f"{data_br(reserva.get('checkin'))} a {data_br(reserva.get('checkout'))}")
    try:
        preco_cliente = chamar_supabase("consultar_valor_reserva", {"p_token": token})
        if not isinstance(preco_cliente, dict) or not preco_cliente.get("valido"):
            raise RuntimeError("O valor da hospedagem não está disponível para este link.")
    except (RuntimeError, ValueError, TypeError) as erro:
        st.error(f"Não foi possível consultar o valor da reserva: {erro}")
        st.stop()
    st.markdown(f"""<div class="booking-summary">
      <div class="booking-detail"><div class="small">RESORT</div><div class="value">{resort_html}</div></div>
      <div class="booking-detail"><div class="small">COTA</div><div class="value">{cota_html}</div></div>
      <div class="booking-detail"><div class="small">PERÍODO DA ESTADIA</div><div class="value">{periodo_html}</div></div>
    </div><div class="client-note">A confirmação é registrada automaticamente, sujeita à disponibilidade no momento do envio.</div>""", unsafe_allow_html=True)
    st.markdown(
        f'<div style="background:#f1f8f4;border:1px solid #cfe6d6;border-radius:14px;padding:20px;margin:15px 0 23px;">'
        f'<div style="color:#557565;font-size:.85rem;">VALOR TOTAL DA HOSPEDAGEM · {int(preco_cliente["diarias"])} DIÁRIAS</div>'
        f'<div style="color:#0d5636;font-weight:800;font-size:2rem;">{html.escape(moeda_br(preco_cliente["total_cotista"]))}</div>'
        f'</div>', unsafe_allow_html=True)
    st.markdown('<div class="client-section"><span class="gold">✦</span> Pessoas na hospedagem</div>', unsafe_allow_html=True)
    qtd = st.number_input("Quantidade de acompanhantes (além do hóspede principal, máximo de 7)", min_value=0, max_value=7, value=0, step=1, key="qtd_acompanhantes")
    st.markdown('<div class="client-section"><span class="gold">✦</span> Dados do hóspede principal</div>', unsafe_allow_html=True)
    with st.form("confirmacao_cliente"):
        nome = st.text_input("Nome completo do hóspede principal *", placeholder="Digite seu nome completo")
        col_cpf, col_whats = st.columns(2)
        with col_cpf:
            cpf = st.text_input("CPF do hóspede principal *", placeholder="000.000.000-00")
        with col_whats:
            whatsapp = st.text_input("WhatsApp com DDD *", placeholder="(00) 00000-0000")
        email = st.text_input("E-mail *", placeholder="seuemail@exemplo.com")
        acompanhantes = []
        if qtd:
            st.markdown('<div class="client-section"><span class="gold">✦</span> Dados dos acompanhantes</div>', unsafe_allow_html=True)
        for i in range(int(qtd)):
            st.markdown(f"**Acompanhante {i + 1}**")
            col_nome, col_cpf_ac = st.columns([1.4, 1])
            with col_nome:
                nome_ac = st.text_input("Nome completo", key=f"nome_ac_{i}")
            with col_cpf_ac:
                cpf_ac = st.text_input("CPF (se possuir)", key=f"cpf_ac_{i}")
            acompanhantes.append({"nome": nome_ac, "cpf": cpf_ac})
        st.markdown('<div class="client-section"><span class="gold">✦</span> Termos da reserva</div>', unsafe_allow_html=True)
        st.caption("Termos da reserva (versão v1-2026-10)")
        st.write("Confira resort, cota, datas e dados antes de confirmar. A confirmação deste formulário registra a solicitação no sistema. Condições de pagamento, alteração e cancelamento devem constar do acordo fornecido pelo responsável pela reserva.")
        aceite = st.checkbox("Li e aceito os termos apresentados e autorizo o tratamento dos dados informados para organizar a hospedagem.")
        enviar = st.form_submit_button("Confirmar reserva", type="primary", width="stretch")
    if enviar:
        if not aceite:
            st.error("É necessário aceitar os termos.")
        elif not nome.strip() or not validar_cpf(cpf) or not re.fullmatch(r"\d{10,13}", re.sub(r"\D", "", whatsapp)) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
            st.error("Confira nome, CPF, WhatsApp e e-mail.")
        elif any(not a["nome"].strip() or (a["cpf"].strip() and not validar_cpf(a["cpf"])) for a in acompanhantes):
            st.error("Confira os dados dos acompanhantes.")
        else:
            try:
                resposta = chamar_supabase("confirmar_reserva_cliente", {"p_token": token, "p_nome": nome.strip(), "p_cpf": re.sub(r"\D", "", cpf), "p_whatsapp": re.sub(r"\D", "", whatsapp), "p_email": email.strip(), "p_versao_termo": "v1-2026-10", "p_acompanhantes": acompanhantes})
                if not isinstance(resposta, dict):
                    resposta = {}
                st.success(
                    f"Reserva confirmada! {resposta.get('resort') or reserva.get('resort')} — "
                    f"cota {resposta.get('cota') or reserva.get('cota')} — "
                    f"{data_br(resposta.get('checkin') or reserva.get('checkin'))} a "
                    f"{data_br(resposta.get('checkout') or reserva.get('checkout'))}.")
                st.balloons()
            except RuntimeError as erro:
                st.error(f"Reserva não confirmada: {erro}")
    st.markdown('<div class="client-footer">SALINAS RESORTS · Conforto e tranquilidade para sua estadia</div>', unsafe_allow_html=True)
    st.stop()


# O link do cliente não dá acesso ao painel administrativo.
_token_cliente = st.query_params.get("reserva")
if _token_cliente:
    tela_cliente(_token_cliente)

senha_admin = config_segura("ADMIN_PASSWORD")
if not senha_admin:
    st.error("Configure ADMIN_PASSWORD nos Secrets antes de disponibilizar o painel administrativo.")
    st.stop()

# Proteção da sessão administrativa.
MAX_TENTATIVAS_LOGIN = 5
BLOQUEIO_LOGIN_SEG = 120
SESSAO_INATIVA_SEG = 4 * 3600
_agora = time.time()
if st.session_state.get("admin_autenticado", False):
    if _agora - st.session_state.get("admin_ultimo_acesso", _agora) > SESSAO_INATIVA_SEG:
        st.session_state["admin_autenticado"] = False
        st.session_state["aviso_sessao_expirada"] = True
    else:
        st.session_state["admin_ultimo_acesso"] = _agora


def sair_do_painel():
    for chave in list(st.session_state.keys()):
        del st.session_state[chave]


if not st.session_state.get("admin_autenticado", False):
    # Aparência exclusiva da tela de login; não altera o painel ou o formulário do hóspede.
    LOGIN_PRAIA_URL = "app/static/login_praia.jpg"
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600;700&display=swap');
    .stApp {
        background:
          linear-gradient(180deg, rgba(22,18,41,.27) 0%, rgba(40,24,47,.10) 36%, rgba(5,29,45,.48) 100%),
          url('__LOGIN_BG__') center center / cover no-repeat fixed !important;
        min-height: 100vh;
    }
    [data-testid="stHeader"] { background: transparent !important; }
    [data-testid="stToolbar"] { background: transparent !important; }
    [data-testid="stDecoration"] { display: none; }
    .block-container {
        max-width: 740px !important;
        padding: clamp(100px, 21vh, 240px) 24px 100px !important;
    }
    h1 {
        font-family: 'Playfair Display', Georgia, serif !important;
        font-weight: 600 !important;
        font-size: clamp(2.7rem, 8vw, 5rem) !important;
        line-height: 1.13 !important;
        letter-spacing: -.035em !important;
        color: #fff7ed !important;
        text-shadow: 0 3px 20px rgba(0,0,0,.48);
        margin-bottom: 1.6rem !important;
    }
    [data-testid="stForm"] {
        background: rgba(22, 29, 43, .49) !important;
        border: 1px solid rgba(255,255,255,.35) !important;
        border-radius: 22px !important;
        padding: clamp(20px, 4vw, 32px) !important;
        box-shadow: 0 22px 70px rgba(0,0,0,.24) !important;
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
    }
    [data-testid="stForm"] label, [data-testid="stForm"] p {
        color: #fffaf2 !important;
        font-family: 'DM Sans', sans-serif !important;
        font-weight: 600 !important;
    }
    [data-testid="stForm"] [data-baseweb="input"] > div {
        background: rgba(255,255,255,.92) !important;
        border: 1px solid rgba(255,255,255,.65) !important;
        border-radius: 12px !important;
        min-height: 54px;
    }
    [data-testid="stForm"] input { color: #1b3341 !important; }
    [data-testid="stFormSubmitButton"] button {
        width: 100% !important;
        background: #087d8c !important;
        color: #fff !important;
        border: 1px solid rgba(255,255,255,.15) !important;
        border-radius: 12px !important;
        min-height: 54px !important;
        font-family: 'DM Sans', sans-serif !important;
        font-size: 1.08rem !important;
        font-weight: 700 !important;
        box-shadow: 0 8px 24px rgba(0,0,0,.22);
    }
    [data-testid="stFormSubmitButton"] button:hover {
        background: #096977 !important;
        color: #fff !important;
    }
    @media (max-width: 650px) {
        .block-container { padding: 19vh 22px 80px !important; }
        [data-testid="stForm"] { border-radius: 18px !important; }
        .stApp { background-attachment: scroll !important; }
    }
    /* Cores da identidade visual no acesso administrativo */
    [data-testid="stForm"] {border-color:rgba(245,166,35,.45) !important;}
    [data-testid="stFormSubmitButton"] button {background:#F5A623 !important;
      color:#1D4E6A !important;border-color:#e79a1b !important;}
    [data-testid="stFormSubmitButton"] button:hover {background:#e7981a !important;color:#1D4E6A !important;}
    [data-testid="stForm"] [data-baseweb="input"] > div:focus-within {border-color:#6B9EAB !important;}
    </style>
    """.replace("__LOGIN_BG__", LOGIN_PRAIA_URL), unsafe_allow_html=True)
    st.title("Acesso administrativo")
    if st.session_state.pop("aviso_sessao_expirada", False):
        st.info("Sua sessão expirou por inatividade. Entre novamente.")
    bloqueado_ate = st.session_state.get("login_bloqueado_ate", 0)
    bloqueado = _agora < bloqueado_ate
    with st.form("login_admin"):
        senha_digitada = st.text_input("Senha de administrador", type="password")
        entrar = st.form_submit_button("Entrar", disabled=bloqueado)
    if bloqueado:
        st.error(f"Muitas tentativas incorretas. Aguarde {int(bloqueado_ate - _agora) + 1} segundos e recarregue a página.")
    elif entrar:
        # Comparação em bytes: aceita senhas com acentos e mantém tempo constante.
        if hmac.compare_digest(senha_digitada.encode("utf-8"), senha_admin.encode("utf-8")):
            st.session_state.pop("login_tentativas", None)
            st.session_state.pop("login_bloqueado_ate", None)
            st.session_state["admin_autenticado"] = True
            st.session_state["admin_ultimo_acesso"] = time.time()
            st.rerun()
        else:
            time.sleep(1)  # atrasa tentativas automatizadas
            tentativas = st.session_state.get("login_tentativas", 0) + 1
            st.session_state["login_tentativas"] = tentativas
            if tentativas >= MAX_TENTATIVAS_LOGIN:
                st.session_state["login_tentativas"] = 0
                st.session_state["login_bloqueado_ate"] = time.time() + BLOQUEIO_LOGIN_SEG
                st.rerun()  # redesenha a tela já com o botão desativado
            else:
                st.error(f"Senha incorreta ({MAX_TENTATIVAS_LOGIN - tentativas} tentativa(s) restante(s)).")
    st.stop()

# ------------------------------------------------------------
# ESTILO VISUAL
# ------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');

    :root {
        --navy: #102d52;
        --navy-2: #174779;
        --blue: #1769aa;
        --sky: #eaf3fb;
        --ink: #1d2b3a;
        --muted: #667789;
        --line: #dfe7ef;
        --surface: #ffffff;
        --bg: #f4f7fb;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    .stApp { background: var(--bg); }
    [data-testid="stHeader"] { background: rgba(244,247,251,0.92); }
    .block-container { padding-top: 1.5rem; padding-bottom: 3rem; max-width: 1500px; }

    [data-testid="stSidebar"] {
        background: #102d52;
        border-right: 1px solid rgba(255,255,255,0.08);
    }
    [data-testid="stSidebar"] * { color: #f5f8fc !important; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #d9e6f3 !important; }

    .brand-eyebrow {
        text-transform: uppercase; letter-spacing: .18em; font-size: .72rem;
        color: #c7d9ec; font-weight: 700; margin-bottom: .55rem;
    }
    .hero {
        background-color: #143e62;
        background-image: linear-gradient(90deg, rgba(8,34,54,.91) 0%, rgba(8,34,54,.70) 48%, rgba(8,34,54,.16) 100%),
          url('https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=1800&q=85');
        background-size: cover; background-position: center 55%;
        color: white; border-radius: 22px; padding: 65px 42px;
        box-shadow: 0 16px 38px rgba(16,45,82,.16);
        margin-bottom: 25px; position: relative; overflow: hidden;
        min-height: 350px; display: flex; flex-direction: column; justify-content: center;
    }
    .hero h1 {
        font-family: 'Playfair Display', serif; font-size: clamp(2.4rem, 4.5vw, 4.2rem);
        line-height: 1.15; margin: 0 0 10px 0; color: #fff;
    }
    .hero p { margin: 0; color: #f0f5f8; font-size: 1.05rem; max-width: 610px; line-height: 1.7; }
    .hero-tag {
        display: inline-block; align-self: flex-start; border: 1px solid rgba(255,255,255,.48);
        border-radius: 999px; padding: 6px 12px; margin-bottom: 16px;
        color: #eaf3fb; font-size: .75rem; letter-spacing: .06em;
    }
    .section-heading { color: var(--ink); font-size: 1.35rem; font-weight: 700; margin: 8px 0 4px 0; }
    .section-subtitle { color: var(--muted); margin: 0 0 18px 0; font-size: .93rem; }
    .panel {
        background: white; border: 1px solid var(--line); border-radius: 18px;
        padding: 22px 24px; margin: 10px 0 22px 0;
        box-shadow: 0 5px 18px rgba(20,50,80,.035);
    }
    .metric-card {
        background: white; border: 1px solid var(--line); border-radius: 16px;
        padding: 17px 19px; min-height: 100px;
    }
    .metric-label { color: var(--muted); font-size: .8rem; margin-bottom: 7px; }
    .metric-value { color: var(--navy); font-size: 1.65rem; font-weight: 700; line-height: 1.2; }
    .result-card {
        background: #fff; border: 1px solid #e0e8f0; border-radius: 17px;
        padding: 20px 22px; margin: 12px 0;
        box-shadow: 0 6px 20px rgba(18,48,78,.045);
    }
    .result-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; }
    .result-title { color: var(--navy); font-weight: 700; font-size: 1.1rem; margin: 0 0 5px 0; }
    .result-subtitle { color: var(--muted); font-size: .88rem; margin: 0; }
    .status-pill {
        display: inline-block; white-space: nowrap; border-radius: 999px;
        background: #e8f6ef; color: #16734b; font-weight: 700;
        padding: 6px 10px; font-size: .75rem;
    }
    .result-details {
        display: grid; grid-template-columns: repeat(3, minmax(0,1fr));
        gap: 12px; margin-top: 18px;
    }
    .detail-box { background: #f6f9fc; border-radius: 11px; padding: 11px 13px; }
    .detail-label { color: #6c7d8e; font-size: .73rem; margin-bottom: 4px; }
    .detail-value { color: #203b57; font-weight: 600; font-size: .9rem; overflow-wrap: anywhere; }
    .empty-state {
        background: white; border: 1px dashed #c9d7e5; border-radius: 16px;
        padding: 28px; text-align: center; color: var(--muted); margin-top: 12px;
    }
    div.stButton > button[kind="primary"] {
        background: #1769aa; border: 1px solid #1769aa; border-radius: 10px;
        min-height: 3rem; font-weight: 700; letter-spacing: .01em;
        box-shadow: 0 5px 12px rgba(23,105,170,.15);
    }
    div.stButton > button[kind="primary"]:hover { background: #12568e; border-color: #12568e; }
    div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {
        border-radius: 10px !important; border-color: #d6e0e9 !important;
    }
    [data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }
    @media (max-width: 700px) {
        .block-container { padding-left: 1rem; padding-right: 1rem; }
        .hero { padding: 40px 22px; min-height: 310px; border-radius: 17px; background-position: 60% center; }
        .result-details { grid-template-columns: 1fr; }
        .result-top { display: block; }
        .status-pill { margin-top: 10px; }
        .panel { padding: 17px; }
    }
    /* Painel premium, responsivo e integrado aos controles Streamlit */
    .stApp { background: #f1f5fb !important; }
    [data-testid="stSidebar"] { background: linear-gradient(180deg,#071d3d,#0b2b54 65%,#071a36) !important; }
    [data-testid="stSidebar"] [data-testid="stRadio"] label { font-weight: 600; }
    [data-testid="stSidebar"] [role="radiogroup"] { gap: 5px; }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        padding: 11px 13px; border-radius: 11px; transition: background .15s;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(255,255,255,.10); }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
        background: #1766b5; box-shadow: 0 5px 18px rgba(0,0,0,.16);
    }

    /* Identidade visual oficial na barra lateral */
    [data-testid="stSidebar"] .side-brand-logo {
        display:flex; align-items:center; justify-content:center;
        padding:24px 8px 18px; margin:0 auto;
        min-height:205px; width:100%;
    }
    [data-testid="stSidebar"] .official-brand-logo {
        display:block; width:100%; max-width:218px; height:auto;
        object-fit:contain; filter:drop-shadow(0 7px 14px rgba(0,0,0,.18));
    }
    .side-brand { text-align:center; padding: 26px 4px 20px; }
    .side-symbol { line-height: 1.2; display:flex; justify-content:center; margin-bottom:12px; }
    .side-name { font-size: 1.8rem; letter-spacing: .11em; font-weight: 800; color: #fff; }
    .side-small { font-size: .73rem; letter-spacing: .38em; color:#e9c99c; }
    .side-caption { font-size: .67rem; letter-spacing: .21em; color: #b4cbe5; margin-top: 12px; }
    .hero { min-height: 270px; padding: 38px 40px; border-radius: 19px;
        background-image: linear-gradient(90deg,rgba(5,26,52,.94),rgba(5,26,52,.65) 48%,rgba(5,26,52,.08)),
        url('https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=1800&q=85'); }
    .hero h1 { font-size: clamp(2.3rem,4.2vw,4rem); }
    .home-eyebrow { color:#e5bf83; font-weight:700; font-size:.78rem; letter-spacing:.16em; margin-bottom:10px; }
    .dashboard-title { color:#112b4e; font-size:1.16rem; font-weight:800; margin: 10px 0 12px; }
    .dashboard-sub { color:#6a7d93; font-size:.88rem; }
    .dash-card { background:#fff; border:1px solid #e1e9f3; border-radius:16px;
        padding:18px 19px; box-shadow:0 6px 24px rgba(18,44,80,.045); min-height:108px; }
    .dash-card .label { color:#71829b; font-size:.81rem; margin-bottom:7px; }
    .dash-card .value { font-size:1.9rem; color:#102d52; font-weight:800; line-height:1.1; }
    .dash-card .glyph { float:right; display:inline-flex; opacity:.85; }
    .home-panel { background:white; border:1px solid #e1e9f3; border-radius:16px;
        padding:19px; margin: 5px 0 15px; box-shadow:0 6px 22px rgba(18,44,80,.04); }
    .calendar-grid { display:grid; grid-template-columns:repeat(7,minmax(0,1fr)); gap:5px; }
    .calendar-day { min-height:33px; display:flex; align-items:center; justify-content:center;
        border-radius:8px; color:#24405d; font-size:.83rem; }
    .calendar-day.head { font-weight:700; color:#77879c; background:#f2f6fa; }
    .calendar-day.booked { background:#ffe3e3; color:#a93240; font-weight:800; }
    .calendar-day.pending { background:#fff0d6; color:#946012; font-weight:800; }
    .calendar-day.today { outline:2px solid #2276cc; outline-offset:-2px; }
    .booking-row { padding:11px 0; border-bottom:1px solid #eef2f6; font-size:.86rem; color:#213954; }
    .booking-row:last-child { border-bottom:0; }
    .booking-status { font-size:.73rem; font-weight:700; color:#147b58; }
    .resort-row { padding:11px 0; border-bottom:1px solid #eef2f6; font-size:.87rem; }
    .resort-row:last-child { border-bottom:0; }
    .dashboard-title svg, .result-title svg { vertical-align:-4px; margin-right:7px; color:#1769aa; }
    .legend-dot { display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:3px; }
    .booked-dot { background:#d95b65; } .pending-dot { background:#d6a04c; } .today-dot { background:#2276cc; }
    [data-testid="stSidebar"] [role="radiogroup"] label { border-left:2px solid transparent; }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { border-left-color:#d9bb80; }
    
    .resort-name { font-weight:700; color:#17395c; }
    .resort-meta { color:#78889a; font-size:.77rem; }
    @media(max-width:700px){ .hero {padding:34px 22px;min-height:260px;} .home-panel {padding:14px;} }

    /* Tema resort premium — aplicado somente ao painel administrativo */
    /* Foto apenas no banner da consulta: páginas administrativas opacas e legíveis. */
    .stApp { background:#f3f6fa !important; background-image:none !important; }
    [data-testid="stAppViewContainer"] {background:#f3f6fa !important;}
    [data-testid="stMain"] {background:#f3f6fa !important;}
    [data-testid="stMainBlockContainer"] {background:transparent !important;}
    [data-testid="stMain"] h1, [data-testid="stMain"] h2,
    [data-testid="stMain"] h3, [data-testid="stMain"] p,
    [data-testid="stMain"] label, [data-testid="stMain"] [data-testid="stMetricLabel"] {
      color:#152d49;
    }
    [data-testid="stMain"] [data-testid="stMetricValue"] {color:#0b294a !important;}
    [data-testid="stMain"] [data-testid="stCaptionContainer"] p {color:#526579 !important;}
    [data-testid="stMain"] [data-testid="stAlert"] {background:#e8f2fd !important;}
    [data-testid="stMain"] [data-testid="stAlert"] p {color:#15436d !important;}
    [data-testid="stMain"] [data-testid="stWidgetLabel"] p {font-weight:650 !important;}
    [data-testid="stMain"] input {color:#172d45 !important;}
    .resort-search-hero p {color:#3e5875 !important;}
    .resort-search-hero h1 {color:#071f40 !important;}
    [data-testid="stHeader"] { background:transparent !important; }
    [data-testid="stSidebar"] {
      background:linear-gradient(165deg,#041b38,#092746 55%,#03152e) !important;
      border-right:1px solid rgba(214,170,98,.24) !important;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
      background:linear-gradient(90deg,rgba(205,159,82,.34),rgba(255,255,255,.10)) !important;
      border-left:4px solid #e2b86d !important;
    }
    .side-name {letter-spacing:.2em !important; font-size:1.95rem !important;}
    .side-small {color:#f8f8f8 !important;letter-spacing:.44em !important;}
    .side-caption {color:#e1bf85 !important;}
    .resort-search-hero {
      position:relative; min-height:230px; padding:35px 30px 22px;
      display:flex; flex-direction:column; justify-content:center;
      margin:-5px -8px 0; border-radius:0 0 16px 16px;
      background:linear-gradient(90deg,rgba(247,250,252,.96),rgba(244,250,254,.82) 44%,rgba(255,255,255,.02) 85%),
        url('https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=1800&q=90')
        center 55% / cover;
    }
    .resort-search-hero .eyebrow {font-size:.85rem;letter-spacing:.38em;color:#112c4e;font-weight:600;}
    .resort-search-hero h1 {font-family:'DM Sans',sans-serif !important; font-weight:800;
      font-size:clamp(2rem,3.7vw,3.5rem);letter-spacing:-.035em;line-height:1.13;
      color:#071f40 !important;margin:10px 0 7px;}
    .resort-search-hero h1 span {color:#b9893b;}
    .resort-search-hero p {color:#3e5875;font-size:1rem;max-width:510px;line-height:1.5;margin:0;}
    .resort-search-card-marker {height:0;margin:0;}
    /* Agrupa visualmente os widgets reais sem substituí-los por imagem */
    div[data-testid="stVerticalBlock"]:has(> div > div.resort-search-card-marker) {
      background:rgba(255,255,255,.97);border:1px solid rgba(255,255,255,.9);
      padding:22px 26px 24px;border-radius:22px;
      box-shadow:0 16px 44px rgba(13,39,65,.13);margin-top:-10px;
      position:relative;z-index:1;
    }
    /* Seletor premium isolado na página Consultar cotas */
    .st-key-modo_pesquisa_premium {
      background:rgba(255,255,255,.98) !important;
      border:1px solid #e2e8f0 !important;
      border-radius:16px !important;
      padding:18px 20px 20px !important;
      box-shadow:0 10px 28px rgba(5,31,60,.14) !important;
      margin-top:12px !important;
      margin-bottom:16px !important;
    }
    .st-key-modo_pesquisa_premium [data-testid="stRadio"] > label p {
      color:#102d50 !important;font-weight:800 !important;font-size:1rem !important;
    }
    .st-key-modo_pesquisa_premium [role="radiogroup"] {
      display:grid !important;grid-template-columns:repeat(2,minmax(0,1fr)) !important;
      gap:14px !important;width:100% !important;
    }
    .st-key-modo_pesquisa_premium [role="radiogroup"] > label {
      display:flex !important;align-items:center !important;justify-content:flex-start !important;
      min-height:70px !important;padding:15px 19px !important;
      background:#f0f4f8 !important;border:2px solid #d7e1eb !important;
      border-radius:12px !important;cursor:pointer !important;
    }
    .st-key-modo_pesquisa_premium [role="radiogroup"] > label p {
      color:#173657 !important;font-size:1.07rem !important;
      font-weight:800 !important;line-height:1.35 !important;
    }
    .st-key-modo_pesquisa_premium [role="radiogroup"] > label:has(input:checked) {
      background:linear-gradient(110deg,#062345,#10568c) !important;
      border-color:#d8ad63 !important;
      box-shadow:0 5px 15px rgba(4,37,70,.22) !important;
    }
    .st-key-modo_pesquisa_premium [role="radiogroup"] > label:has(input:checked) p {
      color:#fff !important;
    }
    .st-key-modo_pesquisa_premium [role="radiogroup"] > label:has(input:checked) [data-testid="stMarkdownContainer"] * {
      color:#fff !important;
    }
    @media(max-width:620px) {
      .st-key-modo_pesquisa_premium [role="radiogroup"] {grid-template-columns:1fr !important;}
      .st-key-modo_pesquisa_premium [role="radiogroup"] > label {min-height:56px !important;}
    }
    div[data-testid="stVerticalBlockBorderWrapper"] > div {
      border:0 !important;background:transparent !important;box-shadow:none !important;
      padding:5px 0 !important;
    }
    div[data-baseweb="select"] > div, div[data-baseweb="input"] > div,
    [data-testid="stDateInput"] div[data-baseweb="input"] > div {
      background:#fff !important;border:1px solid #d8e0e9 !important;
      border-radius:10px !important;min-height:45px;
    }
    div.stButton > button[kind="primary"] {
      background:linear-gradient(100deg,#06284f,#0b5289 65%,#2077b0) !important;
      border:1px solid #c69a52 !important;border-left:4px solid #d8a957 !important;
      min-height:56px !important;border-radius:11px !important;
      font-weight:800 !important;text-transform:uppercase;
      box-shadow:0 7px 20px rgba(8,52,89,.18) !important;
    }
    /* Legibilidade do texto e icone em botoes primarios, inclusive busca por cotista */
    [data-testid="stMain"] div.stButton > button[kind="primary"],
    [data-testid="stMain"] div.stButton > button[kind="primary"] p,
    [data-testid="stMain"] div.stButton > button[kind="primary"] span,
    [data-testid="stMain"] div.stButton > button[kind="primary"] svg {
      color:#ffffff !important;
      fill:none;
      font-weight:800 !important;
      opacity:1 !important;
    }
    [data-testid="stMain"] div.stButton > button[kind="primary"] p {
      font-size:1rem !important;
      letter-spacing:.035em !important;
      text-shadow:0 1px 2px rgba(0,0,0,.25) !important;
    }
    [data-testid="stMain"] div.stButton > button[kind="primary"] svg {
      stroke:#ffffff !important;
    }
    [data-testid="stMain"] div.stButton > button[kind="primary"]:disabled {
      background:#6d849c !important;
      border-color:#6d849c !important;
      box-shadow:none !important;
    }
    .resort-benefits {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:24px 0;}
    .resort-benefit {display:flex;gap:12px;align-items:center;padding:17px 13px;background:rgba(255,255,255,.96);
      border:1px solid #edf0f2;border-radius:16px;box-shadow:0 8px 24px rgba(19,41,60,.07);}
    .resort-benefit .glyph {width:54px;height:54px;flex-shrink:0;border-radius:50%;
      display:flex;align-items:center;justify-content:center;background:#f8e8cc;color:#9b6a25;font-size:25px;}
    .resort-benefit strong {display:block;color:#0b2a50;font-size:.88rem;}
    .resort-benefit small {display:block;color:#64758b;font-size:.76rem;line-height:1.45;margin-top:4px;}
    .resort-search-footer {text-align:center;color:#8594a4;font-size:.8rem;margin:16px 0 20px;}
    @media(max-width:850px) {
      .resort-benefits {grid-template-columns:repeat(2,minmax(0,1fr));}
      .resort-search-hero {min-height:210px;padding:26px 18px;}
    }
    @media(max-width:600px) {
      .resort-benefits {grid-template-columns:1fr;}
      .resort-search-hero h1 {font-size:2rem;}
      div[data-testid="stVerticalBlock"]:has(> div > div.resort-search-card-marker) {padding:14px;}
    }

    /* PALETA OFICIAL SEREIAS & PRAIANOS — somente apresentação */
    :root { --navy:#1D4E6A; --navy-2:#1D4E6A; --blue:#6B9EAB;
      --sky:#e7f0f1; --ink:#1D4E6A; --muted:#526c72;
      --line:#e5e3da; --surface:#fff; --bg:#F7F3E8; }
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background:#F7F3E8 !important; }
    [data-testid="stSidebar"] { background:linear-gradient(170deg,#1D4E6A,#163c52 85%) !important; border-right:1px solid rgba(245,166,35,.35) !important; }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
      background:rgba(245,166,35,.22) !important; border-left:4px solid #F5A623 !important; }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover { background:rgba(107,158,171,.22) !important; }
    [data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3,
    .section-heading,.dashboard-title,.result-title,.metric-value,.dash-card .value,
    .resort-name {color:#1D4E6A !important;}
    .dash-card,.home-panel,.metric-card,.result-card,.panel,.resort-benefit {border-color:#e7e3d9 !important;}
    .dash-card .glyph,.dashboard-title svg,.result-title svg {color:#6B9EAB !important;}
    .calendar-day.today {outline-color:#6B9EAB !important;}
    .calendar-day.head,.detail-box {background:#f1eee5 !important;}
    .calendar-day.pending {background:#fff0cf !important;color:#93600a !important;}
    .today-dot {background:#6B9EAB !important;}.pending-dot {background:#F5A623 !important;}
    [data-testid="stMain"] div.stButton > button[kind="primary"] {
      background:#F5A623 !important; border:1px solid #d98b10 !important;
      border-left:4px solid #3B593F !important; box-shadow:0 6px 16px rgba(92,64,20,.15) !important; }
    [data-testid="stMain"] div.stButton > button[kind="primary"]:hover {background:#e69618 !important;}
    [data-testid="stMain"] div.stButton > button[kind="primary"] p,
    [data-testid="stMain"] div.stButton > button[kind="primary"] span,
    [data-testid="stMain"] div.stButton > button[kind="primary"] {color:#183c4e !important;text-shadow:none !important;}
    [data-testid="stMain"] div.stButton > button[kind="primary"] svg {color:#183c4e !important;stroke:#183c4e !important;}
    [data-testid="stMain"] div.stButton > button[kind="primary"]:disabled {background:#a8b9b9 !important;border-color:#a8b9b9 !important;}
    .status-pill {background:#e6efe4 !important;color:#3B593F !important;}
    .resort-search-hero h1,.resort-search-hero h1 span {color:#1D4E6A !important;}
    .resort-search-hero .eyebrow {color:#3B593F !important;}
    .st-key-modo_pesquisa_premium [role="radiogroup"] > label:has(input:checked) {
      background:#1D4E6A !important;border-color:#F5A623 !important;}
    .resort-benefit .glyph {background:#fff1d8 !important;color:#a56b11 !important;}
    .resort-benefit strong {color:#1D4E6A !important;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------
# LEITURA DOS CRONOGRAMAS PDF
# ------------------------------------------------------------
VERSAO_LEITOR_PDF = 1  # aumente ao alterar ler_pagina()/ler_aqualand() para invalidar o cache em disco
CACHE_PDF = os.path.join('.cache', 'cronogramas.pkl')


def _hash_pdfs():
    resumo = hashlib.sha256(str(VERSAO_LEITOR_PDF).encode())
    for nome, arquivo in ARQUIVOS_RESORTS.items():
        resumo.update(nome.encode())
        if os.path.isfile(arquivo):
            with open(arquivo, 'rb') as f:
                for bloco in iter(lambda: f.read(1 << 20), b''):
                    resumo.update(bloco)
    return resumo.hexdigest()


def carregar_pdfs_com_cache():
    """Evita reler os PDFs (~10 s) após reiniciar o servidor quando nada mudou."""
    chave = _hash_pdfs()
    try:
        with open(CACHE_PDF, 'rb') as f:
            salvo = pickle.load(f)
        if isinstance(salvo, dict) and salvo.get('chave') == chave:
            return salvo['dados'], salvo['avisos']
    except Exception:
        pass  # cache ausente, antigo ou incompatível: lê os PDFs normalmente
    dados, avisos = carregar_pdfs('.')
    if not avisos:  # só guarda leituras sem nenhum erro
        try:
            os.makedirs(os.path.dirname(CACHE_PDF), exist_ok=True)
            temporario = CACHE_PDF + '.tmp'
            with open(temporario, 'wb') as f:
                pickle.dump({'chave': chave, 'dados': dados, 'avisos': avisos}, f)
            os.replace(temporario, CACHE_PDF)
        except OSError:
            pass  # sistema de arquivos somente leitura: segue sem cache em disco
    return dados, avisos


@st.cache_data(show_spinner="Carregando cronogramas dos resorts...")
def carregar_todos_os_dados(assinaturas):
    dados, avisos = carregar_pdfs_com_cache()
    base = {}
    for resort, locais in dados.items():
        base[resort] = {}
        for local, tabela in locais.items():
            df = tabela.copy()
            # A chave completa impede que cotas de locais distintos se misturem.
            df.insert(0, 'Identificação da cota', df['Local'] + ' | Cota ' + df['Cota'].astype(str))
            base[resort][local] = df
    return base, avisos

assinaturas_pdf = tuple((nome, os.path.getmtime(arquivo), os.path.getsize(arquivo))
    if os.path.isfile(arquivo) else (nome, None, None)
    for nome, arquivo in ARQUIVOS_RESORTS.items())
base_dados, avisos_arquivos = carregar_todos_os_dados(assinaturas_pdf)
total_abas = sum(len(abas) for abas in base_dados.values())
total_resorts_com_dados = sum(bool(abas) for abas in base_dados.values())

# Imagens servidas como arquivos estáticos (pasta static/): o navegador baixa uma vez e reaproveita,
# em vez de receber ~1 MB de texto a cada clique.
LOGO_OFICIAL_URL = "app/static/logo_oficial.png"

# ------------------------------------------------------------
# MENU LATERAL
# ------------------------------------------------------------
with st.sidebar:
    st.markdown('<div class="side-brand side-brand-logo"><img class="official-brand-logo" src="' + LOGO_OFICIAL_URL + '" alt="Sereias e Praianos Resorts"></div>', unsafe_allow_html=True)
    st.markdown("---")
    menu = st.radio(
        "MENU PRINCIPAL",
        ["Início", "Consultar cotas", "Gerenciar Reservas", "Financeiro", "Cronogramas", "Cadastros"],
        label_visibility="visible",
        key="menu_principal",
    )
    st.markdown("---")
    st.caption("Painel administrativo")
    st.caption("Consulta de períodos e cotas")
    if st.button("Atualizar PDFs", icon=":material/refresh:", width="stretch"):
        st.cache_data.clear()
        st.rerun()
    st.button("Sair", icon=":material/logout:", width="stretch", on_click=sair_do_painel)


# Avisos dos arquivos, sem interromper a aplicação
if avisos_arquivos:
    with st.expander("Verificar arquivos PDF", expanded=False):
        st.warning("Confira se os quatro PDFs estão na mesma pasta do aplicativo.")
        for aviso in avisos_arquivos:
            st.write(f"• {aviso}")

# Verificacao de ocupacao com dados atuais do Supabase (sem cache).
# A verificacao visual nao substitui a validacao atomica no RPC de criacao.
def converter_data_reserva(valor):
    if not valor:
        return None
    try:
        return datetime.strptime(str(valor)[:10], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        try:
            return datetime.strptime(str(valor)[:10], "%d/%m/%Y").date()
        except (ValueError, TypeError):
            return None


def situacao_cota(item, registros):
    entrada = datetime.strptime(item["entrada"], "%d/%m/%Y").date()
    saida = datetime.strptime(item["saida"], "%d/%m/%Y").date()
    unidade_id = str(item.get("cota_cotista_id") or "")
    if not unidade_id:
        return "Indisponível (unidade não identificada)"
    for registro in registros:
        if str(registro.get("resort") or "").strip().casefold() != str(item["resort"]).strip().casefold():
            continue
        cota_registro = str(registro.get("cota") or "").strip().casefold()
        cota_completa = str(item["cota"]).strip().casefold()
        cota_simples = cota_completa.rsplit(" | cota ", 1)[-1]
        if cota_registro not in (cota_completa, cota_simples):
            continue
        # Registros antigos sem unidade: não liberar datas possivelmente ocupadas.
        registro_id = str(registro.get("cota_cotista_id") or "")
        if registro_id and registro_id != unidade_id:
            continue
        inicio = converter_data_reserva(registro.get("checkin"))
        fim = converter_data_reserva(registro.get("checkout"))
        if not inicio or not fim:
            return "Indisponível (verificar cadastro)"
        if entrada >= fim or saida <= inicio:
            continue
        status = str(registro.get("status") or "").strip().lower()
        if status in ("confirmado", "preenchido"):
            return "Reservada"
        if status == "pendente" and not registro.get("expirado", False):
            return "Aguardando confirmação"
    return "Disponível"


# Identificação rigorosa de cotas: resort + torre/bloco + número.
# Não associar cotas de torres diferentes apenas pelo número.
def normalizar_cota(valor):
    texto = str(valor or "").strip()
    numeros = re.fullmatch(r"0*(\d+)", texto)
    return str(int(numeros.group(1))) if numeros else texto.casefold()


def normalizar_local_cota(local):
    texto = str(local or "").casefold().strip()
    texto = re.sub(r"[áàâã]", "a", texto)
    texto = re.sub(r"[éê]", "e", texto)
    texto = re.sub(r"[í]", "i", texto)
    texto = re.sub(r"[óôõ]", "o", texto)
    texto = re.sub(r"[ú]", "u", texto)
    torre = re.search(r"\btorre\s+([a-z0-9]+(?:\s+[a-z0-9]+)*)", texto)
    if torre:
        nome = re.sub(r"\s+", " ", torre.group(1)).strip()
        # Atalaia e Torre 2 (Atalaia) são equivalentes somente quando explícitos.
        if "atalaia" in nome:
            return ("torre", "atalaia")
        if "corvina" in nome:
            return ("torre", "corvina")
        return ("torre", nome)
    bloco = re.search(r"\bbloco\s*0*(\d+)\b", texto)
    if bloco:
        numeros = re.findall(r"\d+", texto[bloco.end():])
        return ("bloco", int(bloco.group(1)), *(int(n) for n in numeros[:2])) if len(numeros) >= 2 else ("bloco", int(bloco.group(1)))
    return ("outro", re.sub(r"\s+", " ", texto))


def chave_vinculo(resort, local, cota):
    return (str(resort or "").strip().casefold(), normalizar_local_cota(local), normalizar_cota(cota))


def consultar_cotistas_admin():
    dados = chamar_supabase("gerenciar_cotistas_admin", {"p_acao": "listar", "p_dados": {}})
    if isinstance(dados, str):
        dados = json.loads(dados)
    if not isinstance(dados, list):
        raise RuntimeError("O Supabase não retornou a lista de cotistas.")
    return dados


# ------------------------------------------------------------
# PAINEL INICIAL - dados reais dos PDFs e do Supabase
# ------------------------------------------------------------
# Foto oficial da praia (static/praia.jpg).
FOTO_PRAIA_URL = "app/static/praia.jpg"
st.markdown(
    "<style>"
    ".hero {background-image:linear-gradient(90deg,rgba(4,24,46,.76) 0%,rgba(4,24,46,.38) 46%,rgba(4,24,46,.04) 100%),url('" + FOTO_PRAIA_URL + "') !important; background-position:center 53% !important;}"
    ".hero h1,.hero h1 *,[data-testid='stMain'] .hero h1 {color:#ffffff !important;text-shadow:0 2px 12px rgba(0,0,0,.38) !important;}"
    ".hero p,[data-testid='stMain'] .hero p {color:#fff9ed !important;text-shadow:0 1px 8px rgba(0,0,0,.45) !important;}"
    ".hero .home-eyebrow {color:#f6d18d !important;text-shadow:0 1px 6px rgba(0,0,0,.35);}"
    ".resort-search-hero {background-image:linear-gradient(90deg,rgba(250,251,252,.96),rgba(250,251,252,.72) 49%,rgba(255,255,255,.02) 90%),url('" + FOTO_PRAIA_URL + "') !important;}"
    "</style>",unsafe_allow_html=True
)

if menu == "Início":
    st.markdown("""
    <div class="hero">
      <div class="home-eyebrow">GESTÃO DE COTAS E ESTADIAS</div>
      <h1>Salinas Resorts</h1>
      <p>Organize suas cotas, acompanhe reservas e proporcione experiências inesquecíveis.</p>
    </div>""", unsafe_allow_html=True)

    registros_inicio = []
    erro_inicio = None
    try:
        registros_inicio = listar_reservas_exibicao()
    except (RuntimeError, ValueError, TypeError) as exc:
        registros_inicio = []
        erro_inicio = str(exc)
        st.warning("Não foi possível consultar as reservas agora. Os indicadores de reservas estão indisponíveis.")

    total_periodos = sum(len(df) for abas in base_dados.values() for df in abas.values())
    confirmadas = sum(r.get("status") == "confirmado" for r in registros_inicio)
    pendentes = sum(r.get("status") == "pendente" and not r.get("expirado") for r in registros_inicio)
    canceladas = sum(r.get("status") == "cancelado" for r in registros_inicio)
    metricas = [
        ("Períodos nos PDFs", str(total_periodos), "calendar"),
        ("Reservas confirmadas", str(confirmadas) if not erro_inicio else "—", "check"),
        ("Links pendentes", str(pendentes) if not erro_inicio else "—", "link"),
        ("Resorts com dados", str(total_resorts_com_dados), "building"),
    ]
    for col, (rotulo, valor, simbolo) in zip(st.columns(4), metricas):
        with col:
            st.markdown(f'<div class="dash-card"><span class="glyph">{icone(simbolo, 27, "#1769aa")}</span><div class="label">{rotulo}</div><div class="value">{valor}</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="dashboard-title">Planeje sua próxima estadia</div><div class="dashboard-sub">Acesse a consulta para encontrar períodos e gerar links de reserva.</div>', unsafe_allow_html=True)
    def abrir_consulta():
        st.session_state["menu_principal"] = "Consultar cotas"
    st.button("Consultar períodos disponíveis", icon=":material/search:", type="primary", width="stretch", on_click=abrir_consulta)

    painel_cal, painel_res, painel_hot = st.columns([1.12, 1, 1])
    with painel_cal:
        st.markdown(f'<div class="dashboard-title">{icone("calendar", 20)} Calendário de reservas</div>', unsafe_allow_html=True)
        hoje = date.today()
        mes_inicio = date(hoje.year, hoje.month, 1)
        mes_ref = st.date_input("Mês de referência", value=mes_inicio, format="DD/MM/YYYY", key="calendario_inicio")
        ano, mes = mes_ref.year, mes_ref.month
        nomes_meses = ["", "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
        ocupados, aguardando = set(), set()
        for reg in registros_inicio:
            if reg.get("status") not in ("confirmado", "preenchido", "pendente") or reg.get("expirado"):
                continue
            inicio, fim = converter_data_reserva(reg.get("checkin")), converter_data_reserva(reg.get("checkout"))
            if not inicio or not fim or fim <= inicio:
                continue
            for dia in range(1, calendar.monthrange(ano, mes)[1] + 1):
                atual = date(ano, mes, dia)
                if inicio <= atual < fim:
                    (aguardando if reg.get("status") == "pendente" else ocupados).add(dia)
        dias_html = ''.join(f'<div class="calendar-day head">{d}</div>' for d in ("Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"))
        for semana in calendar.monthcalendar(ano, mes):
            for dia in semana:
                if not dia:
                    dias_html += '<div class="calendar-day"></div>'
                else:
                    classes = 'calendar-day' + (' booked' if dia in ocupados else ' pending' if dia in aguardando else '') + (' today' if (ano, mes, dia) == (hoje.year, hoje.month, hoje.day) else '')
                    dias_html += f'<div class="{classes}">{dia}</div>'
        st.markdown(f'<div class="home-panel"><strong>{nomes_meses[mes]} de {ano}</strong><div style="height:12px"></div><div class="calendar-grid">{dias_html}</div><div style="margin-top:14px;color:#708198;font-size:.75rem"><span class="legend-dot booked-dot"></span> Há reserva &nbsp; <span class="legend-dot pending-dot"></span> Há link pendente &nbsp; <span class="legend-dot today-dot"></span> Hoje</div><div style="margin-top:6px;color:#8593a4;font-size:.72rem">Datas sem marcação não garantem disponibilidade; consulte cada cota.</div></div>', unsafe_allow_html=True)
    with painel_res:
        st.markdown(f'<div class="dashboard-title">{icone("clock", 20)} Próximas reservas</div>', unsafe_allow_html=True)
        proximas = []
        for reg in registros_inicio:
            entrada = converter_data_reserva(reg.get("checkin"))
            if entrada and entrada >= date.today() and reg.get("status") in ("confirmado", "pendente", "preenchido") and not reg.get("expirado"):
                proximas.append((entrada, reg))
        proximas.sort(key=lambda x: x[0])
        linhas = ''
        for entrada, reg in proximas[:5]:
            nome = html.escape(str(reg.get("nome") or "Hóspede ainda não informado"))
            resort = html.escape(str(reg.get("resort") or "Resort"))
            status = "Confirmada" if reg.get("status") == "confirmado" else "Pendente"
            linhas += f'<div class="booking-row"><strong>{nome}</strong><div class="resort-meta">{entrada.strftime("%d/%m/%Y")} · {resort}</div><span class="booking-status">{status}</span></div>'
        if not linhas:
            linhas = '<div class="dashboard-sub">Nenhuma próxima reserva encontrada.</div>'
        st.markdown(f'<div class="home-panel">{linhas}</div>', unsafe_allow_html=True)
    with painel_hot:
        st.markdown(f'<div class="dashboard-title">{icone("building", 20)} Resorts cadastrados</div>', unsafe_allow_html=True)
        linhas = ''
        for resort, abas in base_dados.items():
            qtd = sum(len(df) for df in abas.values())
            linhas += f'<div class="resort-row"><div class="resort-name">{html.escape(resort)}</div><div class="resort-meta">{qtd} registros nos PDFs</div></div>'
        st.markdown(f'<div class="home-panel">{linhas}</div>', unsafe_allow_html=True)
    st.caption(f"Reservas canceladas no histórico: {canceladas}" if not erro_inicio else "Histórico de reservas temporariamente indisponível.")

# ------------------------------------------------------------
# CONSULTA
# ------------------------------------------------------------
elif menu == "Consultar cotas":
    st.markdown(
        '<section class="resort-search-hero"><div class="eyebrow">PLANEJE SUA</div>'
        '<h1>PRÓXIMA <span>ESTADIA</span></h1>'
        '<p>Escolha seu resort, selecione as datas e descubra os períodos cadastrados para sua viagem.</p>'
        '</section>', unsafe_allow_html=True,
    )

    with st.container(key="modo_pesquisa_premium"):
        modo_consulta = st.radio(
            "Tipo de pesquisa", ["Pesquisar por período", "Pesquisar por cotista"],
            horizontal=True, key="modo_consulta_cotas",
        )
    cotistas_pesquisa = []
    cotista_escolhido = None
    if modo_consulta == "Pesquisar por cotista":
        try:
            cotistas_pesquisa = consultar_cotistas_admin()
        except (RuntimeError, ValueError, TypeError) as erro:
            st.error(f"Não foi possível carregar os cotistas: {erro}")
        cotistas_com_vinculos = sorted(
            (c for c in cotistas_pesquisa if c.get("vinculos")),
            key=lambda c: str(c.get("nome") or "").casefold(),
        )
        if cotistas_com_vinculos:
            indices = list(range(len(cotistas_com_vinculos)))
            indice_cotista = st.selectbox(
                "Nome do cotista", indices,
                format_func=lambda i: str(cotistas_com_vinculos[i].get("nome") or "Sem nome"),
                key="indice_cotista_consulta",
            )
            cotista_escolhido = cotistas_com_vinculos[indice_cotista]
            st.caption("Serão exibidos os períodos futuros das cotas vinculadas a essa pessoa, conforme os PDFs.")
        else:
            st.info("Nenhum cotista com cotas vinculadas foi encontrado.")
        buscar = st.button("Buscar datas do cotista", icon=":material/search:", type="primary", width="stretch", disabled=cotista_escolhido is None)
        resort_selecionado = "Todos os resorts"
        data_entrada = date.today()
        data_saida = date.today()
    else:
        with st.container(border=True):
            col_resort, col_andar = st.columns([1.4, 1])
            with col_resort:
                opcoes_resorts = ["Todos os resorts"] + list(ARQUIVOS_RESORTS.keys())
                resort_selecionado = st.selectbox("Resort", opcoes_resorts)
            with col_andar:
                andar_pref = st.selectbox(
                    "Preferência de andar",
                    ["Qualquer andar", "Andar alto", "Andar médio", "Andar baixo"],
                )
                st.caption("A preferência de andar é informativa; confira o pavimento nos resultados.")
            col_in, col_out = st.columns(2)
            with col_in:
                data_entrada = st.date_input("Check-in", value=date.today(), format="DD/MM/YYYY")
            with col_out:
                data_saida = st.date_input("Check-out", value=date.today(), format="DD/MM/YYYY")
            buscar = st.button("Buscar cotas no período", icon=":material/search:", type="primary", width="stretch")

    st.markdown(
        '<div class="resort-benefits">'
        '<div class="resort-benefit"><span class="glyph">☂</span><div><strong>Diversos Resorts</strong><small>Encontre opções de hospedagem</small></div></div>'
        '<div class="resort-benefit"><span class="glyph">▦</span><div><strong>Cotas Atualizadas</strong><small>Consulte os cronogramas disponíveis</small></div></div>'
        '<div class="resort-benefit"><span class="glyph">♢</span><div><strong>Gestão Segura</strong><small>Reservas organizadas com segurança</small></div></div>'
        '<div class="resort-benefit"><span class="glyph">♧</span><div><strong>Experiência Incrível</strong><small>Planeje sua viagem com facilidade</small></div></div>'
        '</div><div class="resort-search-footer">〰 &nbsp; Salinas Resorts · Painel administrativo de consulta de cotas</div>',
        unsafe_allow_html=True,
    )

    if buscar:
        st.session_state["busca_ativa"] = True
        st.session_state["busca_modo_executado"] = modo_consulta
        st.session_state["busca_cotista_executado"] = str(cotista_escolhido.get("id")) if cotista_escolhido else None

    busca_compativel = (st.session_state.get("busca_modo_executado") == modo_consulta and
        (modo_consulta != "Pesquisar por cotista" or
         st.session_state.get("busca_cotista_executado") == (str(cotista_escolhido.get("id")) if cotista_escolhido else None)))
    if st.session_state.get("busca_ativa", False) and busca_compativel:
        if modo_consulta == "Pesquisar por período" and data_saida <= data_entrada:
            st.error("A data de check-out precisa ser posterior à data de check-in.")
        else:
            resorts_alvo = list(ARQUIVOS_RESORTS.keys()) if resort_selecionado == "Todos os resorts" else [resort_selecionado]
            resultados = []

            # Chaves dos vínculos do cotista calculadas uma única vez (antes: a cada linha do PDF).
            chaves_cotista = set()
            if modo_consulta == "Pesquisar por cotista" and cotista_escolhido:
                chaves_cotista = {chave_vinculo(v.get("resort"), v.get("local"), v.get("cota"))
                                  for v in (cotista_escolhido.get("vinculos") or [])}
            hoje_ts = pd.Timestamp(date.today())
            with st.spinner("Consultando os PDFs..."):
                for nome_resort in resorts_alvo:
                    for nome_aba, df_original in base_dados.get(nome_resort, {}).items():
                        # Filtro vetorizado: só percorre as linhas que podem entrar no resultado.
                        if modo_consulta == "Pesquisar por cotista":
                            resort_local = chave_vinculo(nome_resort, nome_aba, "")[:2]
                            cotas_do_local = {c for (r_, l_, c) in chaves_cotista if (r_, l_) == resort_local}
                            if not cotas_do_local:
                                continue
                            mascara = (df_original['Check-out'] > hoje_ts) & df_original['Cota'].map(lambda c: normalizar_cota(c) in cotas_do_local)
                        else:
                            mascara = (df_original['Check-in'] <= pd.Timestamp(data_entrada)) & (df_original['Check-out'] >= pd.Timestamp(data_saida))
                        for linha in df_original.loc[mascara].to_dict('records'):
                            inicio = linha['Check-in'].date()
                            fim = linha['Check-out'].date()
                            if modo_consulta == "Pesquisar por cotista":
                                entrada_item, saida_item = max(inicio, date.today()), fim
                            else:
                                entrada_item, saida_item = data_entrada, data_saida
                            cota_id = str(linha['Identificação da cota'])
                            resultados.append({
                                'resort': nome_resort,
                                'cota': cota_id,
                                'aba': nome_aba,
                                'entrada': entrada_item.strftime('%d/%m/%Y'),
                                'saida': saida_item.strftime('%d/%m/%Y'),
                                'cronograma_entrada': inicio.strftime('%d/%m/%Y'),
                                'cronograma_saida': fim.strftime('%d/%m/%Y'),
                                'detalhes': f"Cota {linha['Cota']} • {nome_aba} • {linha['Período'] or 'Período comum'} • Página {linha['Página PDF']} do PDF",
                            })
            st.markdown("---")
            st.markdown('<div class="section-heading">Resultado da consulta</div>', unsafe_allow_html=True)
            if modo_consulta == "Pesquisar por cotista" and cotista_escolhido:
                subtitulo = f'Períodos futuros das cotas de {html.escape(str(cotista_escolhido.get("nome") or "cotista"))}'
            else:
                subtitulo = f'Período solicitado: {data_entrada.strftime("%d/%m/%Y")} a {data_saida.strftime("%d/%m/%Y")}'
            st.markdown(f'<div class="section-subtitle">{subtitulo}</div>', unsafe_allow_html=True)

            c1, c2, c3 = st.columns(3)
            with c1:
                st.markdown(f'<div class="metric-card"><div class="metric-label">Registros encontrados</div><div class="metric-value">{len(resultados)}</div></div>', unsafe_allow_html=True)
            with c2:
                st.markdown(f'<div class="metric-card"><div class="metric-label">Resorts consultados</div><div class="metric-value">{len(resorts_alvo)}</div></div>', unsafe_allow_html=True)
            with c3:
                st.markdown(f'<div class="metric-card"><div class="metric-label">PDFs com dados</div><div class="metric-value">{total_resorts_com_dados}</div></div>', unsafe_allow_html=True)

            if modo_consulta == "Pesquisar por cotista" and not resultados:
                st.warning("Não encontrei períodos futuros nos PDFs que correspondam exatamente ao resort, à torre/bloco e à cota desse cadastro. Confira os vínculos em Cadastros. Não associei cotas de torres diferentes automaticamente.")
            if resultados:
                st.caption("A busca aceita estadias dentro dos períodos dos PDFs. Somente as datas solicitadas serão reservadas; os dias restantes poderão ser reservados separadamente. A ocupação é consultada no Supabase.")
                try:
                    reservas_atuais = listar_reservas_exibicao()
                    consulta_reservas_ok = True
                except (RuntimeError, ValueError, TypeError) as erro:
                    reservas_atuais = []
                    consulta_reservas_ok = False
                    st.error(f"Não foi possível verificar as reservas no Supabase: {erro}. Por segurança, novas reservas estão bloqueadas até a conexão voltar.")

                if avisos_arquivos:
                    st.error("Há páginas com erro de leitura ou PDFs ausentes. Por segurança, a criação de reservas fica bloqueada até corrigir os avisos.")
                    consulta_reservas_ok = False

                # Carregar os vínculos apenas na consulta administrativa.
                # Uma falha nessa consulta não interfere na verificação de reservas.
                cotistas_consulta = []
                try:
                    cotistas_consulta = cotistas_pesquisa if modo_consulta == "Pesquisar por cotista" else consultar_cotistas_admin()
                    if not isinstance(cotistas_consulta, list):
                        raise ValueError("Resposta de cotistas inválida")
                except (RuntimeError, ValueError, TypeError):
                    cotistas_consulta = []
                    st.warning("Não foi possível consultar os responsáveis das cotas agora.")

                unidades_por_cota = {}
                for cotista in cotistas_consulta:
                    for vinculo in cotista.get("vinculos") or []:
                        chave = chave_vinculo(vinculo.get("resort"), vinculo.get("local"), vinculo.get("cota"))
                        if vinculo.get("id"):
                            unidades_por_cota.setdefault(chave, []).append({
                                "id": str(vinculo["id"]), "nome": str(cotista.get("nome") or "Sem nome"),
                                "apartamento": str(vinculo.get("apartamento") or "").strip(),
                                "local": str(vinculo.get("local") or ""),
                            })

                # Todas as unidades da mesma cota numérica podem ser escolhidas.
                # O período de cada uma é validado no PDF do SEU próprio bloco.
                unidades_mesmo_numero = {}
                for chave, lista_unidades in unidades_por_cota.items():
                    resort_chave, _local_chave, cota_chave = chave
                    unidades_mesmo_numero.setdefault((resort_chave, cota_chave), []).extend(lista_unidades)

                for indice, item in enumerate(resultados):
                    numero_cota = str(item["cota"]).rsplit(" | Cota ", 1)[-1]
                    chave_item = chave_vinculo(item["resort"], item["aba"], numero_cota)
                    unidades = [u for u in unidades_mesmo_numero.get(
                        (str(item["resort"]).strip().casefold(), normalizar_cota(numero_cota)), []
                    ) if u.get("apartamento")]
                    # Remover repetição de vínculos retornados pelo banco.
                    unidades = list({u["id"]: u for u in unidades}.values())
                    # A ADM escolhe a unidade. O período pesquisado é ofertado a
                    # cada cotista da mesma cota numérica, independentemente do bloco.
                    # A checagem final de ocupação acontece no banco, por unidade.
                    unidades_validadas = []
                    for u in unidades:
                        unidade_item = {**item, "cota_cotista_id": u["id"],
                                        "apartamento": u["apartamento"]}
                        unidades_validadas.append((u, unidade_item))
                    with st.container(border=True):
                        st.markdown(
                            f"<div class='result-title'>{icone('building', 19)} {html.escape(str(item['resort']))}</div>"
                            f"<p class='result-subtitle'>Cota {html.escape(str(item['cota']))}</p>",
                            unsafe_allow_html=True,
                        )
                        if not unidades:
                            st.info("Cota sem apartamento cadastrado. Reserva disponível pelo modo tradicional, com bloqueio por cota e período.")
                            # Para cotas sem unidade, usar a função antiga: ela valida conflitos
                            # atomicamente no Supabase antes de gerar qualquer link.
                            cota_chave = str(item["cota"]).strip().casefold()
                            cota_numero = str(numero_cota).strip().casefold()
                            conflito = False
                            for registro in reservas_atuais:
                                if str(registro.get("resort") or "").strip().casefold() != str(item["resort"]).strip().casefold():
                                    continue
                                if str(registro.get("cota") or "").strip().casefold() not in (cota_chave, cota_numero):
                                    continue
                                inicio = converter_data_reserva(registro.get("checkin"))
                                fim = converter_data_reserva(registro.get("checkout"))
                                if not inicio or not fim:
                                    conflito = True
                                    break
                                entrada_item = datetime.strptime(item["entrada"], "%d/%m/%Y").date()
                                saida_item = datetime.strptime(item["saida"], "%d/%m/%Y").date()
                                if entrada_item < fim and saida_item > inicio:
                                    status = str(registro.get("status") or "").lower()
                                    if status in ("confirmado", "preenchido") or (status == "pendente" and not registro.get("expirado", False)):
                                        conflito = True
                                        break
                            disponivel_legacy = consulta_reservas_ok and not conflito
                            if disponivel_legacy:
                                st.success("Disponível para reserva sem apartamento vinculado")
                            else:
                                st.warning("Indisponível ou não foi possível verificar as reservas")
                            if st.button("Reservar esta cota", key=f"reservar_sem_unidade_{indice}", disabled=not disponivel_legacy):
                                st.session_state["unidade_selecionada"] = (indice, "sem_unidade")
                                st.session_state.pop("link_gerado", None)
                                st.session_state.pop("link_gerado_para", None)
                            if st.session_state.get("unidade_selecionada") == (indice, "sem_unidade") and disponivel_legacy:
                                qtd_diarias = dias_reserva(item)
                                col_cotista, col_adm = st.columns(2)
                                with col_cotista:
                                    diaria_cotista = st.number_input("Diária do cotista (R$)", min_value=0.01, value=350.0, step=10.0, format="%.2f", key=f"cotista_sem_unidade_{indice}")
                                with col_adm:
                                    diaria_adm = st.number_input("Diária do ADM (R$)", min_value=0.0, value=100.0, step=10.0, format="%.2f", key=f"adm_sem_unidade_{indice}")
                                st.info(f"{qtd_diarias} diárias · Total cotista: {moeda_br(Decimal(str(diaria_cotista)) * qtd_diarias)} · Total ADM: {moeda_br(Decimal(str(diaria_adm)) * qtd_diarias)}")
                                if st.button("Gerar link de reserva", key=f"link_sem_unidade_{indice}", type="primary"):
                                    try:
                                        # A função antiga faz a checagem final de conflito e a trava transacional.
                                        token = chamar_supabase("criar_link_reserva", {
                                            "p_resort": item["resort"], "p_cota": item["cota"],
                                            "p_checkin": datetime.strptime(item["entrada"], "%d/%m/%Y").date().isoformat(),
                                            "p_checkout": datetime.strptime(item["saida"], "%d/%m/%Y").date().isoformat(),
                                            "p_diaria_cotista": round(diaria_cotista, 2),
                                            "p_diaria_adm": round(diaria_adm, 2),
                                        })
                                        st.session_state["link_gerado"] = f"{config_segura('APP_URL').rstrip('/')}?{urlencode({'reserva': token})}"
                                        st.session_state["link_gerado_para"] = (indice, "sem_unidade")
                                        listar_reservas_exibicao.clear()
                                    except (RuntimeError, ValueError, TypeError) as erro:
                                        st.error(f"Não foi possível gerar o link: {erro}")
                                if st.session_state.get("link_gerado") and st.session_state.get("link_gerado_para") == (indice, "sem_unidade"):
                                    st.code(st.session_state["link_gerado"], language=None)
                                    st.caption("Copie e envie ao cliente pelo WhatsApp.")
                        else:
                            # Etapa 1: mostrar todos os responsáveis em destaque, sem escolha antecipada.
                            st.markdown("**Responsáveis cadastrados nesta cota:**")
                            for unidade, _ in unidades_validadas:
                                titulo = f"{unidade['nome']} · Apartamento {unidade['apartamento']} · {unidade['local']}"
                                st.markdown(f"**{md_seguro(titulo)}**")
                            if st.button("Reservar esta cota", key=f"abrir_escolha_cota_{indice}", width="content"):
                                st.session_state["escolha_cota_aberta"] = indice
                                st.session_state.pop("link_gerado", None)
                                st.session_state.pop("link_gerado_para", None)
                            # Etapa 2: escolha da unidade somente depois de clicar em Reservar.
                            if st.session_state.get("escolha_cota_aberta") == indice:
                                st.markdown("#### Escolha o cotista/apartamento para esta reserva")
                                opcoes = {u["id"]: f"{u['nome']} · Apartamento {u['apartamento']} · {u['local']}" for u, _ in unidades_validadas}
                                escolhido = st.radio(
                                    "Qual apartamento será reservado?",
                                    options=list(opcoes),
                                    format_func=lambda uid: opcoes[uid],
                                    key=f"escolher_cotista_{indice}",
                                )
                                unidade = next(u for u, _ in unidades_validadas if u["id"] == escolhido)
                                unidade_item = next(ui for u, ui in unidades_validadas if u["id"] == escolhido)
                                situacao = situacao_cota(unidade_item, reservas_atuais) if consulta_reservas_ok else "Verificação indisponível"
                                disponivel = situacao == "Disponível" and consulta_reservas_ok
                                if disponivel:
                                    st.success(f"Disponível: {opcoes[escolhido]}")
                                else:
                                    st.warning(f"{opcoes[escolhido]} — {situacao}")
                                if disponivel:
                                    st.caption("O cliente verá somente o valor total do cotista.")
                                    qtd_diarias = dias_reserva(item)
                                    col_cotista, col_adm = st.columns(2)
                                    with col_cotista:
                                        diaria_cotista = st.number_input("Diária do cotista (R$)", min_value=0.01, value=350.0, step=10.0, format="%.2f", key=f"cotista_unidade_{indice}_{escolhido}")
                                    with col_adm:
                                        diaria_adm = st.number_input("Diária do ADM (R$)", min_value=0.0, value=100.0, step=10.0, format="%.2f", key=f"adm_unidade_{indice}_{escolhido}")
                                    st.info(f"{qtd_diarias} diárias · Total cotista: {moeda_br(Decimal(str(diaria_cotista)) * qtd_diarias)} · Total ADM: {moeda_br(Decimal(str(diaria_adm)) * qtd_diarias)}")
                                    if st.button("Gerar link de reserva", key=f"link_unidade_{indice}_{escolhido}", type="primary"):
                                        try:
                                            # Revalidação sem cache imediatamente antes de gravar.
                                            atualizadas = listar_reservas_atual()
                                            if situacao_cota(unidade_item, atualizadas) != "Disponível":
                                                raise RuntimeError("Apartamento indisponível ou consulta de reservas inválida.")
                                            token = chamar_supabase("criar_link_reserva_unidade", {
                                                "p_resort": unidade_item["resort"], "p_cota": unidade_item["cota"],
                                                "p_cota_cotista_id": escolhido,
                                                "p_checkin": datetime.strptime(item["entrada"], "%d/%m/%Y").date().isoformat(),
                                                "p_checkout": datetime.strptime(item["saida"], "%d/%m/%Y").date().isoformat(),
                                                "p_diaria_cotista": round(diaria_cotista, 2),
                                                "p_diaria_adm": round(diaria_adm, 2),
                                            })
                                            st.session_state["link_gerado"] = f"{config_segura('APP_URL').rstrip('/')}?{urlencode({'reserva': token})}"
                                            st.session_state["link_gerado_para"] = (indice, escolhido)
                                            listar_reservas_exibicao.clear()
                                        except (RuntimeError, ValueError, TypeError) as erro:
                                            st.error(f"Não foi possível gerar o link: {erro}")
                                    if st.session_state.get("link_gerado") and st.session_state.get("link_gerado_para") == (indice, escolhido):
                                        st.code(st.session_state["link_gerado"], language=None)
                                        st.caption("Copie e envie ao cliente pelo WhatsApp.")
                        st.caption(f"Período: {item['entrada']} a {item['saida']} · Cronograma: {item['cronograma_entrada']} a {item['cronograma_saida']}")
            else:
                st.markdown(
                    """
                    <div class="empty-state">
                        <h3 style="color:#203b57;margin-top:0;">Nenhum período correspondente foi encontrado</h3>
                        <p>Confira as datas, selecione outro resort ou verifique os cronogramas importados.</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

# ------------------------------------------------------------
# GERENCIAR RESERVAS (acesso somente ao administrador autenticado)
# ------------------------------------------------------------
elif menu == "Gerenciar Reservas":
    st.markdown('<div class="section-heading">Gerenciar Reservas</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Consulte links e reservas, cancele registros ou exclua definitivamente reservas já canceladas.</div>', unsafe_allow_html=True)

    if st.button("Atualizar lista de reservas", icon=":material/refresh:"):
        listar_reservas_exibicao.clear()
        st.rerun()
    mostrar_aviso_pendente()

    try:
        registros = listar_reservas_exibicao()
    except (RuntimeError, ValueError, TypeError) as erro:
        st.error(f"Não foi possível carregar as reservas: {erro}")
        st.info("Verifique se o arquivo SQL de gerenciamento foi executado no Supabase.")
        st.stop()

    total_confirmadas = sum(r.get("status") == "confirmado" for r in registros)
    total_pendentes = sum(r.get("status") == "pendente" and not r.get("expirado") for r in registros)
    total_canceladas = sum(r.get("status") == "cancelado" for r in registros)
    col1, col2, col3 = st.columns(3)
    col1.metric("Confirmadas", total_confirmadas)
    col2.metric("Links pendentes", total_pendentes)
    col3.metric("Canceladas", total_canceladas)

    filtro_status = st.selectbox("Filtrar por situação", ["Todas", "Pendentes", "Confirmadas", "Canceladas", "Expiradas"])
    pesquisa = st.text_input("Pesquisar", placeholder="Nome do hóspede, resort ou cota")
    texto_busca = pesquisa.strip().casefold()

    def status_exibicao(r):
        if r.get("status") == "pendente" and r.get("expirado"):
            return "Expiradas"
        return {"pendente": "Pendentes", "confirmado": "Confirmadas", "cancelado": "Canceladas"}.get(r.get("status"), "Outras")

    filtradas = [r for r in registros if
                 (filtro_status == "Todas" or status_exibicao(r) == filtro_status)
                 and (not texto_busca or any(texto_busca in str(r.get(k) or "").casefold()
                                              for k in ("nome", "resort", "cota", "id")))]
    st.caption(f"{len(filtradas)} registro(s) encontrado(s)")
    if not filtradas:
        st.info("Nenhuma reserva corresponde aos filtros.")

    # Paginação: mantém a tela leve mesmo com centenas de reservas.
    POR_PAGINA = 20
    total_paginas = max(1, -(-len(filtradas) // POR_PAGINA))
    pagina_atual = 1
    if total_paginas > 1:
        pagina_atual = st.number_input(f"Página (de {total_paginas})", min_value=1, max_value=total_paginas, value=1, step=1, key="pagina_reservas")

    for r in filtradas[(pagina_atual - 1) * POR_PAGINA: pagina_atual * POR_PAGINA]:
        id_reserva = str(r.get("id", ""))
        situacao = status_exibicao(r)
        with st.container(border=True):
            st.markdown(f"**{md_seguro(r.get('resort'), 'Resort não informado')} — Cota {md_seguro(r.get('cota'), '-')}**")
            st.write(f"**Período:** {data_br(r.get('checkin'))} a {data_br(r.get('checkout'))}")
            st.write(f"**Hóspede:** {md_seguro(r.get('nome'), 'Ainda não informado')}")
            st.write(f"**Situação:** {situacao[:-1] if situacao.endswith('s') else situacao}")
            st.caption(f"Identificador: {id_reserva}")

            # Consulta individual: dados pessoais nunca entram na listagem geral.
            aberto = st.session_state.get("detalhes_reserva_aberta") == id_reserva
            if st.button(
                "Fechar detalhes" if aberto else "Ver detalhes",
                key=f"detalhes_{id_reserva}",
                icon=":material/visibility_off:" if aberto else ":material/visibility:",
            ):
                st.session_state["detalhes_reserva_aberta"] = None if aberto else id_reserva
                st.rerun()

            if aberto:
                with st.container(border=True):
                    st.markdown("#### Ficha da reserva")
                    try:
                        ficha = chamar_supabase("detalhes_reserva_admin", {"p_reserva_id": str(uuid.UUID(id_reserva))})
                        if not isinstance(ficha, dict) or not ficha.get("encontrada"):
                            st.warning("Não foi possível localizar os dados desta reserva.")
                        else:
                            st.markdown("**Dados da hospedagem**")
                            d1, d2 = st.columns(2)
                            d1.write(f"**Resort:** {md_seguro(ficha.get('resort'))}")
                            d2.write(f"**Cota:** {md_seguro(ficha.get('cota'))}")
                            d1.write(f"**Check-in:** {data_br(ficha.get('checkin'))}")
                            d2.write(f"**Check-out:** {data_br(ficha.get('checkout'))}")
                            st.write(f"**Situação:** {md_seguro(ficha.get('status'))}")
                            try:
                                valores = chamar_supabase("consultar_valores_admin", {"p_reserva_id": id_reserva})
                                if isinstance(valores, dict) and valores.get("encontrada"):
                                    st.markdown("**Valores da reserva (somente administração)**")
                                    st.write(f"Diária do cotista: {moeda_br(valores['diaria_cotista'])} · Total: {moeda_br(valores['total_cotista'])}")
                                    st.write(f"Diária do ADM: {moeda_br(valores['diaria_adm'])} · Total: {moeda_br(valores['total_adm'])}")
                            except RuntimeError:
                                st.caption("Valores financeiros indisponíveis.")
                            hospede = ficha.get("hospede")
                            if isinstance(hospede, dict):
                                st.markdown("**Hóspede principal**")
                                d1, d2 = st.columns(2)
                                d1.write(f"**Nome:** {md_seguro(hospede.get('nome'))}")
                                d2.write(f"**CPF:** {md_seguro(hospede.get('cpf'))}")
                                d1.write(f"**WhatsApp:** {md_seguro(hospede.get('whatsapp'))}")
                                d2.write(f"**E-mail:** {md_seguro(hospede.get('email'))}")
                                st.markdown("**Acompanhantes**")
                                lista = ficha.get("acompanhantes") or []
                                if lista:
                                    for pos, acompanhante in enumerate(lista, 1):
                                        st.write(f"{pos}. **{md_seguro(acompanhante.get('nome'), 'Não informado')}** — CPF: {md_seguro(acompanhante.get('cpf'), 'Não informado')}")
                                else:
                                    st.caption("Nenhum acompanhante cadastrado.")
                                st.caption(f"Termos aceitos: {md_seguro(hospede.get('versao_termo'), 'Não informado')}")
                            else:
                                st.info("O cliente ainda não concluiu o formulário de pré-check-in.")
                            if isinstance(hospede, dict):
                                try:
                                    pdf_bytes = gerar_pdf_reserva(ficha)
                                    st.download_button(
                                        "Baixar ficha da reserva (PDF)",
                                        data=pdf_bytes,
                                        file_name=f"ficha_reserva_{id_reserva[:8]}.pdf",
                                        mime="application/pdf",
                                        icon=":material/picture_as_pdf:",
                                        key=f"pdf_reserva_{id_reserva}",
                                        width="stretch",
                                    )
                                    st.caption("Contém dados pessoais. Compartilhe somente com pessoas autorizadas.")
                                except Exception as erro_pdf:
                                    st.warning(f"Não foi possível gerar o PDF ({type(erro_pdf).__name__}). Verifique se a biblioteca reportlab está instalada no aplicativo.")
                    except (RuntimeError, ValueError, TypeError) as erro:
                        st.error(f"Não foi possível consultar os detalhes: {erro}")
                        st.caption("Confira se o SQL de detalhes já foi executado no Supabase.")

            if r.get("status") in ("pendente", "confirmado"):
                if r.get("status") == "confirmado":
                    st.warning("Atenção: cancelar aqui não cancela a hospedagem diretamente com o resort. Verifique o procedimento com a GAV.")
                confirmar = st.checkbox("Estou ciente e desejo cancelar este registro e liberar a cota.", key=f"confirmar_cancelamento_{id_reserva}")
                if st.button("Cancelar reserva / link", key=f"cancelar_{id_reserva}", disabled=not confirmar):
                    try:
                        resposta = chamar_supabase("cancelar_reserva_admin", {"p_reserva_id": id_reserva})
                        if isinstance(resposta, dict) and resposta.get("cancelada") is True:
                            listar_reservas_exibicao.clear()
                            avisar_depois("Registro cancelado. A cota foi liberada no sistema, caso não exista outro bloqueio.")
                            st.rerun()
                        else:
                            st.error("O Supabase não confirmou o cancelamento. Confira a situação da reserva.")
                    except RuntimeError as erro:
                        st.error(f"Não foi possível cancelar: {erro}")
            elif r.get("status") == "cancelado":
                with st.expander("Excluir definitivamente esta reserva"):
                    st.warning("Esta ação é irreversível. A reserva, o pré-check-in e os dados dos acompanhantes serão apagados do banco de dados. Não afeta registros da GAV.")
                    texto_confirmacao = st.text_input(
                        "Para confirmar, digite EXCLUIR",
                        key=f"texto_exclusao_{id_reserva}",
                        placeholder="EXCLUIR",
                    )
                    if st.button(
                        "Excluir definitivamente",
                        key=f"excluir_{id_reserva}",
                        type="primary",
                        disabled=texto_confirmacao.strip() != "EXCLUIR",
                    ):
                        try:
                            resposta = chamar_supabase("excluir_reserva_cancelada_admin", {"p_reserva_id": id_reserva})
                            if isinstance(resposta, dict) and resposta.get("excluida") is True:
                                listar_reservas_exibicao.clear()
                                avisar_depois("Reserva excluída definitivamente do sistema.")
                                st.rerun()
                            else:
                                st.error("O Supabase não confirmou a exclusão.")
                        except RuntimeError as erro:
                            st.error(f"Não foi possível excluir: {erro}")

# ------------------------------------------------------------
# FINANCEIRO — lançamentos independentes das reservas existentes
# ------------------------------------------------------------
elif menu == "Financeiro":
    st.markdown('<div class="section-heading">Controle financeiro</div>', unsafe_allow_html=True)
    st.caption("Vendas, repasses aos cotistas e despesas — Sereias & Praianos Resorts")
    st.info("A administração é definida individualmente em cada venda. Despesas são lançadas separadamente e atribuídas à administração ou ao cotista.")
    mostrar_aviso_pendente()

    def financeiro_rpc(acao, dados=None):
        return chamar_supabase("financeiro_admin", {"p_acao": acao, "p_dados": dados or {}})

    try:
        registros_fin = financeiro_rpc("listar")
        if not isinstance(registros_fin, dict):
            raise RuntimeError("Resposta financeira inesperada do banco.")
    except RuntimeError as erro:
        st.error("O módulo financeiro ainda não está disponível no Supabase. Execute primeiro o arquivo SQL fornecido.")
        st.caption(str(erro))
        st.stop()

    vendas_fin = registros_fin.get("vendas") or []
    despesas_fin = registros_fin.get("despesas") or []
    def centavos(valor):
        return Decimal(str(valor or 0))
    total_vendido = sum((centavos(x.get("valor_venda")) for x in vendas_fin), Decimal("0"))
    total_admin = sum((centavos(x.get("valor_administracao")) for x in vendas_fin), Decimal("0"))
    total_cotistas = total_vendido - total_admin
    despesas_admin = sum((centavos(x.get("valor")) for x in despesas_fin if x.get("responsavel") == "Administracao"), Decimal("0"))
    despesas_cotistas = sum((centavos(x.get("valor")) for x in despesas_fin if x.get("responsavel") == "Cotista"), Decimal("0"))
    a,b,c,d = st.columns(4)
    a.metric("Vendas registradas", moeda_br(total_vendido))
    b.metric("Administração (bruto)", moeda_br(total_admin))
    c.metric("Cotistas (bruto)", moeda_br(total_cotistas))
    d.metric("Despesas totais", moeda_br(despesas_admin + despesas_cotistas))
    x,y = st.columns(2)
    x.metric("Administração após despesas", moeda_br(total_admin - despesas_admin))
    y.metric("Cotistas após despesas", moeda_br(total_cotistas - despesas_cotistas))
    st.caption("Os totais representam lançamentos registrados, não pagamentos efetivamente recebidos ou repassados.")

    aba_venda, aba_despesa, aba_historico = st.tabs(["Registrar venda", "Adicionar despesa", "Histórico"])
    with aba_venda:
        with st.form("fin_venda", clear_on_submit=True):
            c1,c2 = st.columns(2)
            with c1:
                descricao = st.text_input("Descrição da venda *", placeholder="Ex.: Cota 12 — Premium Resort")
                data_venda = st.date_input("Data da venda", value=date.today(), format="DD/MM/YYYY")
                valor_venda = st.number_input("Valor total da venda (R$)", min_value=0.0, step=50.0, format="%.2f")
            with c2:
                cotista_nome = st.text_input("Nome do cotista *")
                referencia = st.text_input("Referência / ID da reserva (opcional)")
                valor_admin = st.number_input("Valor da administração (R$)", min_value=0.0, step=25.0, format="%.2f")
            st.write("**Valor destinado ao cotista:**", moeda_br(Decimal(str(valor_venda)) - Decimal(str(valor_admin))))
            salvar_venda = st.form_submit_button("Salvar venda", type="primary")
        if salvar_venda:
            if not descricao.strip() or not cotista_nome.strip() or valor_venda <= 0 or valor_admin > valor_venda:
                st.error("Preencha descrição e cotista; a venda deve ser positiva e a administração não pode superar o valor vendido.")
            else:
                try:
                    financeiro_rpc("criar_venda", {"descricao": descricao.strip(), "cotista": cotista_nome.strip(), "referencia": referencia.strip(), "data": data_venda.isoformat(), "valor_venda": str(Decimal(str(valor_venda))), "valor_administracao": str(Decimal(str(valor_admin)))})
                    avisar_depois("Venda registrada com sucesso.")
                    st.rerun()
                except RuntimeError as erro:
                    st.error(f"Não foi possível registrar: {erro}")
    with aba_despesa:
        if not vendas_fin:
            st.warning("Registre uma venda antes de vincular despesas.")
        else:
            opcoes = {f"{v['descricao']} — {v['cotista']} ({str(v['id'])[:8]})": v["id"] for v in vendas_fin}
            with st.form("fin_despesa", clear_on_submit=True):
                venda_sel = st.selectbox("Venda relacionada *", list(opcoes))
                categoria = st.selectbox("Tipo de despesa", ["Limpeza", "Serviço de quarto", "Manutenção", "Lavanderia", "Outros"])
                descricao_despesa = st.text_input("Descrição do serviço *")
                responsavel = st.selectbox("Quem paga esta despesa?", ["Administracao", "Cotista"], format_func=lambda x: "Administração" if x == "Administracao" else "Cotista")
                c1,c2 = st.columns(2)
                with c1: data_despesa = st.date_input("Data da despesa", value=date.today(), format="DD/MM/YYYY")
                with c2: valor_despesa = st.number_input("Valor da despesa (R$)", min_value=0.0, step=10.0, format="%.2f")
                salvar_despesa = st.form_submit_button("Salvar despesa", type="primary")
            if salvar_despesa:
                if not descricao_despesa.strip() or valor_despesa <= 0:
                    st.error("Informe a descrição e um valor maior que zero.")
                else:
                    try:
                        financeiro_rpc("criar_despesa", {"venda_id": opcoes[venda_sel], "categoria": categoria, "descricao": descricao_despesa.strip(), "responsavel": responsavel, "data": data_despesa.isoformat(), "valor": str(Decimal(str(valor_despesa)))})
                        avisar_depois("Despesa registrada com sucesso.")
                        st.rerun()
                    except RuntimeError as erro:
                        st.error(f"Não foi possível registrar: {erro}")
    with aba_historico:
        st.subheader("Vendas")
        if vendas_fin:
            st.dataframe(pd.DataFrame([{"Data":v.get("data"), "Descrição":v.get("descricao"), "Cotista":v.get("cotista"), "Reserva":v.get("referencia"), "Venda":moeda_br(v.get("valor_venda")), "Administração":moeda_br(v.get("valor_administracao")), "Cotista (bruto)":moeda_br(centavos(v.get("valor_venda"))-centavos(v.get("valor_administracao")))} for v in vendas_fin]), width="stretch", hide_index=True)
        else: st.info("Nenhuma venda financeira registrada.")
        st.subheader("Despesas")
        if despesas_fin:
            st.dataframe(pd.DataFrame([{"Data":x.get("data"), "Categoria":x.get("categoria"), "Descrição":x.get("descricao"), "Responsável":x.get("responsavel"), "Venda ID":x.get("venda_id"), "Valor":moeda_br(x.get("valor"))} for x in despesas_fin]), width="stretch", hide_index=True)
        else: st.info("Nenhuma despesa registrada.")

# ------------------------------------------------------------
# CRONOGRAMAS
# ------------------------------------------------------------
elif menu == "Cronogramas":
    st.markdown('<div class="section-heading">Cronogramas dos resorts</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Consulte os períodos extraídos dos cronogramas PDF.</div>', unsafe_allow_html=True)

    col_r, col_a = st.columns(2)
    with col_r:
        resort_bruto = st.selectbox("Selecione o resort", list(ARQUIVOS_RESORTS.keys()))
    abas = base_dados.get(resort_bruto, {})
    with col_a:
        aba_bruta = st.selectbox("Selecione o bloco / torre", list(abas.keys()) if abas else ["Nenhum local encontrado"])

    if abas and aba_bruta in abas:
        df_exibir = abas[aba_bruta]
        filtro_texto = st.text_input("Filtrar linhas", placeholder="Digite cota, unidade ou informação...")
        if filtro_texto:
            mascara = df_exibir.astype(str).apply(
                lambda coluna: coluna.str.contains(filtro_texto, case=False, na=False, regex=False)
            ).any(axis=1)
            df_exibir = df_exibir[mascara]
        st.caption(f"{len(df_exibir)} linha(s) exibida(s) • Local: {aba_bruta}")
        st.dataframe(
            df_exibir, width="stretch", hide_index=True,
            column_config={
                "Check-in": st.column_config.DateColumn("Check-in", format="DD/MM/YYYY"),
                "Check-out": st.column_config.DateColumn("Check-out", format="DD/MM/YYYY"),
            },
        )
        df_csv = df_exibir.copy()
        for coluna_data in ("Check-in", "Check-out"):
            df_csv[coluna_data] = df_csv[coluna_data].dt.strftime("%d/%m/%Y")
        st.download_button(
            "Baixar esta tabela em CSV",
            icon=":material/download:",
            data=df_csv.to_csv(index=False, sep=";").encode("utf-8-sig"),
            file_name=f"{resort_bruto}_{aba_bruta}.csv".replace("/", "-"),
            mime="text/csv",
        )
    else:
        st.warning("Nenhum dado foi encontrado para este resort. Confira se o PDF está na pasta do aplicativo.")

# ------------------------------------------------------------
# CADASTROS
# ------------------------------------------------------------
elif menu == "Cadastros":
    st.markdown('<div class="section-heading">Cadastro de cotistas</div>', unsafe_allow_html=True)
    st.caption("Cadastre responsáveis e vincule cada cota à unidade correta. Informações restritas ao painel administrativo.")
    try:
        cotistas = chamar_supabase("gerenciar_cotistas_admin", {"p_acao": "listar", "p_dados": {}})
        if not isinstance(cotistas, list):
            raise RuntimeError("Resposta inesperada do cadastro.")
    except RuntimeError as erro:
        st.error(f"Cadastro indisponível: {erro}")
        st.info("Execute primeiro o arquivo cadastro_cotistas_supabase.sql no Supabase. O SUPABASE_KEY deve ser a chave service_role, mantida apenas nos Secrets.")
        st.stop()

    mostrar_aviso_pendente()
    st.metric("Cotistas cadastrados", len(cotistas))
    pesquisa = st.text_input("Pesquisar cotista ou cota", placeholder="Nome, telefone, resort, apartamento ou cota")
    termo = pesquisa.strip().casefold()
    exibidos = [c for c in cotistas if not termo or termo in json.dumps(c, ensure_ascii=False).casefold()]
    opcoes = {f"{c['nome']} · {str(c['id'])[:8]}": c for c in cotistas}
    aba_lista, aba_novo, aba_editar, aba_vinculo, aba_editar_vinculo = st.tabs(["Consultar", "Novo cotista", "Editar cotista", "Vincular cota", "Editar vínculo"])

    with aba_lista:
        if not exibidos:
            st.info("Nenhum cotista encontrado.")
        for c in exibidos:
            with st.expander(f"{c['nome']} · {len(c.get('vinculos') or [])} cota(s)"):
                st.write(f"**WhatsApp:** {md_seguro(c.get('telefone'), 'Não informado')}")
                if c.get('observacoes'):
                    st.write(f"**Observações:** {md_seguro(c['observacoes'])}")
                for v in c.get('vinculos') or []:
                    col_desc, col_del = st.columns([5, 1])
                    col_desc.write(md_seguro(f"{v['resort']} · {v['local']} · Andar {v.get('andar') or '—'} · Apto {v['apartamento']} · Cota {v['cota']}"))
                    col_desc.caption(md_seguro(f"UH: {v.get('uh') or '—'} · Tipo UH: {v.get('tipo_uh') or '—'} · Contrato: {v.get('contrato') or '—'}"))
                    # Desvincular em duas etapas: um clique acidental não apaga o vínculo.
                    if st.session_state.get("desvincular_pendente") == v['id']:
                        st.warning(f"Confirma remover o apartamento {v['apartamento']} (cota {v['cota']}) de {c['nome']}? Esta ação não pode ser desfeita.")
                        col_sim, col_nao = st.columns(2)
                        if col_sim.button("Confirmar desvinculação", key=f"desv_ok_{v['id']}", type="primary"):
                            try:
                                chamar_supabase("gerenciar_cotistas_admin", {"p_acao": "desvincular", "p_dados": {"id": v['id']}})
                                st.session_state.pop("desvincular_pendente", None)
                                avisar_depois("Vínculo removido.")
                                st.rerun()
                            except RuntimeError as erro:
                                st.error(str(erro))
                        if col_nao.button("Manter vínculo", key=f"desv_nao_{v['id']}"):
                            st.session_state.pop("desvincular_pendente", None)
                            st.rerun()
                    elif col_del.button("Desvincular", key=f"desv_{v['id']}"):
                        st.session_state["desvincular_pendente"] = v['id']
                        st.rerun()
                if not c.get('vinculos'):
                    st.caption("Nenhuma cota vinculada.")

    with aba_novo:
        with st.form("novo_cotista", clear_on_submit=True):
            nome = st.text_input("Nome completo *")
            telefone = st.text_input("WhatsApp / telefone")
            observacoes = st.text_area("Observações")
            salvar = st.form_submit_button("Salvar cotista", type="primary")
        if salvar:
            try:
                chamar_supabase("gerenciar_cotistas_admin", {"p_acao": "salvar", "p_dados": {"nome": nome, "telefone": telefone, "observacoes": observacoes}})
                avisar_depois("Cotista cadastrado!")
                st.rerun()
            except RuntimeError as erro:
                st.error(str(erro))

    with aba_editar:
        if not opcoes:
            st.info("Cadastre um cotista primeiro.")
        else:
            escolha = st.selectbox("Selecione o cotista", list(opcoes), key="editar_cotista")
            c = opcoes[escolha]
            with st.form(f"editar_form_{c['id']}"):
                nome = st.text_input("Nome *", value=c.get('nome') or '')
                telefone = st.text_input("WhatsApp / telefone", value=c.get('telefone') or '')
                observacoes = st.text_area("Observações", value=c.get('observacoes') or '')
                salvar = st.form_submit_button("Salvar alterações", type="primary")
            if salvar:
                try:
                    chamar_supabase("gerenciar_cotistas_admin", {"p_acao": "salvar", "p_dados": {"id": c['id'], "nome": nome, "telefone": telefone, "observacoes": observacoes}})
                    avisar_depois("Cadastro atualizado!")
                    st.rerun()
                except RuntimeError as erro:
                    st.error(str(erro))

    with aba_vinculo:
        if not opcoes:
            st.info("Cadastre um cotista primeiro.")
        else:
            escolha = st.selectbox("Responsável *", list(opcoes), key="responsavel_multiplas_cotas")
            cotista_atual = opcoes[escolha]
            if "qtd_novos_vinculos" not in st.session_state:
                st.session_state["qtd_novos_vinculos"] = 1

            with st.form("vincular_multiplas_cotas"):
                novos_vinculos = []
                adicionar_apartamento = False
                for i in range(st.session_state["qtd_novos_vinculos"]):
                    if i > 0:
                        st.markdown(f"**Apartamento / cota {i + 1}**")
                    resort_i = st.selectbox("Resort *", list(ARQUIVOS_RESORTS.keys()) + ["Outro / não identificado"], key=f"novo_resort_{i}")
                    locais_i = list(base_dados.get(resort_i, {}).keys())
                    if locais_i:
                        local_i = st.selectbox("Bloco / torre *", locais_i + ["Outro / conferir manualmente"], key=f"novo_local_{i}")
                    else:
                        local_i = st.text_input("Bloco / torre *", key=f"novo_local_texto_{i}")
                    andar_i = st.text_input("Andar", key=f"novo_andar_{i}", placeholder="Ex.: 08")
                    col_apartamento, col_mais = st.columns([4, 1], vertical_alignment="bottom")
                    with col_apartamento:
                        apartamento_i = st.text_input("Apartamento *", key=f"novo_apartamento_{i}", placeholder="Ex.: 809")
                    with col_mais:
                        if i == st.session_state["qtd_novos_vinculos"] - 1:
                            adicionar_apartamento = st.form_submit_button("➕ Adicionar", width="stretch")
                    uh_i = st.text_input("UH (unidade habitacional)", key=f"novo_uh_{i}")
                    tipo_uh_i = st.text_input("Tipo de UH", key=f"novo_tipo_uh_{i}")
                    contrato_i = st.text_input("Contrato", key=f"novo_contrato_{i}")
                    cota_i = st.text_input("Cota (número ou letra) *", key=f"novo_cota_{i}")
                    obs_i = st.text_area("Observações do vínculo", key=f"novo_obs_{i}")
                    novos_vinculos.append({"cotista_id": cotista_atual["id"], "resort": resort_i, "local": local_i, "apartamento": apartamento_i.strip(), "andar": andar_i.strip(), "uh": uh_i, "tipo_uh": tipo_uh_i, "contrato": contrato_i, "cota": cota_i.strip(), "observacoes": obs_i})
                    if i < st.session_state["qtd_novos_vinculos"] - 1:
                        st.divider()
                vincular = st.form_submit_button("Salvar apartamentos / cotas", type="primary")

            if adicionar_apartamento:
                st.session_state["qtd_novos_vinculos"] += 1
                st.rerun()

            if vincular:
                incompletos = [str(i + 1) for i, v in enumerate(novos_vinculos) if not all((v["resort"], v["local"], v["apartamento"], v["cota"]))]
                chaves = [(v["resort"].strip().casefold(), v["local"].strip().casefold(), v["apartamento"].casefold(), v["cota"].casefold()) for v in novos_vinculos]
                if incompletos:
                    st.error("Preencha resort, bloco/torre, apartamento e cota nas unidades: " + ", ".join(incompletos))
                elif len(chaves) != len(set(chaves)):
                    st.error("Existem unidades repetidas neste formulário. Confira os apartamentos e as cotas.")
                else:
                    gravados = 0
                    for i, dados_vinculo in enumerate(novos_vinculos, 1):
                        try:
                            chamar_supabase("gerenciar_cotistas_admin", {"p_acao": "vincular", "p_dados": dados_vinculo})
                            gravados += 1
                        except RuntimeError as erro:
                            st.error(f"Não foi possível salvar a unidade {i}: {erro}")
                            st.warning(f"{gravados} unidade(s) foram salvas antes do erro. Consulte o cadastro antes de tentar novamente, para evitar duplicações.")
                            break
                    else:
                        avisar_depois(f"{gravados} apartamento(s)/cota(s) vinculados a {cotista_atual['nome']}!")
                        st.session_state["qtd_novos_vinculos"] = 1
                        st.rerun()


    with aba_editar_vinculo:
        vinculos_disponiveis = [(c, v) for c in cotistas for v in (c.get("vinculos") or [])]
        if not vinculos_disponiveis:
            st.info("Vincule uma cota antes de editar seus dados.")
        else:
            opcoes_vinculo = {f"{c['nome']} · {v['resort']} · {v['local']} · Apto {v['apartamento']} · Cota {v['cota']} · {v['id'][:8]}": (c, v) for c, v in vinculos_disponiveis}
            selecionado = st.selectbox("Selecione o vínculo", list(opcoes_vinculo), key="editar_vinculo_sel")
            _, v = opcoes_vinculo[selecionado]
            with st.form(f"editar_vinculo_form_{v['id']}"):
                resort_ed = st.text_input("Resort *", value=v.get("resort") or "")
                local_ed = st.text_input("Bloco / torre *", value=v.get("local") or "")
                andar_ed = st.text_input("Andar", value=v.get("andar") or "")
                apartamento_ed = st.text_input("Apartamento *", value=v.get("apartamento") or "")
                cota_ed = st.text_input("Cota *", value=v.get("cota") or "")
                uh_ed = st.text_input("UH", value=v.get("uh") or "")
                tipo_ed = st.text_input("Tipo de UH", value=v.get("tipo_uh") or "")
                contrato_ed = st.text_input("Contrato", value=v.get("contrato") or "")
                obs_ed = st.text_area("Observações", value=v.get("observacoes") or "")
                salvar_vinculo = st.form_submit_button("Salvar alterações do vínculo", type="primary")
            if salvar_vinculo:
                try:
                    chamar_supabase("gerenciar_cotistas_admin", {"p_acao": "editar_vinculo", "p_dados": {
                        "id": v["id"], "resort": resort_ed, "local": local_ed,
                        "apartamento": apartamento_ed, "andar": andar_ed, "cota": cota_ed,
                        "uh": uh_ed, "tipo_uh": tipo_ed, "contrato": contrato_ed,
                        "observacoes": obs_ed}})
                    avisar_depois("Vínculo atualizado!")
                    st.rerun()
                except RuntimeError as erro:
                    st.error(str(erro))

# ------------------------------------------------------------
# RODAPE
# ------------------------------------------------------------
st.markdown("---")
st.markdown(
    '<p style="text-align:center;color:#8190a0;font-size:.78rem;">Salinas Resorts • Painel administrativo de consulta de cotas</p>',
    unsafe_allow_html=True,
)
