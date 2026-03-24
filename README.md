# DataPulse Analytics Pro

Dashboard profissional em Streamlit para análise de planilhas reais.

## O que essa versão faz

- recebe CSV ou Excel do usuário
- detecta automaticamente colunas como data, receita, lucro, status, categoria, canal, estado, cliente e pedido
- trata datas e valores monetários
- monta dashboard com KPIs, pizza, barras, linhas, dispersão e previsão
- mostra aba de qualidade de dados
- compara o período filtrado com o período anterior
- gera rankings e segmentação RFM
- exporta base filtrada em CSV e relatório executivo em PDF

## Como rodar

```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

## Recomendação de planilha

A planilha precisa ter pelo menos:

- uma coluna de data
- uma coluna de valor/receita

Quanto mais colunas semelhantes a `lucro`, `status`, `categoria`, `canal`, `estado`, `cliente` e `pedido`, mais completo fica o dashboard.
