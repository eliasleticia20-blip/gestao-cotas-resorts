"""Design System — Sereias & Praianos Resorts · Gestão de Cotas.

Tudo o que é visual fica aqui: paleta, tipografia, ícones, componentes HTML
reutilizáveis e gráficos. O app.py só chama estas funções, assim cada tela
segue o mesmo padrão.

Regras:
- Todo texto vindo de usuários/banco é escapado com html.escape aqui dentro.
- Nenhum componente cria dados: eles apenas exibem valores calculados no app.
- Animações curtas (≤ 220 ms) e desligadas para quem prefere menos movimento.
"""
import html as _html

import altair as alt
import pandas as pd

# ---------------------------------------------------------------- paleta
PALETA = {
    "verde_900": "#13261C", "verde_800": "#17301F", "verde_700": "#1F4D3A",
    "verde_600": "#2B6249", "verde_200": "#CFDDD4", "verde_100": "#E6EFE9", "verde_50": "#F1F6F2",
    "ouro_700": "#8C6C38", "ouro_600": "#A8844A", "ouro_500": "#C2A06A", "ouro_100": "#F4ECDD",
    "areia_50": "#FBF9F5", "areia_100": "#F6F3ED", "areia_200": "#EFEBE3", "linha": "#E3DDD1",
    "tinta": "#1E2622", "tinta_2": "#4F5A54", "tinta_3": "#7C847F",
    "sucesso": "#2E7D57", "sucesso_bg": "#E4F2EA", "alerta": "#94600F", "alerta_bg": "#FBF0DA",
    "perigo": "#A63D3A", "perigo_bg": "#F8E4E2", "info": "#2F6680", "info_bg": "#E3EEF4",
    "neutro": "#5F6B66", "neutro_bg": "#EEF0EE",
}
P = PALETA

# ---------------------------------------------------------------- ícones (traço fino, estilo consistente)
_ICONES = {
    "painel": '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>',
    "calendario": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/>',
    "entrada": '<path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/><path d="m10 17 5-5-5-5"/><path d="M15 12H3"/>',
    "saida": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5"/><path d="M21 12H9"/>',
    "cama": '<path d="M2 20v-8a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v8"/><path d="M4 10V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v4"/><path d="M12 4v6M2 17h20"/>',
    "link": '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7.1-7.1l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7.1 7.1l1.7-1.7"/>',
    "carteira": '<path d="M19 7V5a2 2 0 0 0-2-2H5a2 2 0 0 0 0 4h14a2 2 0 0 1 2 2v4h-4a2 2 0 0 0 0 4h4v2a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5"/>',
    "tendencia": '<path d="m22 7-8.5 8.5-5-5L2 17"/><path d="M16 7h6v6"/>',
    "recibo": '<path d="M4 2v20l3-2 3 2 3-2 3 2 3-2 3 2V2l-3 2-3-2-3 2-3-2-3 2Z"/><path d="M8 8h8M8 12h8M8 16h5"/>',
    "predio": '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M9 22v-4h6v4M8 6h.01M12 6h.01M16 6h.01M8 10h.01M12 10h.01M16 10h.01M8 14h.01M12 14h.01M16 14h.01"/>',
    "relogio": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "busca": '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
    "usuarios": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
    "documento": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6M8 13h8M8 17h5"/>',
    "alerta": '<path d="m21.7 18-8-14a2 2 0 0 0-3.4 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.7-3Z"/><path d="M12 9v4M12 17h.01"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
    "ondas": '<path d="M2 8c2.5 0 2.5 2 5 2s2.5-2 5-2 2.5 2 5 2 2.5-2 5-2M2 14c2.5 0 2.5 2 5 2s2.5-2 5-2 2.5 2 5 2 2.5-2 5-2"/>',
    "escudo": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/>',
    "vazio": '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.5 5.1 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.5-6.9A2 2 0 0 0 16.8 4H7.2a2 2 0 0 0-1.7 1.1Z"/>',
}


def icone(nome, tamanho=20, cor="currentColor", espessura=1.7):
    caminho = _ICONES.get(nome, _ICONES["ondas"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(tamanho)}" height="{int(tamanho)}" '
            f'viewBox="0 0 24 24" fill="none" stroke="{cor}" stroke-width="{espessura}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{caminho}</svg>')


def _e(texto):
    return _html.escape(str(texto if texto is not None else ""))


# ---------------------------------------------------------------- componentes
def cabecalho(titulo, subtitulo="", rotulo="", lateral_html=""):
    """Cabeçalho padrão de página: rótulo dourado, título serifado e subtítulo."""
    return (
        '<header class="dsp-head">'
        '<div class="dsp-head-txt">'
        + (f'<div class="dsp-eyebrow">{_e(rotulo)}</div>' if rotulo else "")
        + f'<h1 class="dsp-title">{_e(titulo)}</h1>'
        + (f'<p class="dsp-sub">{_e(subtitulo)}</p>' if subtitulo else "")
        + '</div>'
        + (f'<div class="dsp-head-side">{lateral_html}</div>' if lateral_html else "")
        + '</header>'
    )


def secao(titulo, subtitulo="", nome_icone=""):
    ic = f'<span class="dsp-sec-ic">{icone(nome_icone, 18)}</span>' if nome_icone else ""
    sub = f'<span class="dsp-sec-sub">{_e(subtitulo)}</span>' if subtitulo else ""
    return f'<div class="dsp-sec">{ic}<span class="dsp-sec-t">{_e(titulo)}</span>{sub}</div>'


def kpi(rotulo, valor, detalhe="", nome_icone="", tom="verde", progresso=None, destaque=False, dica=""):
    """Cartão de indicador. `progresso` (0–1) desenha uma barra fina; `destaque` usa fundo verde."""
    barra = ""
    if progresso is not None:
        pct = max(0.0, min(1.0, float(progresso))) * 100
        barra = f'<div class="dsp-kpi-bar"><span style="width:{pct:.1f}%"></span></div>'
    ic = f'<span class="dsp-kpi-ic tom-{_e(tom)}">{icone(nome_icone, 18)}</span>' if nome_icone else ""
    titulo_dica = f' title="{_e(dica)}"' if dica else ""
    return (
        f'<div class="dsp-kpi{" dsp-kpi-destaque" if destaque else ""}"{titulo_dica}>'
        f'<div class="dsp-kpi-top"><span class="dsp-kpi-label">{_e(rotulo)}</span>{ic}</div>'
        f'<div class="dsp-kpi-valor">{_e(valor)}</div>'
        + (f'<div class="dsp-kpi-det">{_e(detalhe)}</div>' if detalhe else "")
        + barra + '</div>'
    )


def grade(cartoes_html, minimo=210, colunas=None):
    """Grade responsiva. Sem `colunas`, reorganiza sozinha pela largura; com `colunas`
    usa esse número no desktop, metade em telas médias e 2 no celular (sem cartão sobrando)."""
    if colunas:
        return (f'<div class="dsp-grid dsp-grid-fixa" style="--cols:{int(colunas)};--cols-m:{max(2, int(colunas) // 2)}">'
                f'{"".join(cartoes_html)}</div>')
    return f'<div class="dsp-grid" style="--min:{int(minimo)}px">{"".join(cartoes_html)}</div>'


_TONS_STATUS = {
    "confirmado": ("Confirmada", "sucesso"), "preenchido": ("Confirmada", "sucesso"),
    "pendente": ("Aguardando cliente", "alerta"), "expirado": ("Link expirado", "neutro"),
    "cancelado": ("Cancelada", "perigo"),
}


def pill(texto, tom="neutro"):
    return f'<span class="dsp-pill tom-{_e(tom)}"><i></i>{_e(texto)}</span>'


def pill_status(status, expirado=False):
    chave = "expirado" if (status == "pendente" and expirado) else str(status or "").lower()
    texto, tom = _TONS_STATUS.get(chave, (str(status or "Indefinida").capitalize(), "neutro"))
    return pill(texto, tom)


def estado_vazio(titulo, texto="", nome_icone="vazio"):
    return (f'<div class="dsp-vazio"><div class="dsp-vazio-ic">{icone(nome_icone, 26)}</div>'
            f'<div class="dsp-vazio-t">{_e(titulo)}</div>'
            + (f'<div class="dsp-vazio-x">{_e(texto)}</div>' if texto else "") + '</div>')


def linha_lista(titulo, meta="", direita_html="", nome_icone="", tom_icone="verde"):
    """Linha de lista compacta (agenda, próximas reservas, resorts)."""
    ic = f'<span class="dsp-li-ic tom-{_e(tom_icone)}">{icone(nome_icone, 16)}</span>' if nome_icone else ""
    return (f'<div class="dsp-li">{ic}<div class="dsp-li-txt"><div class="dsp-li-t">{_e(titulo)}</div>'
            + (f'<div class="dsp-li-m">{_e(meta)}</div>' if meta else "")
            + f'</div><div class="dsp-li-r">{direita_html}</div></div>')


def cartao(conteudo_html, classe=""):
    return f'<div class="dsp-card {classe}">{conteudo_html}</div>'


def marca_lateral(logo_url, usuario="Administração", detalhe=""):
    return (f'<div class="dsp-brand"><img src="{_e(logo_url)}" alt="Sereias &amp; Praianos Resorts"></div>'
            '<div class="dsp-brand-sub">Gestão de Cotas · Salinas</div>')


def bloco_usuario(nome="Administração", detalhe=""):
    iniciais = "".join(p[0] for p in str(nome).split()[:2]).upper() or "AD"
    return (f'<div class="dsp-user"><span class="dsp-avatar">{_e(iniciais)}</span>'
            f'<div><div class="dsp-user-n">{_e(nome)}</div><div class="dsp-user-d">{_e(detalhe)}</div></div>'
            '<span class="dsp-online" title="Sessão ativa"></span></div>')


# ---------------------------------------------------------------- gráficos
_EIXO = dict(labelColor=P["tinta_3"], titleColor=P["tinta_2"], domainColor=P["linha"],
             gridColor="#EEE9DF", tickColor=P["linha"], labelFont="DM Sans", titleFont="DM Sans",
             labelFontSize=11, titleFontSize=11)


def _base(chart, altura):
    return (chart.properties(height=altura)
            .configure_view(strokeWidth=0)
            .configure_axis(**_EIXO)
            .configure_legend(labelColor=P["tinta_2"], titleColor=P["tinta_2"], labelFont="DM Sans",
                              titleFont="DM Sans", orient="bottom", symbolType="circle", labelFontSize=12)
            .configure(background="transparent", font="DM Sans"))


def grafico_financeiro(df_mensal, altura=270):
    """Barras agrupadas por mês. df_mensal: colunas Mês (str), Ordem (int), Indicador, Valor."""
    cores = alt.Scale(domain=["Faturamento", "Administração", "Despesas"],
                      range=[P["verde_700"], P["ouro_500"], P["perigo"]])
    graf = alt.Chart(df_mensal).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=16).encode(
        x=alt.X("Mês:N", sort=alt.SortField("Ordem"), title=None, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("Indicador:N", sort=["Faturamento", "Administração", "Despesas"]),
        y=alt.Y("Valor:Q", title=None, axis=alt.Axis(format="~s", grid=True, tickCount=5)),
        color=alt.Color("Indicador:N", scale=cores, title=None, sort=["Faturamento", "Administração", "Despesas"]),
        tooltip=[alt.Tooltip("Mês:N"), alt.Tooltip("Indicador:N"), alt.Tooltip("Rotulo:N", title="Valor")],
    )
    return _base(graf, altura)


def grafico_status(df_status, altura=230):
    """Rosca por situação. df_status: colunas Situação, Quantidade, Cor."""
    graf = alt.Chart(df_status).mark_arc(innerRadius=62, outerRadius=96, cornerRadius=3, padAngle=0.015).encode(
        theta=alt.Theta("Quantidade:Q", stack=True),
        color=alt.Color("Situação:N", scale=alt.Scale(domain=list(df_status["Situação"]), range=list(df_status["Cor"])),
                        legend=alt.Legend(orient="right", title=None, labelFontSize=12)),
        tooltip=["Situação:N", "Quantidade:Q"],
    )
    return _base(graf, altura)


# ---------------------------------------------------------------- CSS
_FONTES = ("@import url('https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700"
           "&family=Playfair+Display:wght@500;600;700&display=swap');")

_TOKENS = f"""
:root {{
  --v900:{P['verde_900']}; --v800:{P['verde_800']}; --v700:{P['verde_700']}; --v600:{P['verde_600']};
  --v200:{P['verde_200']}; --v100:{P['verde_100']}; --v50:{P['verde_50']};
  --o700:{P['ouro_700']}; --o600:{P['ouro_600']}; --o500:{P['ouro_500']}; --o100:{P['ouro_100']};
  --a50:{P['areia_50']}; --a100:{P['areia_100']}; --a200:{P['areia_200']}; --linha:{P['linha']};
  --t1:{P['tinta']}; --t2:{P['tinta_2']}; --t3:{P['tinta_3']};
  --ok:{P['sucesso']}; --okbg:{P['sucesso_bg']}; --al:{P['alerta']}; --albg:{P['alerta_bg']};
  --pe:{P['perigo']}; --pebg:{P['perigo_bg']}; --in:{P['info']}; --inbg:{P['info_bg']};
  --ne:{P['neutro']}; --nebg:{P['neutro_bg']};
  --r-sm:8px; --r-md:12px; --r-lg:16px; --r-xl:22px;
  --sh-1:0 1px 2px rgba(19,38,28,.05), 0 1px 1px rgba(19,38,28,.03);
  --sh-2:0 1px 2px rgba(19,38,28,.04), 0 10px 28px -12px rgba(19,38,28,.16);
  --sh-3:0 2px 4px rgba(19,38,28,.05), 0 22px 44px -20px rgba(19,38,28,.28);
  --serif:'Playfair Display', Georgia, serif; --sans:'DM Sans', system-ui, sans-serif;
  --ease:cubic-bezier(.2,.7,.2,1);
}}
"""

_CSS_PAINEL = """
/* ---------- base ---------- */
.stApp { background: var(--a100); }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stAppDeployButton"] { display: none; }
[data-testid="stMainBlockContainer"] { max-width: 1380px; padding: 2.1rem 2.4rem 3rem; }
[data-testid="stMain"] p, [data-testid="stMain"] li { color: var(--t2); }
[data-testid="stMain"] strong { color: var(--t1); }
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3, [data-testid="stMain"] h4 { color: var(--v900); letter-spacing: -.01em; }
[data-testid="stMainBlockContainer"] > div { animation: dspEntrada .22s var(--ease) both; }
@keyframes dspEntrada { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
hr { border-color: var(--linha) !important; }

/* ---------- cabeçalho de página ---------- */
.dsp-head { display:flex; align-items:flex-end; justify-content:space-between; gap:20px; margin: 0 0 22px; flex-wrap: wrap; }
.dsp-eyebrow { font: 600 .72rem/1 var(--sans); letter-spacing: .2em; text-transform: uppercase; color: var(--o600); margin-bottom: 10px; }
.dsp-title { font-family: var(--serif) !important; font-weight: 600 !important; font-size: clamp(1.75rem, 2.6vw, 2.35rem) !important;
  line-height: 1.12 !important; color: var(--v900) !important; margin: 0 !important; padding: 0 !important; letter-spacing: -.015em !important; }
.dsp-sub { margin: 8px 0 0 !important; color: var(--t3) !important; font-size: .95rem; max-width: 720px; }
.dsp-head-side { display:flex; gap:10px; align-items:center; }
.dsp-date { font: 500 .85rem var(--sans); color: var(--t2); background: #fff; border: 1px solid var(--linha);
  padding: 8px 14px; border-radius: 999px; box-shadow: var(--sh-1); white-space: nowrap; }

/* ---------- seção ---------- */
.dsp-sec { display:flex; align-items:center; gap:10px; margin: 26px 0 12px; flex-wrap: wrap; }
.dsp-sec-ic { display:inline-flex; width:30px; height:30px; border-radius:9px; align-items:center; justify-content:center;
  background: var(--v100); color: var(--v700); }
.dsp-sec-t { font: 600 1.02rem var(--sans); color: var(--v900); letter-spacing: -.005em; }
.dsp-sec-sub { color: var(--t3); font-size: .85rem; }

/* ---------- cartões ---------- */
.dsp-card { background:#fff; border:1px solid var(--linha); border-radius: var(--r-lg); padding: 18px 20px; box-shadow: var(--sh-2); }
.dsp-grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(var(--min, 210px), 1fr)); gap: 14px; margin: 2px 0 6px; }
.dsp-grid-fixa { grid-template-columns: repeat(var(--cols), minmax(0, 1fr)); }
@media (max-width: 1280px) { .dsp-grid-fixa { grid-template-columns: repeat(var(--cols-m), minmax(0, 1fr)); } }
.dsp-kpi { position:relative; background:#fff; border:1px solid var(--linha); border-radius: var(--r-lg); padding: 16px 18px 15px;
  box-shadow: var(--sh-1); transition: transform .18s var(--ease), box-shadow .18s var(--ease); overflow:hidden; min-height: 112px; }
.dsp-kpi:hover { transform: translateY(-2px); box-shadow: var(--sh-2); }
.dsp-kpi-top { display:flex; align-items:center; justify-content:space-between; gap:10px; }
.dsp-kpi-label { font: 500 .8rem var(--sans); color: var(--t3); letter-spacing: .01em; }
.dsp-kpi-ic { display:inline-flex; width:32px; height:32px; border-radius: 10px; align-items:center; justify-content:center; flex-shrink:0; }
.dsp-kpi-valor { font: 600 1.85rem/1.15 var(--sans); color: var(--v900); margin-top: 10px; letter-spacing: -.02em; font-variant-numeric: tabular-nums; }
.dsp-kpi-det { font-size: .8rem; color: var(--t3); margin-top: 5px; }
.dsp-kpi-bar { height: 5px; background: var(--a200); border-radius: 99px; margin-top: 12px; overflow: hidden; }
.dsp-kpi-bar span { display:block; height:100%; border-radius: 99px; background: linear-gradient(90deg, var(--v600), var(--o500)); }
.dsp-kpi-destaque { background: linear-gradient(150deg, var(--v700) 0%, var(--v800) 100%); border-color: var(--v800); }
.dsp-kpi-destaque::after { content:""; position:absolute; right:-40px; top:-40px; width:130px; height:130px; border-radius:50%;
  background: radial-gradient(circle, rgba(194,160,106,.28), transparent 70%); }
.dsp-kpi-destaque .dsp-kpi-label, .dsp-kpi-destaque .dsp-kpi-det { color: #CFDDD4; }
.dsp-kpi-destaque .dsp-kpi-valor { color: #fff; }
.dsp-kpi-destaque .dsp-kpi-bar { background: rgba(255,255,255,.14); }

/* tons (ícones e etiquetas) */
.tom-verde { background: var(--v100); color: var(--v700); }
.tom-ouro { background: var(--o100); color: var(--o700); }
.tom-sucesso { background: var(--okbg); color: var(--ok); }
.tom-alerta { background: var(--albg); color: var(--al); }
.tom-perigo { background: var(--pebg); color: var(--pe); }
.tom-info { background: var(--inbg); color: var(--in); }
.tom-neutro { background: var(--nebg); color: var(--ne); }
.dsp-kpi-destaque .dsp-kpi-ic { background: rgba(255,255,255,.12); color: #F1E3C4; }

/* ---------- etiquetas de situação ---------- */
.dsp-pill { display:inline-flex; align-items:center; gap:6px; padding: 4px 10px 4px 8px; border-radius: 999px;
  font: 600 .74rem/1.2 var(--sans); white-space: nowrap; letter-spacing: .01em; }
.dsp-pill i { width:6px; height:6px; border-radius:50%; background: currentColor; display:inline-block; }

/* ---------- listas ---------- */
.dsp-li { display:flex; align-items:center; gap:12px; padding: 11px 2px; border-bottom: 1px solid #F0ECE4; }
.dsp-li:last-child { border-bottom: 0; }
.dsp-li-ic { display:inline-flex; width:32px; height:32px; border-radius:10px; align-items:center; justify-content:center; flex-shrink:0; }
.dsp-li-txt { min-width:0; flex:1; }
.dsp-li-t { font: 600 .9rem var(--sans); color: var(--t1); overflow-wrap: anywhere; }
.dsp-li-m { font-size: .78rem; color: var(--t3); margin-top: 2px; }
.dsp-li-r { flex-shrink: 0; text-align: right; font: 600 .85rem var(--sans); color: var(--t2); }

/* ---------- estado vazio ---------- */
.dsp-vazio { text-align:center; padding: 34px 20px; border: 1px dashed #D9D2C4; border-radius: var(--r-lg); background: var(--a50); }
.dsp-vazio-ic { width:52px; height:52px; margin: 0 auto 12px; border-radius: 16px; display:flex; align-items:center; justify-content:center;
  background: var(--v100); color: var(--v700); }
.dsp-vazio-t { font: 600 1rem var(--sans); color: var(--v900); }
.dsp-vazio-x { font-size: .86rem; color: var(--t3); margin-top: 6px; max-width: 460px; margin-inline: auto; }

/* ---------- calendário ---------- */
.dsp-cal-head { display:flex; justify-content:space-between; align-items:center; margin-bottom: 12px; }
.dsp-cal-mes { font: 600 1rem var(--sans); color: var(--v900); }
.calendar-grid { display:grid; grid-template-columns: repeat(7, minmax(0,1fr)); gap: 5px; }
.calendar-day { min-height: 34px; display:flex; align-items:center; justify-content:center; border-radius: 9px; color: var(--t2);
  font: 500 .83rem var(--sans); font-variant-numeric: tabular-nums; }
.calendar-day.head { font-weight: 600; color: var(--t3); background: transparent; font-size: .72rem; text-transform: uppercase; letter-spacing: .06em; }
.calendar-day.booked { background: var(--v700); color: #fff; font-weight: 700; }
.calendar-day.pending { background: var(--o100); color: var(--o700); font-weight: 700; }
.calendar-day.today { outline: 2px solid var(--o500); outline-offset: -2px; }
.dsp-legenda { display:flex; gap:14px; flex-wrap:wrap; margin-top: 14px; font-size: .76rem; color: var(--t3); }
.dsp-legenda span { display:inline-flex; align-items:center; gap:6px; }
.dsp-legenda b { width:10px; height:10px; border-radius:3px; display:inline-block; }

/* ---------- widgets Streamlit ---------- */
[data-testid="stMain"] [data-testid="stWidgetLabel"] p { font-weight: 600 !important; color: var(--t1) !important; font-size: .86rem !important; }
[data-testid="stMain"] [data-baseweb="input"], [data-testid="stMain"] [data-baseweb="select"] > div,
[data-testid="stMain"] [data-baseweb="textarea"] { background: #fff !important; transition: border-color .15s, box-shadow .15s; }
[data-testid="stMain"] [data-baseweb="input"]:focus-within, [data-testid="stMain"] [data-baseweb="select"] > div:focus-within,
[data-testid="stMain"] [data-baseweb="textarea"]:focus-within { box-shadow: 0 0 0 3px rgba(31,77,58,.12) !important; }
[data-testid="stMain"] button { transition: transform .12s var(--ease), box-shadow .15s, background-color .15s, border-color .15s; font-weight: 600 !important; }
[data-testid="stMain"] button:active:not(:disabled) { transform: scale(.98); }
[data-testid="stMain"] [data-testid="stBaseButton-primary"], [data-testid="stMain"] [data-testid="stBaseButton-primaryFormSubmit"] {
  background: linear-gradient(180deg, var(--v600), var(--v700)) !important; border: 1px solid var(--v800) !important; color: #fff !important;
  box-shadow: 0 1px 0 rgba(255,255,255,.12) inset, 0 6px 16px -8px rgba(31,77,58,.6) !important; min-height: 44px; border-radius: 11px !important; }
[data-testid="stMain"] [data-testid="stBaseButton-primary"]:hover, [data-testid="stMain"] [data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background: var(--v800) !important; }
[data-testid="stMain"] [data-testid="stBaseButton-primary"] p, [data-testid="stMain"] [data-testid="stBaseButton-primaryFormSubmit"] p { color:#fff !important; }
[data-testid="stMain"] [data-testid="stBaseButton-primary"]:disabled { background: #B9C3BD !important; border-color:#B9C3BD !important; box-shadow:none !important; }
[data-testid="stMain"] [data-testid="stBaseButton-secondary"], [data-testid="stMain"] [data-testid="stBaseButton-secondaryFormSubmit"] {
  background: #fff !important; border: 1px solid var(--linha) !important; color: var(--v800) !important; min-height: 40px; border-radius: 11px !important; box-shadow: var(--sh-1); }
[data-testid="stMain"] [data-testid="stBaseButton-secondary"]:hover:not(:disabled) { border-color: var(--v600) !important; color: var(--v700) !important; background: var(--v50) !important; }
[data-testid="stMain"] [data-testid="stBaseButton-secondary"] p { color: inherit !important; }

/* contêineres com borda = cartões */
[data-testid="stMain"] [data-testid="stVerticalBlock"][data-test-border="true"],
[data-testid="stMain"] div[data-testid="stVerticalBlock"]:where([style*="border"]) { background: #fff; }
[data-testid="stMain"] [data-testid="stForm"] { background: #fff; border: 1px solid var(--linha) !important; border-radius: var(--r-lg) !important;
  padding: 22px 24px !important; box-shadow: var(--sh-2); }

/* abas */
[data-testid="stTabs"] [role="tablist"] { gap: 4px; border-bottom: 1px solid var(--linha); }
[data-testid="stTab"] { padding: 10px 14px !important; border-radius: 10px 10px 0 0; }
[data-testid="stTab"] p { font-weight: 600 !important; color: var(--t3) !important; }
[data-testid="stTab"][aria-selected="true"] p { color: var(--v700) !important; }
[data-testid="stTab"]:hover p { color: var(--v700) !important; }

/* alertas */
[data-testid="stAlertContainer"] { border-radius: 12px !important; border: 1px solid transparent; }
[data-testid="stAlertContentInfo"] p, [data-testid="stAlertContentInfo"] { color: var(--in) !important; }
[data-testid="stAlertContentSuccess"] p { color: var(--ok) !important; }
[data-testid="stAlertContentWarning"] p { color: var(--al) !important; }
[data-testid="stAlertContentError"] p { color: var(--pe) !important; }

/* expansores */
[data-testid="stExpander"] details { background:#fff; border: 1px solid var(--linha) !important; border-radius: 12px !important; box-shadow: var(--sh-1); }
[data-testid="stExpander"] summary:hover p { color: var(--v700) !important; }
[data-testid="stExpander"] summary p { font-weight: 600 !important; color: var(--t1) !important; }

/* métricas nativas */
[data-testid="stMetric"] { background:#fff; border:1px solid var(--linha); border-radius: var(--r-lg); padding: 14px 18px; box-shadow: var(--sh-1); }
[data-testid="stMetricLabel"] p { color: var(--t3) !important; font-weight: 500 !important; }
[data-testid="stMetricValue"] { color: var(--v900) !important; font-weight: 600 !important; font-variant-numeric: tabular-nums; }

/* tabelas */
[data-testid="stDataFrame"] { border: 1px solid var(--linha); border-radius: var(--r-md); overflow: hidden; box-shadow: var(--sh-1); background:#fff; }

/* código (links gerados) */
[data-testid="stCode"] pre { background: var(--v50) !important; border: 1px dashed var(--v200); border-radius: 12px !important; }

/* notificações */
[data-testid="stToast"] { background: var(--v800) !important; color: #fff !important; border-radius: 14px !important; box-shadow: var(--sh-3) !important; }
[data-testid="stToast"] p { color: #F3EEE2 !important; }

/* ---------- barra lateral ---------- */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #17301F 0%, #13261C 100%) !important; }
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top: 0 !important; }
.dsp-brand { display:flex; justify-content:center; padding: 4px 8px 0; }
.dsp-brand img { width: 100%; max-width: 190px; height: auto; filter: drop-shadow(0 8px 16px rgba(0,0,0,.28)); }
.dsp-brand-sub { text-align:center; font: 600 .66rem var(--sans); letter-spacing: .26em; text-transform: uppercase; color: #BFA472; margin: 6px 0 18px; }
[data-testid="stSidebar"] [data-testid="stRadio"] > label { display:none; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] { gap: 2px !important; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div { position: relative; }
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has([data-testid="stRadio"]),
[data-testid="stSidebar"] [data-testid="stRadio"], [data-testid="stSidebar"] [data-testid="stRadioGroup"],
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div, [data-testid="stSidebar"] [data-testid="stRadioGroup"] label { width: 100% !important; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] { display:flex !important; align-items:center; box-sizing: border-box; width: 100%; padding: 9px 12px !important; border-radius: 10px; margin: 0 !important;
  transition: background-color .15s var(--ease), color .15s; cursor: pointer; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child { display: none !important; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] p { color: #C9D3CC !important; font: 500 .92rem var(--sans) !important; display:flex; align-items:center; gap:10px; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] [data-testid="stIconMaterial"] { color: #8FA597 !important; font-size: 1.15rem !important; }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover { background: rgba(255,255,255,.06); }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover p { color: #fff !important; }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) { background: rgba(201,168,106,.14); box-shadow: inset 3px 0 0 #C9A86A; }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) p { color: #fff !important; font-weight: 600 !important; }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) [data-testid="stIconMaterial"] { color: #D9BC83 !important; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(1) { margin-top: 26px; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(2),
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(5) { margin-top: 34px; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(1)::before,
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(2)::before,
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(5)::before {
  position:absolute; top:-22px; left:12px; white-space: nowrap; font: 600 .64rem var(--sans); letter-spacing: .2em; text-transform: uppercase; color: #7E968A; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(1)::before { content: "Visão geral"; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(2)::before { content: "Operação"; }
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(5)::before { content: "Gestão"; }
.dsp-badge-css { display:none; }
[data-testid="stSidebar"] [data-testid="stRadioOption"]::after { margin-left:auto; }
.dsp-user { display:flex; align-items:center; gap:11px; padding: 12px; border-radius: 14px; background: rgba(255,255,255,.05);
  border: 1px solid rgba(255,255,255,.07); margin: 4px 0 10px; }
.dsp-avatar { width:36px; height:36px; border-radius: 11px; display:flex; align-items:center; justify-content:center;
  background: linear-gradient(140deg, #C9A86A, #9C7A42); color: #17301F; font: 700 .8rem var(--sans); flex-shrink:0; }
.dsp-user-n { font: 600 .86rem var(--sans); color: #F1ECE0; }
.dsp-user-d { font-size: .72rem; color: #94A99C; margin-top: 1px; }
.dsp-online { width:8px; height:8px; border-radius:50%; background:#5FC08B; margin-left:auto; box-shadow: 0 0 0 3px rgba(95,192,139,.18); }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.08) !important; margin: 14px 0 !important; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: #8FA597 !important; }
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] { background: transparent !important; border: 1px solid rgba(255,255,255,.14) !important;
  color: #E3DDD0 !important; border-radius: 10px !important; min-height: 38px; }
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] p, [data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] span { color: #E3DDD0 !important; }
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover { background: rgba(255,255,255,.07) !important; border-color: rgba(201,168,106,.55) !important; }

/* ---------- busca (Consultar cotas) ---------- */
.dsp-hero { position:relative; border-radius: var(--r-xl); overflow:hidden; min-height: 210px; padding: 34px 36px; display:flex; flex-direction:column;
  justify-content:center; margin-bottom: 18px; box-shadow: var(--sh-2); background-size: cover; background-position: center 55%; }
.dsp-hero::before { content:""; position:absolute; inset:0; background: linear-gradient(95deg, rgba(19,38,28,.92) 0%, rgba(23,48,31,.74) 45%, rgba(23,48,31,.12) 100%); }
.dsp-hero > * { position:relative; }
.dsp-hero .dsp-eyebrow { color: #D9BC83; }
.dsp-hero h1 { font-family: var(--serif) !important; color:#fff !important; font-size: clamp(1.8rem, 3vw, 2.6rem) !important; font-weight:600 !important; margin:0 !important; padding:0 !important; }
.dsp-hero p { color: #E3EADF !important; margin: 8px 0 0 !important; max-width: 520px; }
.st-key-modo_pesquisa_premium [role="radiogroup"] { display:grid !important; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 10px; }
.st-key-modo_pesquisa_premium [data-testid="stRadioOption"] { background:#fff; border:1px solid var(--linha); border-radius: 12px; padding: 13px 16px !important;
  box-shadow: var(--sh-1); transition: border-color .15s, box-shadow .15s; }
.st-key-modo_pesquisa_premium [data-testid="stRadioOption"]:has(input:checked) { border-color: var(--v700); box-shadow: 0 0 0 3px rgba(31,77,58,.10); background: var(--v50); }
.st-key-modo_pesquisa_premium [data-testid="stRadioOption"] p { font-weight: 600 !important; color: var(--t1) !important; }

/* resultados */
.dsp-res-head { display:flex; justify-content:space-between; align-items:flex-start; gap: 12px; flex-wrap: wrap; }
.dsp-res-t { font: 600 1.02rem var(--sans); color: var(--v900); display:flex; align-items:center; gap:8px; }
.dsp-res-t svg { color: var(--o600); }
.dsp-res-s { font-size: .84rem; color: var(--t3); margin-top: 3px; }
.dsp-res-grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin: 14px 0 6px; }
.dsp-res-box { background: var(--a50); border: 1px solid #EFEAE0; border-radius: 10px; padding: 10px 12px; }
.dsp-res-box small { display:block; font: 600 .66rem var(--sans); letter-spacing: .12em; text-transform: uppercase; color: var(--t3); }
.dsp-res-box span { display:block; font: 600 .9rem var(--sans); color: var(--t1); margin-top: 3px; overflow-wrap:anywhere; }

/* reservas (lista de gestão) */
.dsp-rsv { display:flex; gap: 16px; align-items:flex-start; justify-content:space-between; flex-wrap: wrap; }
.dsp-rsv-main { min-width: 220px; flex: 1; }
.dsp-rsv-t { font: 600 1rem var(--sans); color: var(--v900); }
.dsp-rsv-m { display:flex; flex-wrap:wrap; gap: 6px 16px; margin-top: 6px; font-size: .84rem; color: var(--t2); }
.dsp-rsv-m span { display:inline-flex; align-items:center; gap:6px; }
.dsp-rsv-m svg { color: var(--t3); }
.dsp-rsv-id { font: 500 .72rem var(--sans); color: var(--t3); margin-top: 6px; letter-spacing: .02em; }

/* rodapé */
.dsp-foot { text-align:center; color: var(--t3); font-size: .76rem; margin-top: 36px; padding-top: 18px; border-top: 1px solid var(--linha); letter-spacing: .02em; }

/* ---------- responsividade ---------- */
@media (max-width: 1100px) { [data-testid="stMainBlockContainer"] { padding: 1.6rem 1.4rem 2.5rem; } }
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] { padding: 3.2rem .9rem 2rem; }
  .dsp-head { margin-bottom: 16px; }
  .dsp-grid, .dsp-grid-fixa { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .dsp-kpi { padding: 13px 13px 12px; min-height: 98px; }
  .dsp-kpi-valor { font-size: 1.4rem; }
  .dsp-kpi-ic { width: 28px; height: 28px; }
  .dsp-hero { padding: 24px 20px; min-height: 170px; }
  .st-key-modo_pesquisa_premium [role="radiogroup"] { grid-template-columns: 1fr; }
  .calendar-day { min-height: 30px; font-size: .78rem; }
  [data-testid="stMain"] [data-testid="stForm"] { padding: 16px !important; }
}
@media (max-width: 380px) { .dsp-grid, .dsp-grid-fixa { grid-template-columns: 1fr; } }
"""


def css_painel(foto_url=""):
    foto = f".dsp-hero {{ background-image: url('{foto_url}'); }}" if foto_url else ""
    return f"<style>{_FONTES}{_TOKENS}{_CSS_PAINEL}{foto}</style>"


def css_badges(contagens):
    """Indicadores de notificação no menu: {posição do item (1..n): número}."""
    regras = []
    for pos, n in contagens.items():
        if n:
            regras.append(
                f'[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child({int(pos)}) [data-testid="stRadioOption"]::after'
                f'{{content:"{int(n)}";margin-left:auto;min-width:22px;height:20px;padding:0 7px;border-radius:999px;'
                f'background:#C9A86A;color:#17301F;font:700 .7rem/20px var(--sans);text-align:center;}}')
    return f"<style>{''.join(regras)}</style>" if regras else ""


def css_login(foto_url):
    return f"""<style>{_FONTES}{_TOKENS}
.stApp {{ background: linear-gradient(105deg, rgba(19,38,28,.86) 0%, rgba(19,38,28,.55) 46%, rgba(19,38,28,.18) 100%),
  url('{foto_url}') center / cover no-repeat fixed !important; }}
[data-testid="stHeader"] {{ background: transparent !important; }}
[data-testid="stAppDeployButton"], [data-testid="stDecoration"] {{ display:none; }}
[data-testid="stMainBlockContainer"] {{ max-width: 460px !important; padding: clamp(56px, 12vh, 130px) 22px 60px !important; }}
.dsp-login-brand {{ text-align:center; margin-bottom: 18px; }}
.dsp-login-brand img {{ width: 200px; max-width: 70%; filter: drop-shadow(0 10px 22px rgba(0,0,0,.4)); }}
.dsp-login-eyebrow {{ text-align:center; font: 600 .7rem var(--sans); letter-spacing: .3em; text-transform: uppercase; color: #E2C58E; margin: 4px 0 8px; }}
h1 {{ font-family: var(--serif) !important; font-weight: 600 !important; font-size: 2rem !important; text-align:center; color: #fff !important;
  margin: 0 0 22px !important; padding: 0 !important; text-shadow: 0 2px 18px rgba(0,0,0,.35); }}
[data-testid="stForm"] {{ background: rgba(251,249,245,.97) !important; border: 1px solid rgba(255,255,255,.6) !important; border-radius: 20px !important;
  padding: 26px 26px 22px !important; box-shadow: 0 30px 60px -24px rgba(0,0,0,.55) !important; }}
[data-testid="stForm"] [data-testid="stWidgetLabel"] p {{ color: var(--t1) !important; font-weight: 600 !important; }}
[data-testid="stForm"] [data-baseweb="input"] {{ background:#fff !important; min-height: 48px; }}
[data-testid="stForm"] [data-baseweb="input"]:focus-within {{ box-shadow: 0 0 0 3px rgba(31,77,58,.14) !important; }}
[data-testid="stForm"] [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"]), [data-testid="stFormSubmitButton"] {{ width: 100% !important; }}
[data-testid="stFormSubmitButton"] button {{ width: 100% !important; min-height: 48px !important; border-radius: 12px !important;
  background: linear-gradient(180deg, var(--v600), var(--v700)) !important; border: 1px solid var(--v800) !important; color:#fff !important; font-weight: 700 !important; }}
[data-testid="stFormSubmitButton"] button:hover {{ background: var(--v800) !important; }}
[data-testid="stFormSubmitButton"] button p {{ color:#fff !important; }}
.dsp-login-nota {{ text-align:center; color: rgba(255,255,255,.78); font-size: .78rem; margin-top: 16px; display:flex; gap:6px; justify-content:center; align-items:center; }}
@media (max-width: 640px) {{ .stApp {{ background-attachment: scroll !important; }} }}
</style>"""


def css_cliente(foto_url):
    return f"""<style>{_FONTES}{_TOKENS}
:root {{ color-scheme: light; }}
.stApp {{ background: linear-gradient(120deg, rgba(19,38,28,.55), rgba(19,38,28,.18) 45%, rgba(19,38,28,.55)),
  url('{foto_url}') center / cover fixed !important; }}
[data-testid="stHeader"] {{ background: transparent !important; }}
[data-testid="stDecoration"], [data-testid="stSidebar"], [data-testid="stAppDeployButton"] {{ display:none !important; }}
[data-testid="stMainBlockContainer"] {{ max-width: 920px !important; margin: 56px auto !important; padding: 36px clamp(20px,4vw,48px) 40px !important;
  background: rgba(251,249,245,.985) !important; border: 1px solid rgba(255,255,255,.7); border-radius: 26px; box-shadow: 0 34px 80px -30px rgba(10,25,18,.55); }}
.client-brand {{ text-align:center; color: var(--v700); font: 700 .74rem var(--sans); letter-spacing: .3em; margin: 0 0 14px; }}
.client-brand span {{ color: var(--o600); }}
.client-head {{ text-align:center; margin-bottom: 22px; }}
.client-kicker {{ color: var(--o600); letter-spacing: .22em; font: 600 .72rem var(--sans); text-transform: uppercase; }}
.client-head h1 {{ color: var(--v900) !important; font-family: var(--serif) !important; font-size: clamp(1.9rem,4vw,2.8rem) !important; line-height: 1.15 !important;
  margin: 10px 0 !important; font-weight: 600 !important; }}
.client-head p {{ color: var(--t3); font-size: .95rem; margin: 0; }}
.booking-summary {{ display:grid; grid-template-columns: 1.2fr .65fr 1.4fr; background: var(--v50); border: 1px solid var(--v100); border-radius: 16px;
  padding: 18px 20px; margin: 18px 0 16px; gap: 14px; }}
.booking-detail {{ padding: 0 12px; border-right: 1px solid var(--v200); min-width: 0; }}
.booking-detail:last-child {{ border-right: none; }}
.booking-detail .small {{ font: 600 .68rem var(--sans); letter-spacing: .14em; color: var(--t3); margin-bottom: 6px; }}
.booking-detail .value {{ font: 700 1rem var(--sans); color: var(--v900); overflow-wrap: anywhere; }}
.client-valor {{ background: #fff; border: 1px solid var(--linha); border-radius: 16px; padding: 18px 20px; margin: 14px 0 22px; box-shadow: var(--sh-1);
  display:flex; justify-content:space-between; align-items:center; gap: 12px; flex-wrap: wrap; }}
.client-valor small {{ display:block; font: 600 .7rem var(--sans); letter-spacing: .14em; color: var(--t3); text-transform: uppercase; }}
.client-valor strong {{ font: 700 1.9rem var(--sans); color: var(--v700); letter-spacing: -.02em; }}
.client-note {{ background: var(--a50); border-left: 3px solid var(--o500); padding: 11px 15px; border-radius: 8px; font-size: .84rem; color: var(--t2); margin-bottom: 20px; }}
.client-section {{ display:flex; align-items:center; gap: 10px; color: var(--v900); font: 700 1rem var(--sans); margin: 22px 0 12px; padding-bottom: 10px;
  border-bottom: 1px solid var(--linha); }}
.client-section .gold {{ width: 8px; height: 8px; border-radius: 2px; background: var(--o500); transform: rotate(45deg); display:inline-block; font-size: 0; }}
[data-testid="stForm"] {{ border: none !important; padding: 0 !important; background: transparent !important; }}
[data-testid="stWidgetLabel"] p {{ font-weight: 600 !important; color: var(--t1) !important; }}
[data-baseweb="input"] {{ background: #fff !important; min-height: 48px; }}
[data-baseweb="input"]:focus-within {{ box-shadow: 0 0 0 3px rgba(31,77,58,.12) !important; }}
[data-testid="stNumberInput"] {{ padding: 12px 16px; background: var(--a50); border: 1px solid #EFEAE0; border-radius: 12px; margin-bottom: 10px; }}
[data-testid="stFormSubmitButton"] button {{ background: linear-gradient(180deg, var(--v600), var(--v700)) !important; color: #fff !important; border: 1px solid var(--v800) !important;
  border-radius: 13px !important; min-height: 54px !important; font-size: 1.05rem !important; font-weight: 700 !important; box-shadow: 0 12px 24px -12px rgba(31,77,58,.7); }}
[data-testid="stFormSubmitButton"] button:hover {{ background: var(--v800) !important; }}
[data-testid="stFormSubmitButton"] button p {{ color: #fff !important; }}
.client-footer {{ text-align:center; color: var(--t3); font-size: .76rem; margin-top: 22px; letter-spacing: .04em; }}
@media (max-width: 700px) {{
  .stApp {{ background-attachment: scroll !important; }}
  [data-testid="stMainBlockContainer"] {{ margin: 16px 10px 28px !important; padding: 24px 16px 26px !important; border-radius: 20px !important; }}
  .booking-summary {{ grid-template-columns: 1fr 1fr; gap: 14px 8px; padding: 16px 10px; }}
  .booking-detail {{ padding: 0 8px; }}
  .booking-detail:nth-child(2) {{ border-right: none; }}
  .booking-detail:last-child {{ grid-column: 1 / -1; border-top: 1px solid var(--v200); padding-top: 12px; }}
}}
</style>"""
