"""
P2 - Programação Linear e suas aplicações
Trabalho prático: Método de Transporte com Python + PuLP

Problema: 4 fábricas abastecem 5 centros de distribuição (CDs).
Objetivo: minimizar o custo total de transporte respeitando oferta e demanda.
"""

import os

import pulp
import pandas as pd
import matplotlib

matplotlib.use("Agg")  # gera os gráficos em arquivo (funciona sem janela)
import matplotlib.pyplot as plt

PASTA_SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados")
os.makedirs(PASTA_SAIDA, exist_ok=True)

# =============================================================================
# 1. Dados do problema
# =============================================================================
fabricas = ["Fabrica1", "Fabrica2", "Fabrica3", "Fabrica4"]
cds = ["CD1", "CD2", "CD3", "CD4", "CD5"]

# Matriz de custos (R$ por unidade): linhas = fábricas, colunas = CDs
matriz_custos = [
    [8, 6, 10, 9, 7],     # Fábrica 1
    [9, 12, 13, 7, 5],    # Fábrica 2
    [14, 9, 16, 5, 11],   # Fábrica 3
    [6, 8, 7, 12, 10],    # Fábrica 4
]
# Converte a matriz em dicionário {(fabrica, cd): custo} usando laços
custos = {(f, c): matriz_custos[i][j] for i, f in enumerate(fabricas) for j, c in enumerate(cds)}

oferta = {"Fabrica1": 500, "Fabrica2": 400, "Fabrica3": 600, "Fabrica4": 500}
demanda = {"CD1": 300, "CD2": 450, "CD3": 400, "CD4": 350, "CD5": 500}


def resolver_transporte(custos, oferta, demanda, nome="Transporte", verbose=True):
    """Monta e resolve o modelo de transporte. Retorna (status, custo, quantidades)."""
    origens = list(oferta.keys())
    destinos = list(demanda.keys())

    # =========================================================================
    # 2. Criar o modelo de minimização
    # =========================================================================
    modelo = pulp.LpProblem(nome.replace(" ", "_"), pulp.LpMinimize)

    # =========================================================================
    # 3. Criar as variáveis de decisão
    #    x[(i, j)] = quantidade enviada da fábrica i para o CD j
    #    LpVariable.dicts cria automaticamente uma variável para cada rota,
    #    com limite inferior 0 (não negatividade).
    # =========================================================================
    rotas = [(i, j) for i in origens for j in destinos]
    x = pulp.LpVariable.dicts("x", rotas, lowBound=0, cat="Continuous")

    # =========================================================================
    # 4. Construir a função objetivo: Min Z = soma(c_ij * x_ij)
    #    pulp.lpSum soma todos os termos gerados pelo laço.
    # =========================================================================
    modelo += pulp.lpSum(custos[(i, j)] * x[(i, j)] for i in origens for j in destinos), "Custo_Total"

    # =========================================================================
    # 5. Restrições de oferta: o que sai de cada fábrica <= sua capacidade
    # =========================================================================
    for i in origens:
        modelo += pulp.lpSum(x[(i, j)] for j in destinos) <= oferta[i], f"Oferta_{i}"

    # =========================================================================
    # 6. Restrições de demanda: o que chega a cada CD >= sua demanda
    # =========================================================================
    for j in destinos:
        modelo += pulp.lpSum(x[(i, j)] for i in origens) >= demanda[j], f"Demanda_{j}"

    # =========================================================================
    # 7. Resolver o modelo (solver CBC, incluso no PuLP)
    # =========================================================================
    modelo.solve(pulp.PULP_CBC_CMD(msg=False))
    status = pulp.LpStatus[modelo.status]

    quantidades = {(i, j): x[(i, j)].varValue or 0 for i in origens for j in destinos}
    # =========================================================================
    # 9. Calcular o custo mínimo
    # =========================================================================
    custo_total = pulp.value(modelo.objective)

    if verbose:
        # =====================================================================
        # 8. Apresentar os resultados
        # =====================================================================
        print(f"\n{'=' * 60}\n{nome}\n{'=' * 60}")
        print(f"Status da solução: {status}")
        print("\nQuantidades transportadas:")
        for (i, j), q in quantidades.items():
            marca = "" if q > 0 else "   (rota não utilizada)"
            print(f"  {i} -> {j}: {q:>6.0f} un  x R$ {custos[(i, j)]:>5.2f}{marca}")
        print(f"\nCusto mínimo total: R$ {custo_total:,.2f}")

    return status, custo_total, quantidades


def tabela_resultados(quantidades, custos):
    """Matriz fábrica x CD com as quantidades e tabela de custo por rota."""
    df = pd.DataFrame(
        [{"Fabrica": i, "CD": j, "Quantidade": q, "Custo_unit": custos[(i, j)], "Custo_rota": q * custos[(i, j)]}
         for (i, j), q in quantidades.items()]
    )
    matriz = df.pivot(index="Fabrica", columns="CD", values="Quantidade")
    matriz["Total enviado"] = matriz.sum(axis=1)
    return df, matriz


def verificar(quantidades, oferta, demanda):
    """Confere se todas as demandas foram atendidas e as capacidades respeitadas."""
    enviado = {i: sum(q for (o, _), q in quantidades.items() if o == i) for i in oferta}
    recebido = {j: sum(q for (_, d), q in quantidades.items() if d == j) for j in demanda}
    demandas_ok = all(abs(recebido[j] - demanda[j]) < 1e-6 for j in demanda)
    capacidades_ok = all(enviado[i] <= oferta[i] + 1e-6 for i in oferta)
    return enviado, recebido, demandas_ok, capacidades_ok


# =============================================================================
# CENÁRIO ORIGINAL
# =============================================================================
status, custo_original, q_original = resolver_transporte(custos, oferta, demanda, "Cenario Original")
df_orig, matriz_orig = tabela_resultados(q_original, custos)

print("\nMatriz de distribuição (unidades):")
print(matriz_orig.to_string())

# ---- Etapa 4: análise dos resultados ----
enviado, recebido, demandas_ok, capacidades_ok = verificar(q_original, oferta, demanda)
usadas = df_orig[df_orig["Quantidade"] > 0]
nao_usadas = df_orig[df_orig["Quantidade"] == 0]
maior = max(enviado, key=enviado.get)

print("\n--- Análise dos resultados ---")
print(f"1. Custo mínimo: R$ {custo_original:,.2f}")
print(f"3. Rotas utilizadas ({len(usadas)}): " + ", ".join(f"{r.Fabrica}->{r.CD}" for r in usadas.itertuples()))
print(f"4. Rotas não utilizadas ({len(nao_usadas)}): " + ", ".join(f"{r.Fabrica}->{r.CD}" for r in nao_usadas.itertuples()))
print(f"5. Todas as demandas atendidas? {'Sim' if demandas_ok else 'Não'}  {recebido}")
print(f"6. Capacidades respeitadas? {'Sim' if capacidades_ok else 'Não'}  {enviado}")
print(f"7. Fábrica com maior volume: {maior} ({enviado[maior]:.0f} un)")

print("\nCusto por rota utilizada:")
print(usadas[["Fabrica", "CD", "Quantidade", "Custo_unit", "Custo_rota"]].to_string(index=False))

# =============================================================================
# 10. Gerar tabelas e gráficos
# =============================================================================
df_orig.to_csv(os.path.join(PASTA_SAIDA, "rotas_cenario_original.csv"), index=False)

# Gráfico 1: quantidade transportada por fábrica
fig, ax = plt.subplots(figsize=(8, 5))
barras = ax.bar(list(enviado.keys()), list(enviado.values()), color="#2b6cb0")
ax.bar_label(barras, fmt="%.0f")
ax.set_title("Quantidade transportada por fábrica (cenário original)")
ax.set_ylabel("Unidades")
fig.tight_layout()
fig.savefig(os.path.join(PASTA_SAIDA, "grafico_qtd_por_fabrica.png"), dpi=120)
plt.close(fig)

# Gráfico 2: custo de transporte por rota utilizada
fig, ax = plt.subplots(figsize=(9, 5))
rotulos = [f"{r.Fabrica[-1]}→{r.CD}" for r in usadas.itertuples()]
barras = ax.barh(rotulos, usadas["Custo_rota"], color="#dd6b20")
ax.bar_label(barras, fmt="R$ %.0f")
ax.set_title("Custo de transporte por rota utilizada (F = Fábrica)")
ax.set_xlabel("Custo (R$)")
ax.invert_yaxis()
fig.tight_layout()
fig.savefig(os.path.join(PASTA_SAIDA, "grafico_custo_por_rota.png"), dpi=120)
plt.close(fig)

# =============================================================================
# 11. Analisar os cenários alternativos
# =============================================================================
print(f"\n{'#' * 60}\nETAPA 5 - ANÁLISE DE CENÁRIOS\n{'#' * 60}")


def melhor_ajuste_oferta(custos, oferta_base, demanda, delta, excluir=()):
    """Testa somar `delta` à oferta de cada fábrica e devolve a opção mais barata.
    Usado para justificar a escolha da fábrica nos cenários A e C."""
    print(f"\nTestando +{delta} un em cada fábrica:")
    opcoes = {}
    for f in oferta_base:
        if f in excluir:
            continue
        nova = dict(oferta_base)
        nova[f] += delta
        _, c, _ = resolver_transporte(custos, nova, demanda, verbose=False)
        opcoes[f] = c
        print(f"  +{delta} na {f}: custo R$ {c:,.2f}")
    escolhida = min(opcoes, key=opcoes.get)
    return escolhida, opcoes


# ---- Cenário A: demanda do CD3 +100 ----
demanda_A = dict(demanda)
demanda_A["CD3"] += 100
fab_A, opcoes_A = melhor_ajuste_oferta(custos, oferta, demanda_A, 100)
oferta_A = dict(oferta)
oferta_A[fab_A] += 100
print(f"Escolha: {fab_A} (menor custo total resultante)")
_, custo_A, q_A = resolver_transporte(custos, oferta_A, demanda_A, f"Cenario A - CD3 +100, {fab_A} +100")

# ---- Cenário B: custos da Fábrica 2 +20% ----
custos_B = {(i, j): c * 1.2 if i == "Fabrica2" else c for (i, j), c in custos.items()}
_, custo_B, q_B = resolver_transporte(custos_B, oferta, demanda, "Cenario B - Custos da Fabrica2 +20%")

# ---- Cenário C: Fábrica 1 de 500 para 350, +150 em outra fábrica ----
oferta_C_base = dict(oferta)
oferta_C_base["Fabrica1"] = 350
fab_C, opcoes_C = melhor_ajuste_oferta(custos, oferta_C_base, demanda, 150, excluir=("Fabrica1",))
oferta_C = dict(oferta_C_base)
oferta_C[fab_C] += 150
print(f"Escolha: {fab_C} (menor custo total resultante)")
_, custo_C, q_C = resolver_transporte(custos, oferta_C, demanda, f"Cenario C - Fabrica1=350, {fab_C} +150")

# ---- Comparação dos cenários ----
comparacao = pd.DataFrame({
    "Cenario": ["Original", f"A (CD3+100, {fab_A}+100)", "B (Fabrica2 custos +20%)", f"C (F1=350, {fab_C}+150)"],
    "Custo_minimo": [custo_original, custo_A, custo_B, custo_C],
})
comparacao["Variacao_R$"] = comparacao["Custo_minimo"] - custo_original
comparacao["Variacao_%"] = comparacao["Variacao_R$"] / custo_original * 100
print("\nComparação dos cenários:")
print(comparacao.to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
comparacao.to_csv(os.path.join(PASTA_SAIDA, "comparacao_cenarios.csv"), index=False)

# Matrizes de distribuição de cada cenário
for nome_c, q_c, c_c in [("A", q_A, custos), ("B", q_B, custos_B), ("C", q_C, custos)]:
    _, m = tabela_resultados(q_c, c_c)
    print(f"\nDistribuição - Cenário {nome_c}:")
    print(m.to_string())
    m.to_csv(os.path.join(PASTA_SAIDA, f"matriz_cenario_{nome_c}.csv"))

# Gráfico 3: comparação do custo mínimo entre cenários
fig, ax = plt.subplots(figsize=(9, 5))
barras = ax.bar(["Original", "A", "B", "C"], comparacao["Custo_minimo"],
                color=["#4a5568", "#2b6cb0", "#c53030", "#2f855a"])
ax.bar_label(barras, fmt="R$ %.0f")
ax.set_title("Custo mínimo de transporte por cenário")
ax.set_ylabel("Custo (R$)")
fig.tight_layout()
fig.savefig(os.path.join(PASTA_SAIDA, "grafico_comparacao_cenarios.png"), dpi=120)
plt.close(fig)

print(f"\nGráficos e tabelas salvos em: {PASTA_SAIDA}")
