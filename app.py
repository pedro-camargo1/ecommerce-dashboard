import os
import sys
from datetime import timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(__file__))

from utils.metrics import (
    by_dimension,
    compare_periods,
    export_pdf_bytes,
    filter_data,
    forecast_revenue,
    generate_insights,
    kpis,
    load_uploaded_file,
    monthly_series,
    prepare_dataset,
    rfm_segmentation,
    status_summary,
)

PALETTE = ["#6366f1", "#0ea5e9", "#10b981", "#f59e0b", "#f43f5e", "#8b5cf6", "#14b8a6", "#64748b"]

st.set_page_config(page_title="DataPulse Analytics Pro", page_icon="📊", layout="wide", initial_sidebar_state="expanded")

st.markdown(
    """
<style>
.stApp { background: #0b1020; color: #e5e7eb; }
[data-testid="stSidebar"] { background: #111827; }
[data-testid="metric-container"] {
    background: linear-gradient(135deg, #111827, #172036);
    border: 1px solid #22304a;
    border-radius: 16px;
    padding: 14px 16px;
}
.small-note { color: #94a3b8; font-size: 0.9rem; }
.block-card {
    background: linear-gradient(135deg, #101827, #172033);
    border: 1px solid #23314d;
    border-radius: 18px;
    padding: 14px 18px;
    margin-bottom: 10px;
}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def read_user_file(uploaded_file):
    raw = load_uploaded_file(uploaded_file)
    return prepare_dataset(raw)


st.title("📊 DataPulse Analytics Pro")
st.caption("Envie sua planilha e o dashboard identifica automaticamente as colunas, trata os dados e monta a análise profissional.")

with st.sidebar:
    st.header("📁 Entrada")
    uploaded_file = st.file_uploader("Envie um CSV ou Excel", type=["csv", "xlsx", "xls"])
    st.markdown("<div class='small-note'>Obrigatório: uma coluna de data e uma de valor/receita. O restante pode ser detectado automaticamente.</div>", unsafe_allow_html=True)

if uploaded_file is None:
    st.info("Envie sua planilha no menu lateral para iniciar a análise.")
    st.stop()

try:
    result = read_user_file(uploaded_file)
except Exception as e:
    st.error(f"Não consegui preparar a planilha automaticamente: {e}")
    st.stop()

df = result.df
quality = result.quality
mapping = result.mapping
confidence = result.confidence

date_min = pd.to_datetime(quality["date_min"])
date_max = pd.to_datetime(quality["date_max"])

with st.sidebar:
    st.header("🎛️ Filtros")
    start_date = st.date_input(
        "Data inicial",
        value=date_min.date(),
        min_value=date_min.date(),
        max_value=date_max.date(),
    )
    end_date = st.date_input(
        "Data final",
        value=date_max.date(),
        min_value=date_min.date(),
        max_value=date_max.date(),
    )
    categories = st.multiselect(
        "Categoria",
        sorted(df["category"].dropna().astype(str).unique().tolist()) if "category" in df.columns else []
    )
    channels = st.multiselect(
        "Canal",
        sorted(df["channel"].dropna().astype(str).unique().tolist()) if "channel" in df.columns else []
    )
    states = st.multiselect(
        "Estado/UF",
        sorted(df["state"].dropna().astype(str).unique().tolist()) if "state" in df.columns else []
    )
    statuses = st.multiselect(
        "Status",
        sorted(df["status"].dropna().astype(str).unique().tolist()) if "status" in df.columns else []
    )

filtered = filter_data(df, pd.to_datetime(start_date), pd.to_datetime(end_date), categories, channels, states, statuses)
if filtered.empty:
    st.warning("Nenhum registro encontrado com os filtros atuais.")
    st.stop()

metric = kpis(filtered)
monthly = monthly_series(filtered)
status_df = status_summary(filtered)
category_df = by_dimension(filtered, "category")
channel_df = by_dimension(filtered, "channel")
state_df = by_dimension(filtered, "state")
payment_df = by_dimension(filtered, "payment_method")
product_df = by_dimension(filtered, "product")
rfm = rfm_segmentation(filtered)
insights = generate_insights(filtered)
forecast_df = forecast_revenue(monthly, periods=3)

period_days = max((pd.to_datetime(end_date) - pd.to_datetime(start_date)).days, 1)
prev_end = pd.to_datetime(start_date) - timedelta(days=1)
prev_start = prev_end - timedelta(days=period_days)
comparison_df = compare_periods(df, pd.to_datetime(start_date), pd.to_datetime(end_date), prev_start, prev_end)
pdf_bytes = export_pdf_bytes(filtered, quality, comparison_df)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Receita", f"R$ {metric['total_revenue']:,.2f}")
c2.metric("Lucro", f"R$ {metric['total_profit']:,.2f}")
c3.metric("Pedidos", f"{metric['total_orders']:,}")
c4.metric("Ticket médio", f"R$ {metric['avg_ticket']:,.2f}")

c5, c6, c7, c8 = st.columns(4)
c5.metric("Clientes", f"{metric['unique_customers']:,}")
c6.metric("Margem", f"{metric['margin_pct']:.1f}%")
c7.metric("Cancelamento", f"{metric['cancellation_rate']:.1f}%")
c8.metric("Linhas válidas", f"{quality['clean_rows']:,}")

st.markdown(f"<div class='block-card'><b>Arquivo:</b> {uploaded_file.name} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Período da base:</b> {quality['date_min'].date()} até {quality['date_max'].date()}</div>", unsafe_allow_html=True)


tab1, tab2, tab3, tab4, tab5 = st.tabs(["Visão geral", "Qualidade de dados", "Comparação", "Rankings", "Exportação"])

with tab1:
    left, right = st.columns([1.4, 1])
    with left:
        fig_line = px.line(monthly, x="month", y=["revenue", "profit"], markers=True, title="Receita e lucro por mês", color_discrete_sequence=PALETTE)
        fig_line.update_layout(height=420)
        st.plotly_chart(fig_line, use_container_width=True)
    with right:
        fig_pie = px.pie(status_df, names="status", values="count", hole=0.55, title="Distribuição por status", color_discrete_sequence=PALETTE)
        fig_pie.update_layout(height=420)
        st.plotly_chart(fig_pie, use_container_width=True)

    left, right = st.columns(2)
    with left:
        fig_cat = px.bar(category_df.head(10), x="category", y="revenue", title="Top categorias por receita", color="category", color_discrete_sequence=PALETTE)
        fig_cat.update_layout(showlegend=False, height=420)
        st.plotly_chart(fig_cat, use_container_width=True)
    with right:
        fig_channel = px.bar(channel_df.head(10), x="channel", y="orders", title="Pedidos por canal", color="channel", color_discrete_sequence=PALETTE)
        fig_channel.update_layout(showlegend=False, height=420)
        st.plotly_chart(fig_channel, use_container_width=True)

    left, right = st.columns(2)
    with left:
        fig_state = px.bar(state_df.head(10), x="state", y="revenue", title="Receita por estado/UF", color="state", color_discrete_sequence=PALETTE)
        fig_state.update_layout(showlegend=False, height=380)
        st.plotly_chart(fig_state, use_container_width=True)
    with right:
        fig_scatter = px.scatter(category_df.head(15), x="orders", y="avg_ticket", size="revenue", hover_name="category", title="Mix: pedidos x ticket médio", color="category", color_discrete_sequence=PALETTE)
        fig_scatter.update_layout(showlegend=False, height=380)
        st.plotly_chart(fig_scatter, use_container_width=True)

    st.subheader("🔮 Previsão de receita")
    if forecast_df.empty:
        st.info("São necessários pelo menos 4 meses válidos para gerar a previsão automática.")
    else:
        fig_fc = px.line(forecast_df, x="month", y="revenue", color="type", markers=True, color_discrete_sequence=PALETTE)
        if len(monthly) > 0:
            split_month = monthly["month"].iloc[-1]
            fig_fc.add_vline(x=str(split_month), line_dash="dot", line_color="#94a3b8")
            fig_fc.add_annotation(x=str(split_month), y=1, yref="paper", text="Início da previsão", showarrow=False, font=dict(color="#94a3b8"), yanchor="bottom")
        fig_fc.update_layout(height=420)
        st.plotly_chart(fig_fc, use_container_width=True)

    st.subheader("💡 Insights automáticos")
    for text in insights:
        st.markdown(f"- {text}")

with tab2:
    a, b, c, d = st.columns(4)
    a.metric("Linhas brutas", f"{quality['raw_rows']:,}")
    b.metric("Linhas válidas", f"{quality['clean_rows']:,}")
    c.metric("Linhas removidas", f"{quality['removed_rows']:,}")
    d.metric("Pedidos duplicados", f"{quality['duplicate_orders']:,}")

    a, b, c = st.columns(3)
    a.metric("Datas inválidas", f"{quality['invalid_date']:,}")
    b.metric("Receitas inválidas", f"{quality['invalid_revenue']:,}")
    c.metric("Receitas negativas", f"{quality['negative_revenue']:,}")

    left, right = st.columns(2)
    with left:
        st.subheader("Campos identificados automaticamente")
        map_df = pd.DataFrame([
            {"campo": k, "coluna": v, "confianca": confidence.get(k, 0)} for k, v in mapping.items()
        ]).sort_values(["confianca", "campo"], ascending=[False, True])
        st.dataframe(map_df, use_container_width=True, hide_index=True)
    with right:
        st.subheader("Top colunas com valores ausentes")
        st.dataframe(quality["top_missing"], use_container_width=True, hide_index=True)

    st.subheader("Prévia da base tratada")
    st.dataframe(filtered.head(200), use_container_width=True)

with tab3:
    st.markdown("Comparação automática entre o período filtrado e o período imediatamente anterior de mesma duração.")
    st.dataframe(comparison_df, use_container_width=True, hide_index=True)
    fig_cmp = px.bar(comparison_df, x="indicador", y="variacao_pct", color="indicador", title="Variação percentual vs período anterior", color_discrete_sequence=PALETTE)
    fig_cmp.update_layout(showlegend=False, height=420)
    st.plotly_chart(fig_cmp, use_container_width=True)

with tab4:
    left, right = st.columns(2)
    with left:
        st.subheader("Ranking por categoria")
        st.dataframe(category_df.head(20), use_container_width=True, hide_index=True)
        st.subheader("Ranking por produto")
        st.dataframe(product_df.head(20), use_container_width=True, hide_index=True)
    with right:
        st.subheader("Ranking por canal")
        st.dataframe(channel_df.head(20), use_container_width=True, hide_index=True)
        st.subheader("Segmentação RFM")
        if rfm.empty:
            st.info("Não houve dados suficientes para gerar a segmentação RFM.")
        else:
            seg = rfm.groupby("segment").agg(clientes=("customer_id", "count"), receita=("monetary", "sum")).reset_index().sort_values("receita", ascending=False)
            st.dataframe(seg, use_container_width=True, hide_index=True)
            fig_rfm = px.bar(seg, x="segment", y="receita", color="segment", color_discrete_sequence=PALETTE, title="Receita por segmento RFM")
            fig_rfm.update_layout(showlegend=False, height=360)
            st.plotly_chart(fig_rfm, use_container_width=True)

with tab5:
    st.subheader("Exportações")
    st.download_button("⬇️ Baixar base filtrada em CSV", data=filtered.to_csv(index=False).encode("utf-8-sig"), file_name="datapulse_base_filtrada.csv", mime="text/csv")
    st.download_button("⬇️ Baixar relatório executivo em PDF", data=pdf_bytes, file_name="datapulse_relatorio.pdf", mime="application/pdf")
    st.markdown("O PDF inclui resumo executivo, qualidade dos dados, principais rankings e comparação de períodos.")
