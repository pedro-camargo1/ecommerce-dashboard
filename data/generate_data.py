"""
Gerador de Dataset Sintético - E-commerce Brasil
Gera dados realistas de vendas para análise
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os

np.random.seed(42)
random.seed(42)

# ── Configurações ──────────────────────────────────────────────────────────────
N_ORDERS = 5000
START_DATE = datetime(2023, 1, 1)
END_DATE = datetime(2024, 12, 31)

CATEGORIES = {
    "Eletrônicos":     {"weight": 0.20, "price_range": (150, 3500), "margin": (0.12, 0.28)},
    "Moda":            {"weight": 0.22, "price_range": (40,  600),  "margin": (0.35, 0.60)},
    "Casa & Jardim":   {"weight": 0.15, "price_range": (30,  900),  "margin": (0.28, 0.48)},
    "Esportes":        {"weight": 0.12, "price_range": (50,  800),  "margin": (0.30, 0.50)},
    "Beleza":          {"weight": 0.13, "price_range": (20,  400),  "margin": (0.40, 0.65)},
    "Livros":          {"weight": 0.08, "price_range": (18,  150),  "margin": (0.25, 0.45)},
    "Brinquedos":      {"weight": 0.10, "price_range": (30,  500),  "margin": (0.32, 0.55)},
}

ESTADOS = {
    "SP": 0.32, "RJ": 0.14, "MG": 0.12, "RS": 0.07,
    "PR": 0.07, "SC": 0.06, "BA": 0.05, "GO": 0.04,
    "ES": 0.03, "PE": 0.03, "CE": 0.03, "Outros": 0.04,
}

CANAIS = {"Orgânico": 0.30, "Google Ads": 0.25, "Instagram": 0.20,
          "Email": 0.15, "Indicação": 0.10}

STATUS = {"Entregue": 0.78, "Cancelado": 0.08, "Devolvido": 0.06,
          "Em trânsito": 0.05, "Processando": 0.03}

PAGAMENTOS = {"Cartão Crédito": 0.48, "Pix": 0.30, "Boleto": 0.12,
              "Cartão Débito": 0.07, "Vale-presente": 0.03}


def weighted_choice(options: dict) -> str:
    keys = list(options.keys())
    weights = list(options.values())
    return np.random.choice(keys, p=weights)


def add_seasonality(base_date: datetime) -> float:
    """Aplica sazonalidade brasileira: Black Friday, Natal, Dia das Mães..."""
    month = base_date.month
    day   = base_date.day
    multipliers = {
        1: 0.75, 2: 0.70, 3: 0.80, 4: 0.85,
        5: 1.20, 6: 0.90, 7: 0.95, 8: 0.95,
        9: 1.00, 10: 1.05, 11: 1.60, 12: 1.40,
    }
    mult = multipliers[month]
    # Black Friday (última semana de novembro)
    if month == 11 and day >= 24:
        mult = 2.5
    # Véspera de Natal
    if month == 12 and 20 <= day <= 24:
        mult = 2.0
    return mult


def generate_orders() -> pd.DataFrame:
    records = []
    date_range = (END_DATE - START_DATE).days

    for i in range(N_ORDERS):
        # Data com sazonalidade (amostragem por rejeição simples)
        while True:
            raw_date = START_DATE + timedelta(days=random.randint(0, date_range))
            if random.random() < add_seasonality(raw_date) / 2.6:
                break
        order_date = raw_date

        category   = weighted_choice({k: v["weight"] for k, v in CATEGORIES.items()})
        cat_config = CATEGORIES[category]

        unit_price = round(np.random.uniform(*cat_config["price_range"]), 2)
        quantity   = int(np.random.choice([1, 2, 3, 4, 5], p=[0.55, 0.25, 0.12, 0.05, 0.03]))
        margin_pct = round(np.random.uniform(*cat_config["margin"]), 4)
        discount   = round(random.choice([0, 0, 0, 0.05, 0.10, 0.15, 0.20]), 2)
        gross_rev  = unit_price * quantity
        net_rev    = round(gross_rev * (1 - discount), 2)
        profit     = round(net_rev * margin_pct, 2)

        status     = weighted_choice(STATUS)
        # Cancelamentos perdem receita
        if status in ("Cancelado", "Devolvido"):
            net_rev = 0.0
            profit  = round(-unit_price * quantity * 0.05, 2)  # custo operacional

        records.append({
            "order_id":       f"ORD-{i+1:05d}",
            "order_date":     order_date.strftime("%Y-%m-%d"),
            "customer_id":    f"CLI-{random.randint(1, 3000):05d}",
            "category":       category,
            "unit_price":     unit_price,
            "quantity":       quantity,
            "discount_pct":   discount,
            "gross_revenue":  round(gross_rev, 2),
            "net_revenue":    net_rev,
            "profit":         profit,
            "margin_pct":     round(margin_pct * 100, 2),
            "status":         status,
            "channel":        weighted_choice(CANAIS),
            "payment_method": weighted_choice(PAGAMENTOS),
            "state":          weighted_choice(ESTADOS),
        })

    return pd.DataFrame(records)


if __name__ == "__main__":
    df = generate_orders()
    out = os.path.join(os.path.dirname(__file__), "orders.csv")
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"✅ Dataset gerado: {len(df)} pedidos → {out}")
    print(df.describe())
