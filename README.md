# prog-linear

P2 – Programação Linear: Método de Transporte com Python + PuLP.

4 fábricas abastecem 5 centros de distribuição; o modelo minimiza o custo total de transporte respeitando oferta e demanda.

## Como rodar

```bash
pip install -r requirements.txt
python transporte.py      # terminal: modelo + cenários + gráficos
streamlit run app.py      # front-end interativo (http://localhost:8501)
```

Os gráficos e CSVs são gerados em `resultados/`. O relatório técnico está em `relatorio/Relatorio_Tecnico_Metodo_de_Transporte.pdf` e o guia de uso em `relatorio/Guia_Rapido_Otimizador_de_Transporte.pdf`.

## Resultados

| Cenário | Custo mínimo | Variação |
|---|---|---|
| Original | R$ 12.900 | — |
| A – CD3 +100, Fábrica 2 +100 | R$ 13.600 | +5,43% |
| B – custos da Fábrica 2 +20% | R$ 13.300 | +3,10% |
| C – Fábrica 1 = 350, Fábrica 4 +150 | R$ 12.600 | −2,33% |
