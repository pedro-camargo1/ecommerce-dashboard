from __future__ import annotations

import io
import math
import re
import unicodedata
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sklearn.linear_model import LinearRegression


REQUIRED_CANONICAL = ["order_date", "net_revenue"]
OPTIONAL_CANONICAL = [
    "profit",
    "status",
    "category",
    "channel",
    "state",
    "payment_method",
    "customer_id",
    "order_id",
    "product",
]

SYNONYMS = {
    "order_date": ["data", "date", "data_pedido", "pedido_data", "dt_pedido", "emissao", "emissão", "created_at", "data venda", "data_venda"],
    "net_revenue": ["receita", "valor", "valor_total", "faturamento", "total", "vl_total", "net_revenue", "revenue", "amount", "preco", "preço", "valor venda", "valor_venda"],
    "profit": ["lucro", "profit", "resultado", "margem_valor", "ganho"],
    "status": ["status", "situacao", "situação", "status_pedido", "stage"],
    "category": ["categoria", "category", "grupo", "segmento", "produto_categoria", "departamento"],
    "channel": ["canal", "channel", "origem", "origem_venda", "meio", "fonte", "marketplace"],
    "state": ["estado", "uf", "state", "regiao", "região"],
    "payment_method": ["pagamento", "forma_pagamento", "payment", "payment_method", "forma"],
    "customer_id": ["customer_id", "cliente_id", "id_cliente", "cliente", "cpf", "email", "usuario", "usuário"],
    "order_id": ["order_id", "pedido_id", "id_pedido", "numero_pedido", "n_pedido", "pedido", "id venda"],
    "product": ["produto", "item", "sku", "nome_produto", "product"],
}

STATUS_POSITIVE = ["entreg", "conclu", "paid", "pago", "approved", "aprov", "finaliz"]
STATUS_NEGATIVE = ["cancel", "devol", "refund", "estorn", "chargeback"]


@dataclass
class DetectionResult:
    df: pd.DataFrame
    mapping: Dict[str, str]
    confidence: Dict[str, float]
    quality: Dict[str, object]


def normalize_name(name: str) -> str:
    text = str(name).strip().lower()
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    return text


def load_uploaded_file(file) -> pd.DataFrame:
    name = file.name.lower()
    if name.endswith(".csv"):
        attempts = [
            {"sep": None, "engine": "python", "encoding": "utf-8-sig"},
            {"sep": ";", "encoding": "utf-8-sig"},
            {"sep": ",", "encoding": "utf-8-sig"},
            {"sep": ";", "encoding": "latin1"},
            {"sep": ",", "encoding": "latin1"},
        ]
        for kwargs in attempts:
            try:
                file.seek(0)
                return pd.read_csv(file, **kwargs)
            except Exception:
                continue
        raise ValueError("Não consegui ler esse CSV automaticamente.")
    if name.endswith((".xlsx", ".xls")):
        file.seek(0)
        return pd.read_excel(file)
    raise ValueError("Formato não suportado. Envie CSV ou Excel.")


def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [str(c).strip() for c in out.columns]
    return out


def parse_money_series(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    s = series.astype(str).str.strip()
    s = s.str.replace(r"[^0-9,.-]", "", regex=True)
    comma_count = s.str.count(",")
    dot_count = s.str.count(r"\.")
    both = (comma_count > 0) & (dot_count > 0)
    s.loc[both] = s.loc[both].str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    only_comma = (comma_count > 0) & (dot_count == 0)
    s.loc[only_comma] = s.loc[only_comma].str.replace(",", ".", regex=False)
    return pd.to_numeric(s, errors="coerce")


def score_date(series: pd.Series) -> float:
    try:
        parsed = pd.to_datetime(series, errors="coerce", format="mixed", dayfirst=True)
    except Exception:
        parsed = pd.to_datetime(series, errors="coerce", dayfirst=True)
    return float(parsed.notna().mean())


def score_numeric(series: pd.Series) -> float:
    parsed = parse_money_series(series)
    valid = parsed.notna().mean()
    spread = parsed.nunique(dropna=True)
    return float(valid + min(spread / 100, 0.2))


def score_identifier(series: pd.Series) -> float:
    filled = series.astype(str).replace("nan", "")
    uniq = filled.nunique(dropna=True)
    ratio = uniq / max(len(series), 1)
    return float(min(ratio, 1.0))


def detect_columns(df: pd.DataFrame) -> Tuple[Dict[str, str], Dict[str, float]]:
    cols = list(df.columns)
    norm_map = {c: normalize_name(c) for c in cols}
    mapping: Dict[str, str] = {}
    confidence: Dict[str, float] = {}
    used_cols = set()

    def pick_best(canonical: str, score_fn=None):
        best_col = None
        best_score = -1.0
        keywords = [normalize_name(k) for k in SYNONYMS.get(canonical, []) + [canonical]]

        for c in cols:
            if c in used_cols and canonical in REQUIRED_CANONICAL:
                continue

            nm = norm_map[c]
            score = 0.0

            if nm == normalize_name(canonical):
                score += 1.2
            if nm in keywords:
                score += 1.0
            if any(k == nm for k in keywords):
                score += 0.8
            if any(k in nm for k in keywords):
                score += 0.5

            if score_fn is not None:
                try:
                    score += score_fn(df[c])
                except Exception:
                    pass

            if score > best_score:
                best_score = score
                best_col = c

        if best_col is not None and best_score > 0.45:
            mapping[canonical] = best_col
            confidence[canonical] = round(min(best_score / 2.5, 0.99), 2)
            used_cols.add(best_col)

    pick_best("order_date", score_date)
    pick_best("net_revenue", score_numeric)
    pick_best("profit", score_numeric)
    pick_best("status")
    pick_best("category")
    pick_best("channel")
    pick_best("state")
    pick_best("payment_method")
    pick_best("customer_id", score_identifier)
    pick_best("order_id", score_identifier)
    pick_best("product")

    # fallback obrigatório: tenta adivinhar por tipo
    if "order_date" not in mapping:
        best_date_col = None
        best_date_score = -1
        for c in cols:
            if c in used_cols:
                continue
            s = score_date(df[c])
            if s > best_date_score:
                best_date_score = s
                best_date_col = c
        if best_date_col is not None and best_date_score >= 0.5:
            mapping["order_date"] = best_date_col
            confidence["order_date"] = round(min(best_date_score, 0.99), 2)
            used_cols.add(best_date_col)

    if "net_revenue" not in mapping:
        best_num_col = None
        best_num_score = -1
        for c in cols:
            if c in used_cols:
                continue
            s = score_numeric(df[c])
            if s > best_num_score:
                best_num_score = s
                best_num_col = c
        if best_num_col is not None and best_num_score >= 0.5:
            mapping["net_revenue"] = best_num_col
            confidence["net_revenue"] = round(min(best_num_score, 0.99), 2)
            used_cols.add(best_num_col)

    return mapping, confidence


def prepare_dataset(df_raw: pd.DataFrame) -> DetectionResult:
    df_raw = clean_columns(df_raw)
    mapping, confidence = detect_columns(df_raw)
    missing_required = [c for c in REQUIRED_CANONICAL if c not in mapping]
    if missing_required:
        raise ValueError(
            "Não consegui identificar automaticamente as colunas obrigatórias: "
            + ", ".join(missing_required)
            + ". Sua planilha precisa ter pelo menos uma coluna de data e uma de valor/receita com nomes reconhecíveis."
        )

    selected_original = {v for v in mapping.values()}
    df = df_raw.copy().rename(columns={v: k for k, v in mapping.items()})

    if "order_date" not in df.columns:
        raise ValueError(
        f"Não consegui criar a coluna canônica 'order_date'. "
        f"Mapeamento encontrado: {mapping}"
    )

    if "net_revenue" not in df.columns:
        raise ValueError(
        f"Não consegui criar a coluna canônica 'net_revenue'. "
        f"Mapeamento encontrado: {mapping}"
    )

    try:
     df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce", format="mixed", dayfirst=True)
    except Exception:
     df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce", dayfirst=True)
    
    df["net_revenue"] = parse_money_series(df["net_revenue"])
    if "profit" in df.columns:
        df["profit"] = parse_money_series(df["profit"])
    else:
        df["profit"] = df["net_revenue"] * 0.18

    defaults = {
        "status": "Entregue",
        "category": "Não informado",
        "channel": "Não informado",
        "state": "N/I",
        "payment_method": "Não informado",
        "product": "Não informado",
    }
    for col, default in defaults.items():
        if col not in df.columns:
            df[col] = default
        df[col] = df[col].fillna(default).astype(str).replace("nan", default)

    if "customer_id" not in df.columns:
        df["customer_id"] = [f"CLI-{i+1}" for i in range(len(df))]
    else:
        df["customer_id"] = df["customer_id"].fillna("Sem cliente").astype(str)

    if "order_id" not in df.columns:
        df["order_id"] = [f"PED-{i+1}" for i in range(len(df))]
    else:
        df["order_id"] = df["order_id"].fillna("Sem pedido").astype(str)

    initial_rows = len(df)
    invalid_date = int(df["order_date"].isna().sum())
    invalid_revenue = int(df["net_revenue"].isna().sum())
    df = df.dropna(subset=["order_date", "net_revenue"]).copy()
    if df.empty:
        raise ValueError("Depois da limpeza, nenhuma linha válida permaneceu na base.")

    df["margin_pct"] = np.where(df["net_revenue"] > 0, (df["profit"] / df["net_revenue"]) * 100, 0)
    df["month"] = df["order_date"].dt.to_period("M").astype(str)
    df["year"] = df["order_date"].dt.year
    df["month_num"] = df["order_date"].dt.month
    df["weekday"] = df["order_date"].dt.day_name()
    df["week"] = df["order_date"].dt.isocalendar().week.astype(int)

    quality = data_quality_report(df_raw, df, mapping, selected_original, invalid_date, invalid_revenue, initial_rows)
    return DetectionResult(df=df, mapping=mapping, confidence=confidence, quality=quality)


def data_quality_report(df_raw: pd.DataFrame, df_clean: pd.DataFrame, mapping: Dict[str, str], selected_original: set, invalid_date: int, invalid_revenue: int, initial_rows: int) -> Dict[str, object]:
    missing_pct = (df_raw.isna().mean().sort_values(ascending=False) * 100).round(1)
    top_missing = missing_pct.head(10).reset_index()
    top_missing.columns = ["column", "missing_pct"]

    duplicate_orders = int(df_clean["order_id"].duplicated().sum()) if "order_id" in df_clean.columns else 0
    negative_revenue = int((df_clean["net_revenue"] < 0).sum())
    zero_revenue = int((df_clean["net_revenue"] == 0).sum())
    date_range = (df_clean["order_date"].min(), df_clean["order_date"].max())

    return {
        "raw_rows": int(initial_rows),
        "clean_rows": int(len(df_clean)),
        "removed_rows": int(initial_rows - len(df_clean)),
        "invalid_date": int(invalid_date),
        "invalid_revenue": int(invalid_revenue),
        "duplicate_orders": duplicate_orders,
        "negative_revenue": negative_revenue,
        "zero_revenue": zero_revenue,
        "date_min": date_range[0],
        "date_max": date_range[1],
        "top_missing": top_missing,
        "mapped_fields": pd.DataFrame(
            [{"campo": k, "coluna_identificada": v} for k, v in mapping.items()]
        ),
    }


def _delivered(df: pd.DataFrame) -> pd.DataFrame:
    status = df["status"].astype(str).str.lower()
    delivered_mask = False
    for token in STATUS_POSITIVE:
        delivered_mask = delivered_mask | status.str.contains(token, na=False)
    delivered = df[delivered_mask].copy()
    return delivered if not delivered.empty else df.copy()


def filter_data(df: pd.DataFrame, start, end, categories, channels, states, statuses):
    mask = (df["order_date"] >= pd.to_datetime(start)) & (df["order_date"] <= pd.to_datetime(end))
    if categories:
        mask &= df["category"].isin(categories)
    if channels:
        mask &= df["channel"].isin(channels)
    if states:
        mask &= df["state"].isin(states)
    if statuses:
        mask &= df["status"].isin(statuses)
    return df.loc[mask].copy()


def kpis(df: pd.DataFrame) -> Dict[str, float]:
    delivered = _delivered(df)
    total_orders = len(df)
    total_revenue = float(delivered["net_revenue"].sum())
    total_profit = float(delivered["profit"].sum())
    avg_ticket = float(delivered["net_revenue"].mean()) if len(delivered) else 0.0
    unique_customers = int(df["customer_id"].nunique())
    cancelled_mask = False
    status = df["status"].astype(str).str.lower()
    for token in STATUS_NEGATIVE:
        cancelled_mask = cancelled_mask | status.str.contains(token, na=False)
    cancellation_rate = float(cancelled_mask.mean() * 100) if total_orders else 0.0
    return {
        "total_orders": total_orders,
        "total_revenue": round(total_revenue, 2),
        "total_profit": round(total_profit, 2),
        "avg_ticket": round(avg_ticket, 2),
        "margin_pct": round((total_profit / total_revenue * 100), 2) if total_revenue else 0.0,
        "unique_customers": unique_customers,
        "cancellation_rate": round(cancellation_rate, 1),
    }


def monthly_series(df: pd.DataFrame) -> pd.DataFrame:
    delivered = _delivered(df)
    out = delivered.groupby("month").agg(
        revenue=("net_revenue", "sum"),
        profit=("profit", "sum"),
        orders=("order_id", "count"),
        customers=("customer_id", "nunique"),
    ).reset_index().sort_values("month")
    out["revenue_growth"] = out["revenue"].pct_change() * 100
    return out


def by_dimension(df: pd.DataFrame, column: str) -> pd.DataFrame:
    delivered = _delivered(df)
    return delivered.groupby(column).agg(
        revenue=("net_revenue", "sum"),
        profit=("profit", "sum"),
        orders=("order_id", "count"),
        avg_ticket=("net_revenue", "mean"),
    ).reset_index().sort_values("revenue", ascending=False)


def status_summary(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("status").agg(count=("order_id", "count"), revenue=("net_revenue", "sum")).reset_index().sort_values("count", ascending=False)


def forecast_revenue(monthly: pd.DataFrame, periods: int = 3) -> pd.DataFrame:
    if len(monthly) < 4:
        return pd.DataFrame()
    X = np.arange(len(monthly)).reshape(-1, 1)
    y = monthly["revenue"].values
    model = LinearRegression().fit(X, y)
    future_X = np.arange(len(monthly), len(monthly) + periods).reshape(-1, 1)
    future_y = np.maximum(model.predict(future_X), 0)
    last_period = pd.Period(monthly["month"].iloc[-1], freq="M")
    future_months = [(last_period + i + 1).strftime("%Y-%m") for i in range(periods)]
    forecast_df = pd.DataFrame({"month": future_months, "revenue": future_y, "type": "Previsão"})
    hist = monthly[["month", "revenue"]].copy()
    hist["type"] = "Realizado"
    return pd.concat([hist, forecast_df], ignore_index=True)


def compare_periods(df: pd.DataFrame, current_start, current_end, previous_start, previous_end) -> pd.DataFrame:
    cur = filter_data(df, current_start, current_end, [], [], [], [])
    prev = filter_data(df, previous_start, previous_end, [], [], [], [])
    cur_k = kpis(cur)
    prev_k = kpis(prev)
    rows = []
    for key, label in [
        ("total_revenue", "Receita"),
        ("total_profit", "Lucro"),
        ("total_orders", "Pedidos"),
        ("avg_ticket", "Ticket médio"),
        ("unique_customers", "Clientes"),
    ]:
        curr = cur_k[key]
        past = prev_k[key]
        var = ((curr - past) / past * 100) if past else np.nan
        rows.append({"indicador": label, "periodo_atual": curr, "periodo_anterior": past, "variacao_pct": var})
    return pd.DataFrame(rows)


def rfm_segmentation(df: pd.DataFrame) -> pd.DataFrame:
    delivered = _delivered(df)
    if delivered.empty:
        return pd.DataFrame()
    snapshot = delivered["order_date"].max() + pd.Timedelta(days=1)
    rfm = delivered.groupby("customer_id").agg(
        recency=("order_date", lambda x: (snapshot - x.max()).days),
        frequency=("order_id", "count"),
        monetary=("net_revenue", "sum"),
    ).reset_index()
    if len(rfm) >= 4:
        rfm["r_score"] = pd.qcut(rfm["recency"].rank(method="first"), 4, labels=[4, 3, 2, 1]).astype(int)
        rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
        rfm["m_score"] = pd.qcut(rfm["monetary"].rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
    else:
        rfm[["r_score", "f_score", "m_score"]] = 3
    rfm["rfm_score"] = rfm[["r_score", "f_score", "m_score"]].sum(axis=1)

    def label(score):
        if score >= 10:
            return "Campeões"
        if score >= 8:
            return "Leais"
        if score >= 6:
            return "Potencial"
        return "Em risco"

    rfm["segment"] = rfm["rfm_score"].apply(label)
    return rfm


def generate_insights(df: pd.DataFrame) -> List[str]:
    info = []
    metric = kpis(df)
    monthly = monthly_series(df)
    if len(monthly) > 1 and monthly["revenue_growth"].dropna().any():
        last_growth = monthly["revenue_growth"].dropna().iloc[-1]
        direction = "cresceu" if last_growth > 0 else "caiu"
        info.append(f"A receita {direction} {abs(last_growth):.1f}% no último mês disponível.")
    cat = by_dimension(df, "category")
    if not cat.empty:
        info.append(f"A categoria líder é {cat.iloc[0]['category']}, com R$ {cat.iloc[0]['revenue']:,.2f} de receita.")
    channel = by_dimension(df, "channel")
    if not channel.empty:
        info.append(f"O principal canal é {channel.iloc[0]['channel']}, com {int(channel.iloc[0]['orders'])} pedidos.")
    info.append(f"A base analisada tem {metric['total_orders']} pedidos e ticket médio de R$ {metric['avg_ticket']:,.2f}.")
    if metric["cancellation_rate"] > 10:
        info.append(f"Atenção para cancelamentos: a taxa atual está em {metric['cancellation_rate']}%.")
    return info


def export_pdf_bytes(df: pd.DataFrame, quality: Dict[str, object], comparison_df: pd.DataFrame | None = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=28, rightMargin=28, topMargin=28, bottomMargin=28)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("DataPulse Analytics — Relatório Executivo", styles["Title"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph("Resumo da base enviada", styles["Heading2"]))
    k = kpis(df)
    summary = [
        ["Indicador", "Valor"],
        ["Pedidos", f"{k['total_orders']}"],
        ["Receita", f"R$ {k['total_revenue']:,.2f}"],
        ["Lucro", f"R$ {k['total_profit']:,.2f}"],
        ["Ticket médio", f"R$ {k['avg_ticket']:,.2f}"],
        ["Clientes", f"{k['unique_customers']}"],
        ["Cancelamento", f"{k['cancellation_rate']}%"],
    ]
    table = Table(summary, colWidths=[180, 180])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b73")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
    ]))
    story.append(table)
    story.append(Spacer(1, 12))

    story.append(Paragraph("Qualidade dos dados", styles["Heading2"]))
    q = [
        ["Linhas brutas", str(quality["raw_rows"])],
        ["Linhas válidas", str(quality["clean_rows"])],
        ["Linhas removidas", str(quality["removed_rows"])],
        ["Datas inválidas", str(quality["invalid_date"])],
        ["Receitas inválidas", str(quality["invalid_revenue"])],
        ["Pedidos duplicados", str(quality["duplicate_orders"])],
        ["Receitas negativas", str(quality["negative_revenue"])],
    ]
    qtable = Table([["Métrica", "Valor"]] + q, colWidths=[220, 140])
    qtable.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    story.append(qtable)
    story.append(Spacer(1, 12))

    story.append(Paragraph("Principais rankings", styles["Heading2"]))
    top_cat = by_dimension(df, "category").head(5)
    cat_rows = [["Categoria", "Receita", "Pedidos"]] + [
        [str(r["category"]), f"R$ {r['revenue']:,.2f}", str(int(r["orders"]))] for _, r in top_cat.iterrows()
    ]
    cat_table = Table(cat_rows, colWidths=[180, 120, 80])
    cat_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    story.append(cat_table)
    story.append(Spacer(1, 12))

    if comparison_df is not None and not comparison_df.empty:
        story.append(Paragraph("Comparação entre períodos", styles["Heading2"]))
        comp_rows = [["Indicador", "Atual", "Anterior", "Variação %"]] + [
            [
                str(r["indicador"]),
                f"{r['periodo_atual']:,.2f}" if isinstance(r["periodo_atual"], (int, float, np.floating)) else str(r["periodo_atual"]),
                f"{r['periodo_anterior']:,.2f}" if isinstance(r["periodo_anterior"], (int, float, np.floating)) else str(r["periodo_anterior"]),
                "-" if pd.isna(r["variacao_pct"]) else f"{r['variacao_pct']:.1f}%",
            ]
            for _, r in comparison_df.iterrows()
        ]
        ctable = Table(comp_rows, colWidths=[120, 100, 100, 90])
        ctable.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7c3aed")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        story.append(ctable)

    doc.build(story)
    return buffer.getvalue()
