"""Front-end interativo do Método de Transporte.  Rode com:  streamlit run app.py"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modelo import CDS, CUSTOS, DEMANDA, FABRICAS, OFERTA, resolver

st.set_page_config(page_title="Otimizador de Transporte", page_icon="🚚", layout="wide")

AZUL, LARANJA, VERDE, VERMELHO, CINZA = "#2563eb", "#ea580c", "#16a34a", "#dc2626", "#64748b"

st.markdown(
    """
<style>
#MainMenu, footer {visibility: hidden;}
.block-container {padding-top: 2rem; max-width: 1280px;}
.kpi {background: #fff; border: 1px solid #e2e8f0; border-radius: 14px; padding: 18px 20px;
      box-shadow: 0 1px 2px rgba(15,23,42,.04); min-height: 128px;}
.kpi .lbl {font-size: .72rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: #64748b; text-transform: uppercase; letter-spacing: .04em;}
.kpi .val {font-size: 1.75rem; font-weight: 700; color: #0f172a; margin-top: 4px;}
.kpi .sub {font-size: .85rem; margin-top: 2px;}
.hero h1 {margin-bottom: 0;}
.hero p {color: #475569; margin-top: 4px;}
</style>
""",
    unsafe_allow_html=True,
)


def brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def kpi(col, label, valor, sub="", cor=CINZA):
    col.markdown(
        f'<div class="kpi"><div class="lbl">{label}</div><div class="val">{valor}</div>'
        f'<div class="sub" style="color:{cor}">{sub}</div></div>',
        unsafe_allow_html=True,
    )


def grafico_fluxo(qtd, fabricas, cds):
    """Sankey: fábricas → CDs, espessura = unidades."""
    src, dst, val, lbl = [], [], [], []
    for i in range(len(fabricas)):
        for j in range(len(cds)):
            if qtd[i][j] > 0:
                src.append(i); dst.append(len(fabricas) + j); val.append(qtd[i][j])
                lbl.append(f"{fabricas[i]} → {cds[j]}: {qtd[i][j]:.0f} un")
    fig = go.Figure(go.Sankey(
        node=dict(label=fabricas + cds, pad=22, thickness=18,
                  color=[AZUL] * len(fabricas) + [LARANJA] * len(cds)),
        link=dict(source=src, target=dst, value=val, customdata=lbl,
                  hovertemplate="%{customdata}<extra></extra>", color="rgba(37,99,235,.25)"),
    ))
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), font=dict(size=13))
    return fig


def mostrar_solucao(custos, oferta, demanda, fabricas=FABRICAS, cds=CDS, base=None):
    r = resolver(custos, oferta, demanda)
    if r["status"] != "Optimal":
        st.error(f"O solver não encontrou solução ótima (status: **{r['status']}**). "
                 "Verifique se a oferta total cobre a demanda total.")
        return None
    qtd = r["qtd"]
    enviado = [sum(l) for l in qtd]
    rotas = sum(1 for l in qtd for q in l if q > 0)

    c1, c2, c3, c4 = st.columns(4)
    if base is None:
        kpi(c1, "Custo mínimo total", brl(r["custo"]), "Status: Optimal ✓", VERDE)
    else:
        d = r["custo"] - base
        kpi(c1, "Custo mínimo total", brl(r["custo"]),
            f"{'▲' if d > 0 else '▼' if d < 0 else '='} {brl(abs(d))} vs. original ({d / base * 100:+.2f}%)",
            VERMELHO if d > 0 else VERDE if d < 0 else CINZA)
    kpi(c2, "Unidades enviadas", f"{sum(enviado):,.0f}".replace(",", "."), f"{len(cds)} CDs atendidos")
    kpi(c3, "Rotas utilizadas", f"{rotas} de {len(fabricas) * len(cds)}",
        f"{len(fabricas) * len(cds) - rotas} rotas sem uso")
    kpi(c4, "Custo médio / unidade", brl(r["custo"] / max(sum(enviado), 1)),
        f"Maior volume: {fabricas[enviado.index(max(enviado))]}")

    st.write("")
    a, b = st.columns([1.15, 1])
    with a:
        st.markdown("##### Fluxo de distribuição")
        st.plotly_chart(grafico_fluxo(qtd, fabricas, cds), width="stretch", config={"displayModeBar": False})
    with b:
        st.markdown("##### Quantidade enviada por fábrica")
        fig = go.Figure(go.Bar(x=fabricas, y=enviado, name="Enviado", marker_color=AZUL, text=[f"{v:.0f}" for v in enviado],
                               textposition="outside",
                               hovertemplate="%{x}: %{y:.0f} un<extra></extra>"))
        fig.add_scatter(x=fabricas, y=oferta, mode="markers", name="Capacidade",
                        marker=dict(symbol="line-ew", size=40, line=dict(width=3, color=VERMELHO)),
                        hovertemplate="Capacidade: %{y}<extra></extra>")
        fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), showlegend=True,
                          legend=dict(orientation="h", y=1.08), yaxis_title="Unidades",
                          plot_bgcolor="white", yaxis=dict(gridcolor="#eef2f7"))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    st.markdown("##### Matriz de distribuição (unidades)")
    df = pd.DataFrame(qtd, index=fabricas, columns=cds)
    df["Total enviado"] = df.sum(axis=1)
    df["Capacidade"] = oferta
    df.loc["Total recebido"] = list(df[cds].sum()) + [df["Total enviado"].sum(), sum(oferta)]
    df.loc["Demanda"] = list(demanda) + [sum(demanda), float("nan")]
    st.dataframe(df.style.format("{:.0f}", na_rep="—").background_gradient(
        cmap="Blues", subset=pd.IndexSlice[fabricas, cds]), width="stretch")

    st.markdown("##### Custo por rota utilizada")
    linhas = [{"Rota": f"{fabricas[i]} → {cds[j]}", "Quantidade": qtd[i][j], "Custo unitário": custos[i][j],
               "Custo da rota": qtd[i][j] * custos[i][j]}
              for i in range(len(fabricas)) for j in range(len(cds)) if qtd[i][j] > 0]
    rt = pd.DataFrame(linhas).sort_values("Custo da rota", ascending=False)
    rt["% do total"] = rt["Custo da rota"] / r["custo"] * 100
    st.dataframe(rt.style.format({"Quantidade": "{:.0f}", "Custo unitário": brl, "Custo da rota": brl,
                                  "% do total": "{:.1f}%"}).bar(subset=["Custo da rota"], color="#fed7aa"),
                 width="stretch", hide_index=True)

    ok_dem = all(abs(sum(qtd[i][j] for i in range(len(fabricas))) - demanda[j]) < 1e-6 for j in range(len(cds)))
    ok_cap = all(enviado[i] <= oferta[i] + 1e-6 for i in range(len(fabricas)))
    st.caption(f"{'✅' if ok_dem else '❌'} Todas as demandas atendidas  ·  "
               f"{'✅' if ok_cap else '❌'} Todas as capacidades respeitadas")
    return r


# ---------------------------------------------------------------- Cabeçalho
st.markdown('<div class="hero"><h1>🚚 Otimizador de Transporte</h1>'
            '<p>Programação Linear · Método de Transporte · Python + PuLP. '
            'Minimiza o custo de enviar produtos de 4 fábricas para 5 centros de distribuição.</p></div>',
            unsafe_allow_html=True)

custo_base = resolver(CUSTOS, OFERTA, DEMANDA)["custo"]
aba1, aba2, aba3 = st.tabs(["🧮  Simulador", "📊  Cenários da Etapa 5", "📐  Modelo matemático"])

# ---------------------------------------------------------------- Simulador
with aba1:
    st.markdown("Edite qualquer valor das tabelas: o modelo é resolvido de novo na hora.")
    if st.button("↺ Restaurar dados originais"):
        for k in ("ed_custos", "ed_oferta", "ed_demanda"):
            st.session_state.pop(k, None)
        st.rerun()

    e1, e2 = st.columns([3, 1])
    with e1:
        st.markdown("**Custos de transporte (R$/unidade)**")
        ed_c = st.data_editor(pd.DataFrame(CUSTOS, index=FABRICAS, columns=CDS), key="ed_custos",
                              width="stretch",
                              column_config={c: st.column_config.NumberColumn(min_value=0, step=0.5, format="R$ %.2f")
                                             for c in CDS})
        st.markdown("**Demanda dos CDs (unidades)**")
        ed_d = st.data_editor(pd.DataFrame([DEMANDA], index=["Demanda"], columns=CDS), key="ed_demanda",
                              width="stretch",
                              column_config={c: st.column_config.NumberColumn(min_value=0, step=10) for c in CDS})
    with e2:
        st.markdown("**Oferta das fábricas**")
        ed_o = st.data_editor(pd.DataFrame({"Capacidade": OFERTA}, index=FABRICAS), key="ed_oferta",
                              width="stretch",
                              column_config={"Capacidade": st.column_config.NumberColumn(min_value=0, step=10)})

    custos = ed_c.fillna(0).values.tolist()
    oferta = ed_o["Capacidade"].fillna(0).tolist()
    demanda = ed_d.iloc[0].fillna(0).tolist()
    to, td = sum(oferta), sum(demanda)

    if to == td:
        st.success(f"Problema **balanceado**: oferta = demanda = {to:,.0f} unidades.".replace(",", "."))
    elif to > td:
        st.info(f"Oferta ({to:,.0f}) maior que a demanda ({td:,.0f}): sobram {to - td:,.0f} unidades "
                "nas fábricas. O modelo continua viável.".replace(",", "."))
    else:
        st.warning(f"Oferta ({to:,.0f}) menor que a demanda ({td:,.0f}): faltam {td - to:,.0f} unidades. "
                   "Não há solução viável; aumente a oferta.".replace(",", "."))

    st.divider()
    mostrar_solucao(custos, oferta, demanda, base=None if (custos, oferta, demanda) == (CUSTOS, OFERTA, DEMANDA)
                    else custo_base)

# ---------------------------------------------------------------- Cenários
with aba2:
    cenarios = {}
    dA = DEMANDA.copy(); dA[2] += 100
    oA = OFERTA.copy(); oA[1] += 100
    cB = [[round(c * 1.2, 2) for c in l] if i == 1 else l for i, l in enumerate(CUSTOS)]
    oC = OFERTA.copy(); oC[0] = 350; oC[3] += 150
    defs = {
        "Original": (CUSTOS, OFERTA, DEMANDA, "Dados do enunciado."),
        "A · Demanda do CD3 +100": (CUSTOS, oA, dA,
            "CD3 passa de 400 para 500. Para manter o balanceamento, a **Fábrica 2** recebe +100 de oferta: "
            "testando as 4 fábricas, F2 e F4 empatam no menor custo (R$ 13.600). Com isso a F4 passa a "
            "dedicar toda a sua capacidade ao CD3 (rota de R$ 7) e a F2 absorve o CD5 inteiro (R$ 5)."),
        "B · Custos da Fábrica 2 +20%": (cB, OFERTA, DEMANDA,
            "Todos os custos da F2 sobem 20%. A distribuição **não muda**: F2 → CD5 (agora R$ 6) continua sendo "
            "a melhor opção para o CD5. Só o custo cresce: 400 un × R$ 1 = +R$ 400."),
        "C · Fábrica 1 reduzida para 350": (CUSTOS, oC, DEMANDA,
            "A F1 perde 150 unidades e a **Fábrica 4** compensa (+150). Foi a opção mais barata entre as 3 "
            "possíveis: a F4 abastece o CD1 a R$ 6/un no lugar da F1 (R$ 8/un), e o custo **cai** R$ 300."),
    }
    for nome, (c, o, d, _) in defs.items():
        cenarios[nome] = resolver(c, o, d)["custo"]

    st.markdown("##### Comparação do custo mínimo")
    cores = [CINZA] + [VERMELHO if v > custo_base else VERDE for v in list(cenarios.values())[1:]]
    fig = go.Figure(go.Bar(x=list(cenarios), y=list(cenarios.values()), marker_color=cores,
                           text=[brl(v) for v in cenarios.values()], textposition="outside",
                           hovertemplate="%{x}<br>%{text}<extra></extra>"))
    fig.add_hline(y=custo_base, line_dash="dot", line_color=CINZA, annotation_text="Original")
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10), plot_bgcolor="white",
                      yaxis=dict(gridcolor="#eef2f7", range=[11000, 14500], title="R$"))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    tab = pd.DataFrame({"Cenário": list(cenarios), "Custo mínimo": list(cenarios.values())})
    tab["Variação (R$)"] = tab["Custo mínimo"] - custo_base
    tab["Variação (%)"] = tab["Variação (R$)"] / custo_base * 100
    st.dataframe(tab.style.format({"Custo mínimo": brl, "Variação (R$)": lambda v: f"{'+' if v > 0 else ''}{brl(v)}",
                                   "Variação (%)": "{:+.2f}%"}), width="stretch", hide_index=True)

    st.divider()
    escolha = st.radio("Detalhar cenário", list(defs)[1:], horizontal=True)
    c, o, d, txt = defs[escolha]
    st.info(txt)
    mostrar_solucao(c, o, d, base=custo_base)

# ---------------------------------------------------------------- Modelo
with aba3:
    st.markdown("##### Variáveis de decisão")
    st.latex(r"x_{ij} = \text{unidades enviadas da Fábrica } i \text{ ao CD } j,\quad i=1..4,\; j=1..5")
    st.markdown("##### Função objetivo")
    st.latex(r"\min Z = \sum_{i=1}^{4}\sum_{j=1}^{5} c_{ij}\,x_{ij}")
    st.markdown("##### Restrições de oferta (uma por fábrica)")
    st.latex(r"\sum_{j=1}^{5} x_{ij} \le O_i \qquad i = 1,\dots,4")
    st.markdown("##### Restrições de demanda (uma por CD)")
    st.latex(r"\sum_{i=1}^{4} x_{ij} \ge D_j \qquad j = 1,\dots,5")
    st.markdown("##### Não negatividade")
    st.latex(r"x_{ij} \ge 0")
    st.markdown("##### Como isso vira código (PuLP)")
    st.code('''x = pulp.LpVariable.dicts("x", rotas, lowBound=0)        # 20 variáveis criadas de uma vez
modelo += pulp.lpSum(custos[i, j] * x[i, j] for i, j in rotas)  # função objetivo
for i in fabricas:                                          # 4 restrições de oferta
    modelo += pulp.lpSum(x[i, j] for j in cds) <= oferta[i]
for j in cds:                                               # 5 restrições de demanda
    modelo += pulp.lpSum(x[i, j] for i in fabricas) >= demanda[j]
modelo.solve()''', language="python")
