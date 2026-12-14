"""Modelo de transporte reutilizável (usado pelo front-end app.py)."""

import pulp

FABRICAS = ["Fábrica 1", "Fábrica 2", "Fábrica 3", "Fábrica 4"]
CDS = ["CD1", "CD2", "CD3", "CD4", "CD5"]
CUSTOS = [
    [8, 6, 10, 9, 7],
    [9, 12, 13, 7, 5],
    [14, 9, 16, 5, 11],
    [6, 8, 7, 12, 10],
]
OFERTA = [500, 400, 600, 500]
DEMANDA = [300, 450, 400, 350, 500]


def resolver(custos, oferta, demanda):
    """custos: matriz m x n; oferta: lista m; demanda: lista n.
    Retorna dict com status, custo e matriz de quantidades."""
    m, n = len(oferta), len(demanda)
    modelo = pulp.LpProblem("Transporte", pulp.LpMinimize)
    x = pulp.LpVariable.dicts("x", [(i, j) for i in range(m) for j in range(n)], lowBound=0)
    modelo += pulp.lpSum(custos[i][j] * x[(i, j)] for i in range(m) for j in range(n))
    for i in range(m):
        modelo += pulp.lpSum(x[(i, j)] for j in range(n)) <= oferta[i]
    for j in range(n):
        modelo += pulp.lpSum(x[(i, j)] for i in range(m)) >= demanda[j]
    modelo.solve(pulp.PULP_CBC_CMD(msg=False))
    status = pulp.LpStatus[modelo.status]
    qtd = [[(x[(i, j)].varValue or 0) for j in range(n)] for i in range(m)]
    custo = pulp.value(modelo.objective) if status == "Optimal" else None
    return {"status": status, "custo": custo, "qtd": qtd}
