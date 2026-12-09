"""
Olist Analytics — ETL + Estatística Avançada + Cálculo Diferencial
==================================================================

Lê os CSVs públicos da Olist, monta um modelo estrela para o Power BI
e calcula as análises que alimentam o dashboard HTML (docs/data.json).

Uso:
    python analysis/olist_analise.py --raw <pasta_com_csvs_olist>

Saídas:
    data/processed/*.csv   -> tabelas do modelo Power BI (fatos, dimensões e tabelas analíticas)
    docs/data.json         -> dados consumidos pelo dashboard HTML

Análises:
    1. Curva logística de crescimento  R(t) = K / (1 + e^{-r(t - t0)})
       com 1ª derivada (velocidade), 2ª derivada (aceleração) e ponto de inflexão.
    2. Curva de risco "atraso -> nota ruim" (logística de 4 parâmetros, MLE)
       e efeito marginal dp/dx (derivada), com IC por bootstrap.
    3. Regressão logística multivariada (odds ratios, IC 95%, AUC).
    4. Testes de hipótese: Mann-Whitney, Qui-quadrado (V de Cramér),
       Kruskal-Wallis, Welch + IC bootstrap.
    5. Kaplan-Meier do tempo de entrega por região.
    6. Modelo log-log do frete e derivadas parciais (∂Frete/∂Peso, ∂Frete/∂Distância).
    7. Curva de Lorenz + índice de Gini dos vendedores (integral numérica).
    8. RFM + K-Means (seleção de k por silhueta).
    9. Detecção de anomalias diárias (z-score robusto, MAD).
   10. Correlação de Spearman entre variáveis operacionais.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import optimize, stats
from scipy.signal import medfilt
from sklearn.cluster import KMeans
from sklearn.metrics import roc_auc_score, silhouette_score
from sklearn.preprocessing import StandardScaler

SEED = 42
RNG = np.random.default_rng(SEED)
STATUS_INVALIDOS = {"canceled", "unavailable"}
INICIO_SERIE = pd.Timestamp("2017-01-01")
FIM_SERIE = pd.Timestamp("2018-08-31 23:59:59")  # set/out-2018 têm só 20 pedidos (corte da base)

# UF -> (nome, região, lat capital, lng capital, coluna, linha no mapa em grade)
UF_META = {
    "AC": ("Acre", "Norte", -9.97, -67.81, 0, 2), "AM": ("Amazonas", "Norte", -3.12, -60.02, 1, 1),
    "RR": ("Roraima", "Norte", 2.82, -60.67, 1, 0), "AP": ("Amapá", "Norte", 0.03, -51.07, 3, 0),
    "PA": ("Pará", "Norte", -1.46, -48.50, 2, 1), "RO": ("Rondônia", "Norte", -8.76, -63.90, 1, 2),
    "TO": ("Tocantins", "Norte", -10.18, -48.33, 2, 2), "MA": ("Maranhão", "Nordeste", -2.53, -44.30, 3, 1),
    "CE": ("Ceará", "Nordeste", -3.73, -38.53, 4, 1), "RN": ("Rio Grande do Norte", "Nordeste", -5.79, -35.21, 5, 1),
    "PI": ("Piauí", "Nordeste", -5.09, -42.80, 3, 2), "PE": ("Pernambuco", "Nordeste", -8.05, -34.88, 4, 2),
    "PB": ("Paraíba", "Nordeste", -7.12, -34.86, 5, 2), "BA": ("Bahia", "Nordeste", -12.97, -38.50, 3, 3),
    "SE": ("Sergipe", "Nordeste", -10.91, -37.07, 4, 3), "AL": ("Alagoas", "Nordeste", -9.67, -35.74, 5, 3),
    "MT": ("Mato Grosso", "Centro-Oeste", -15.60, -56.10, 1, 3), "GO": ("Goiás", "Centro-Oeste", -16.69, -49.26, 2, 3),
    "DF": ("Distrito Federal", "Centro-Oeste", -15.78, -47.93, 2, 4), "MS": ("Mato Grosso do Sul", "Centro-Oeste", -20.45, -54.62, 1, 5),
    "MG": ("Minas Gerais", "Sudeste", -19.92, -43.94, 3, 4), "ES": ("Espírito Santo", "Sudeste", -20.32, -40.34, 4, 4),
    "SP": ("São Paulo", "Sudeste", -23.55, -46.63, 2, 5), "RJ": ("Rio de Janeiro", "Sudeste", -22.91, -43.17, 3, 5),
    "PR": ("Paraná", "Sul", -25.43, -49.27, 2, 6), "SC": ("Santa Catarina", "Sul", -27.60, -48.55, 2, 7),
    "RS": ("Rio Grande do Sul", "Sul", -30.03, -51.23, 2, 8),
}

PT_CATEGORIAS = {  # rótulos amigáveis para as categorias mais relevantes
    "beleza_saude": "Beleza & Saúde", "relogios_presentes": "Relógios & Presentes",
    "cama_mesa_banho": "Cama, Mesa & Banho", "esporte_lazer": "Esporte & Lazer",
    "informatica_acessorios": "Informática", "moveis_decoracao": "Móveis & Decoração",
    "cool_stuff": "Cool Stuff", "utilidades_domesticas": "Utilidades Domésticas",
    "automotivo": "Automotivo", "ferramentas_jardim": "Ferramentas & Jardim",
    "brinquedos": "Brinquedos", "bebes": "Bebês", "perfumaria": "Perfumaria",
    "telefonia": "Telefonia", "moveis_escritorio": "Móveis de Escritório",
    "papelaria": "Papelaria", "pet_shop": "Pet Shop", "eletronicos": "Eletrônicos",
    "malas_acessorios": "Malas & Acessórios", "eletroportateis": "Eletroportáteis",
    "consoles_games": "Consoles & Games", "construcao_ferramentas_construcao": "Construção",
    "fashion_bolsas_e_acessorios": "Bolsas & Acessórios", "instrumentos_musicais": "Instrumentos Musicais",
    "eletrodomesticos": "Eletrodomésticos",
}


EN_CATEGORIAS = {  # rótulos em inglês para a versão EN do dashboard
    "beleza_saude": "Health & Beauty", "relogios_presentes": "Watches & Gifts",
    "cama_mesa_banho": "Bed, Bath & Table", "esporte_lazer": "Sports & Leisure",
    "informatica_acessorios": "Computers & Accessories", "moveis_decoracao": "Furniture & Decor",
    "cool_stuff": "Cool Stuff", "utilidades_domesticas": "Housewares", "automotivo": "Automotive",
    "ferramentas_jardim": "Garden Tools", "brinquedos": "Toys", "bebes": "Baby", "perfumaria": "Perfumery",
    "telefonia": "Telephony", "moveis_escritorio": "Office Furniture", "papelaria": "Stationery",
    "pet_shop": "Pet Shop", "eletronicos": "Electronics", "malas_acessorios": "Luggage & Accessories",
    "eletroportateis": "Small Appliances", "consoles_games": "Consoles & Games",
    "construcao_ferramentas_construcao": "Construction Tools", "fashion_bolsas_e_acessorios": "Bags & Accessories",
    "instrumentos_musicais": "Musical Instruments", "eletrodomesticos": "Home Appliances",
}
REGIAO_EN = {"Norte": "North", "Nordeste": "Northeast", "Centro-Oeste": "Center-West", "Sudeste": "Southeast", "Sul": "South"}


def haversine(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def br(v, n=2):
    """Formata número no padrão brasileiro (1.234,56)."""
    return f"{v:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def us(v, n=2):
    """Formata número no padrão americano (1,234.56)."""
    return f"{v:,.{n}f}"


def r2(v, n=2):
    """Arredonda para JSON (NaN -> None)."""
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    return round(float(v), n)


# ---------------------------------------------------------------------------
# 1. ETL
# ---------------------------------------------------------------------------
def carregar(raw: Path) -> dict[str, pd.DataFrame]:
    rd = lambda f, **k: pd.read_csv(raw / f, **k)
    orders = rd("olist_orders_dataset.csv", parse_dates=[
        "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date"])
    items = rd("olist_order_items_dataset.csv", parse_dates=["shipping_limit_date"])
    pays = rd("olist_order_payments_dataset.csv")
    reviews = rd("olist_order_reviews_dataset.csv", parse_dates=["review_creation_date", "review_answer_timestamp"])
    custs = rd("olist_customers_dataset.csv", dtype={"customer_zip_code_prefix": str})
    prods = rd("olist_products_dataset.csv")
    sellers = rd("olist_sellers_dataset.csv", dtype={"seller_zip_code_prefix": str})
    trad = rd("product_category_name_translation.csv")
    return dict(orders=orders, items=items, pays=pays, reviews=reviews, custs=custs,
                prods=prods, sellers=sellers, trad=trad)


def montar_modelo(t: dict[str, pd.DataFrame]):
    o, it, pays, rev, cu, pr, se = (t[k] for k in ("orders", "items", "pays", "reviews", "custs", "prods", "sellers"))

    # ---- Dimensões
    dUF = pd.DataFrame([(uf, *v) for uf, v in UF_META.items()],
                       columns=["UF", "NomeUF", "Regiao", "LatCapital", "LngCapital", "GradeX", "GradeY"])

    pr = pr.merge(t["trad"], on="product_category_name", how="left")
    pr["Categoria"] = pr["product_category_name"].map(PT_CATEGORIAS)
    pr["Categoria"] = pr["Categoria"].fillna(
        pr["product_category_name"].fillna("sem_categoria").str.replace("_", " ").str.capitalize())
    pr["CategoriaEN"] = pr["product_category_name"].map(EN_CATEGORIAS).fillna(
        pr["product_category_name_english"].fillna("uncategorized").str.replace("_", " ").str.capitalize())
    pr["PesoKg"] = pr["product_weight_g"] / 1000
    pr["VolumeLitros"] = pr["product_length_cm"] * pr["product_height_cm"] * pr["product_width_cm"] / 1000
    dProduto = pr.rename(columns={"product_id": "ProdutoID", "product_photos_qty": "QtdFotos"})[
        ["ProdutoID", "Categoria", "CategoriaEN", "PesoKg", "VolumeLitros", "QtdFotos"]]

    dVendedor = se.rename(columns={"seller_id": "VendedorID", "seller_zip_code_prefix": "CEPPrefixo",
                                   "seller_city": "Cidade", "seller_state": "UF"})

    # ---- Avaliação: última avaliação por pedido
    rev = rev.sort_values("review_creation_date").drop_duplicates("order_id", keep="last")

    # ---- Pagamentos por pedido
    pay_ord = pays.groupby("order_id").agg(
        ValorPago=("payment_value", "sum"), Parcelas=("payment_installments", "max"),
        FormaPagamento=("payment_type", lambda s: s.value_counts().index[0]))

    # ---- Itens enriquecidos
    it = it.merge(pr[["product_id", "PesoKg", "VolumeLitros", "Categoria", "CategoriaEN"]], on="product_id", how="left")
    it = it.merge(se[["seller_id", "seller_state"]], on="seller_id", how="left")
    it = it.merge(o[["order_id", "customer_id", "order_status", "order_purchase_timestamp"]], on="order_id")
    it = it.merge(cu[["customer_id", "customer_state"]], on="customer_id", how="left")
    lat = {k: v[2] for k, v in UF_META.items()}
    lng = {k: v[3] for k, v in UF_META.items()}
    it["DistanciaKm"] = haversine(it.seller_state.map(lat), it.seller_state.map(lng),
                                  it.customer_state.map(lat), it.customer_state.map(lng))
    it["MesmaUF"] = (it.seller_state == it.customer_state).astype(int)

    fItens = it.rename(columns={"order_id": "PedidoID", "order_item_id": "ItemSeq", "product_id": "ProdutoID",
                                "seller_id": "VendedorID", "price": "Preco", "freight_value": "Frete",
                                "order_purchase_timestamp": "DataCompra"})
    fItens["DataCompra"] = fItens["DataCompra"].dt.normalize()
    fItens["Valido"] = (~fItens["order_status"].isin(STATUS_INVALIDOS)).astype(int)
    fItens = fItens[["PedidoID", "ItemSeq", "ProdutoID", "VendedorID", "DataCompra", "Preco", "Frete",
                     "DistanciaKm", "MesmaUF", "Valido"]]

    # ---- Pedido (grão = 1 linha por pedido)
    agg_it = it.groupby("order_id").agg(Produtos=("price", "sum"), Frete=("freight_value", "sum"),
                                        QtdItens=("order_item_id", "count"),
                                        QtdVendedores=("seller_id", "nunique"),
                                        DistanciaKm=("DistanciaKm", "mean"))
    f = o.merge(agg_it, left_on="order_id", right_index=True, how="left") \
         .merge(pay_ord, left_on="order_id", right_index=True, how="left") \
         .merge(rev[["order_id", "review_score"]], on="order_id", how="left") \
         .merge(cu[["customer_id", "customer_unique_id", "customer_state"]], on="customer_id", how="left")

    f["GMV"] = f["Produtos"].fillna(0) + f["Frete"].fillna(0)
    f["DiasEntrega"] = (f.order_delivered_customer_date - f.order_purchase_timestamp).dt.total_seconds() / 86400
    f["AtrasoDias"] = (f.order_delivered_customer_date - f.order_estimated_delivery_date).dt.total_seconds() / 86400
    f["Entregue"] = ((f.order_status == "delivered") & f.order_delivered_customer_date.notna()).astype(int)
    f["NoPrazo"] = np.where(f["Entregue"] == 1, (f["AtrasoDias"] <= 0).astype(int), np.nan)
    f["Valido"] = (~f.order_status.isin(STATUS_INVALIDOS)).astype(int)
    f["NotaRuim"] = np.where(f.review_score.notna(), (f.review_score <= 2).astype(int), np.nan)
    f["DataCompra"] = f.order_purchase_timestamp.dt.normalize()
    f["HoraCompra"] = f.order_purchase_timestamp.dt.hour

    fPedidos = f.rename(columns={
        "order_id": "PedidoID", "customer_id": "ClienteID", "customer_unique_id": "ClienteUnicoID",
        "customer_state": "UF", "order_status": "Status", "review_score": "Nota"})[
        ["PedidoID", "ClienteUnicoID", "UF", "Status", "DataCompra", "HoraCompra",
         "Produtos", "Frete", "GMV", "ValorPago", "Parcelas", "FormaPagamento", "QtdItens", "QtdVendedores",
         "DiasEntrega", "AtrasoDias", "Entregue", "NoPrazo", "Valido", "Nota", "NotaRuim", "DistanciaKm"]]

    return dict(fPedidos=fPedidos, fItens=fItens, dProduto=dProduto,
                dVendedor=dVendedor, dUF=dUF), f, it


# ---------------------------------------------------------------------------
# 2. Análises
# ---------------------------------------------------------------------------
def kpis(f: pd.DataFrame):
    v = f[f.Valido == 1]

    def bloco(df):
        ent = df[df.Entregue == 1]
        return dict(
            gmv=df.GMV.sum(), pedidos=len(df), ticket=df.GMV.mean(),
            clientes=df.customer_unique_id.nunique(), nota=df.review_score.mean(),
            no_prazo=ent.NoPrazo.mean() * 100, dias_entrega=ent.DiasEntrega.mean(),
            frete_pct=df.Frete.sum() / df.Produtos.sum() * 100, parcelas=df.Parcelas.mean())

    m = v.order_purchase_timestamp
    cy = bloco(v[(m >= "2018-01-01") & (m <= FIM_SERIE)])
    py = bloco(v[(m >= "2017-01-01") & (m <= "2017-08-31 23:59:59")])
    tot = bloco(v)
    out = {}
    for k in cy:
        out[k] = dict(cy=r2(cy[k]), py=r2(py[k]), total=r2(tot[k]),
                      delta_pct=r2((cy[k] / py[k] - 1) * 100 if py[k] else None, 1),
                      delta_pp=r2(cy[k] - py[k], 2))
    return out


def serie_mensal(f):
    v = f[(f.Valido == 1) & (f.order_purchase_timestamp >= INICIO_SERIE) & (f.order_purchase_timestamp <= FIM_SERIE)]
    g = v.groupby(v.order_purchase_timestamp.dt.to_period("M"))
    m = pd.DataFrame(dict(gmv=g.GMV.sum(), pedidos=g.size(), ticket=g.GMV.mean(), nota=g.review_score.mean(),
                          atraso=g.apply(lambda d: (d.AtrasoDias > 0).sum() / max(d.Entregue.sum(), 1) * 100,
                                         include_groups=False)))
    # derivadas discretas (diferenças finitas)
    m["d1"] = m.gmv.diff()
    m["d2"] = m.d1.diff()
    m["crescimento_log"] = np.log(m.gmv).diff() * 100  # taxa de crescimento instantânea ≈ d ln R / dt
    m.index = m.index.astype(str)
    return m


def curva_logistica(f):
    """Ajuste robusto R(t)=K/(1+exp(-r(t-t0))) na receita semanal + derivadas analíticas."""
    v = f[(f.Valido == 1) & (f.order_purchase_timestamp >= "2017-01-02") & (f.order_purchase_timestamp <= "2018-08-26 23:59:59")]
    w = v.set_index("order_purchase_timestamp").GMV.resample("W-SUN").sum()
    t = np.arange(len(w), dtype=float)
    y = w.values / 1000.0  # R$ mil

    def modelo(p, t):
        K, r, t0 = p
        return K / (1 + np.exp(-r * (t - t0)))

    res = optimize.least_squares(lambda p: modelo(p, t) - y, x0=[y.max(), 0.1, len(t) / 3],
                                 loss="soft_l1", f_scale=20.0)  # robusto à Black Friday
    K, r, t0 = res.x
    fit = modelo(res.x, t)
    d1 = r * fit * (1 - fit / K)                     # R'(t)  = r R (1 - R/K)
    d2 = r * d1 * (1 - 2 * fit / K)                  # R''(t) = r R' (1 - 2R/K)
    # derivada numérica: filtro de mediana (5 sem., remove a Black Friday) + média móvel centrada de 13 semanas
    # e diferença central (np.gradient). Serve para conferir a derivada analítica contra os dados.
    ma = pd.Series(medfilt(y, 5)).rolling(13, center=True).mean().values
    d1_num = np.gradient(ma)
    ss_res = np.sum((y - fit) ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    resid_sd = np.std(y - fit, ddof=3)

    # projeção 18 semanas (set–dez/2018) com banda ±1,96σ
    tp = np.arange(len(t), len(t) + 18, dtype=float)
    proj = modelo(res.x, tp)
    datas = list(w.index.strftime("%Y-%m-%d"))
    datas_p = list(pd.date_range(w.index[-1] + pd.Timedelta(days=7), periods=18, freq="W-SUN").strftime("%Y-%m-%d"))
    inflexao = w.index[0] + pd.Timedelta(weeks=t0)

    tabela = pd.DataFrame(dict(Semana=list(w.index.date) + list(pd.to_datetime(datas_p).date),
                               Indice=np.concatenate([t, tp]),
                               ReceitaRealMil=np.concatenate([y, np.full(len(tp), np.nan)]),
                               ReceitaAjustadaMil=np.concatenate([fit, proj]),
                               Derivada1=np.concatenate([d1, r * proj * (1 - proj / K)]),
                               Derivada2=np.concatenate([r * d1 * (1 - 2 * fit / K),
                                                         r * (r * proj * (1 - proj / K)) * (1 - 2 * proj / K)]),
                               Derivada1Numerica=np.concatenate([d1_num, np.full(len(tp), np.nan)]),
                               Tipo=["Histórico"] * len(t) + ["Projeção"] * len(tp)))
    out = dict(
        semanas=datas, real=[r2(x) for x in y], ajuste=[r2(x) for x in fit], d1=[r2(x, 3) for x in d1],
        d2=[r2(x, 4) for x in d2], d1_num=[r2(x, 3) for x in d1_num],
        proj_semanas=datas_p, proj=[r2(x) for x in proj],
        proj_lo=[r2(x - 1.96 * resid_sd) for x in proj], proj_hi=[r2(x + 1.96 * resid_sd) for x in proj],
        K=r2(K), r=r2(r, 4), t0=r2(t0, 2), r2=r2(1 - ss_res / ss_tot, 3),
        inflexao=inflexao.strftime("%Y-%m-%d"), vel_max=r2(r * K / 4, 2),
        pct_saturacao=r2(fit[-1] / K * 100, 1),
        # semanas para ir de 25% a 75% de K: Δt = 2 ln 3 / r
        janela_25_75=r2(2 * math.log(3) / r, 1),
    )
    return out, tabela


def risco_atraso(f):
    """Logística de 4 parâmetros por MLE: p(x)=L+(U-L)/(1+e^{-k(x-x0)}). Derivada = efeito marginal."""
    d = f[(f.Entregue == 1) & f.review_score.notna()].copy()
    d = d[(d.AtrasoDias >= -40) & (d.AtrasoDias <= 45)]
    x = d.AtrasoDias.values
    y = (d.review_score <= 2).astype(float).values

    def p_fun(th, x):
        L = 1 / (1 + np.exp(-th[0]))
        U = L + (1 - L) / (1 + np.exp(-th[1]))
        k = np.exp(th[2])
        return L, U, k, th[3], L + (U - L) / (1 + np.exp(-k * (x - th[3])))

    def nll(th, x, y):
        p = np.clip(p_fun(th, x)[-1], 1e-9, 1 - 1e-9)
        return -np.sum(y * np.log(p) + (1 - y) * np.log(1 - p))

    th0 = np.array([-2.2, 1.5, np.log(0.6), 3.0])
    sol = optimize.minimize(nll, th0, args=(x, y), method="Nelder-Mead",
                            options=dict(maxiter=4000, xatol=1e-6, fatol=1e-6))
    L, U, k, x0, _ = p_fun(sol.x, x)

    # bootstrap (IC 95%) para x0 e efeito marginal máximo
    boots = []
    for _ in range(120):
        idx = RNG.integers(0, len(x), len(x))
        sb = optimize.minimize(nll, sol.x, args=(x[idx], y[idx]), method="Nelder-Mead",
                               options=dict(maxiter=1500))
        Lb, Ub, kb, x0b, _ = p_fun(sb.x, x)
        boots.append((x0b, kb * (Ub - Lb) / 4 * 100))
    boots = np.array(boots)

    grade = np.round(np.arange(-30, 30.01, 0.5), 1)
    pg = L + (U - L) / (1 + np.exp(-k * (grade - x0)))
    dp = k * (pg - L) * (U - pg) / (U - L)  # dp/dx
    # pontos empíricos por faixa com IC de Wilson
    faixas = np.arange(-30, 31, 3)
    d["faixa"] = pd.cut(d.AtrasoDias, faixas)
    emp = []
    for iv, g in d.groupby("faixa", observed=True):
        n = len(g)
        ph = g.NotaRuim.mean()
        z = 1.96
        den = 1 + z ** 2 / n
        c = (ph + z ** 2 / (2 * n)) / den
        h = z * math.sqrt(ph * (1 - ph) / n + z ** 2 / (4 * n ** 2)) / den
        emp.append(dict(x=r2(iv.mid, 1), p=r2(ph * 100, 2), lo=r2((c - h) * 100, 2), hi=r2((c + h) * 100, 2), n=n))

    out = dict(L=r2(L * 100, 2), U=r2(U * 100, 2), k=r2(k, 4), x0=r2(x0, 2),
               x0_ic=[r2(np.percentile(boots[:, 0], 2.5), 2), r2(np.percentile(boots[:, 0], 97.5), 2)],
               efeito_max_pp=r2(k * (U - L) / 4 * 100, 2),
               efeito_max_ic=[r2(np.percentile(boots[:, 1], 2.5), 2), r2(np.percentile(boots[:, 1], 97.5), 2)],
               grade=grade.tolist(), p=[r2(v * 100, 3) for v in pg], dpdx=[r2(v * 100, 3) for v in dp],
               empirico=emp, n=int(len(d)))
    tabela = pd.DataFrame(dict(AtrasoDias=grade, ProbNotaRuim=pg, EfeitoMarginal=dp))
    return out, tabela


def logit_multivariado(f):
    d = f[(f.Entregue == 1) & f.review_score.notna() & f.Produtos.notna()].copy()
    d["Atrasado"] = (d.AtrasoDias > 0).astype(int)
    d["DiasAtrasoPos"] = d.AtrasoDias.clip(lower=0)
    d["MultiVendedor"] = (d.QtdVendedores > 1).astype(int)
    d["FretePctProduto"] = (d.Frete / d.Produtos * 100).clip(upper=300)
    d["LogValor"] = np.log(d.GMV)
    d["Boleto"] = (d.FormaPagamento == "boleto").astype(int)
    cols = {"Atrasado": "Pedido atrasado (sim/não)", "DiasAtrasoPos": "Dias de atraso (+1 dia)",
            "DiasEntrega": "Tempo total de entrega (+1 dia)", "QtdItens": "Itens no pedido (+1)",
            "MultiVendedor": "Mais de um vendedor", "FretePctProduto": "Frete % do produto (+1 p.p.)",
            "LogValor": "log(valor do pedido)", "Boleto": "Pago com boleto"}
    X = sm.add_constant(d[list(cols)].astype(float))
    m = sm.Logit((d.review_score <= 2).astype(int), X).fit(disp=0)
    ci = m.conf_int()
    en = {"Atrasado": "Late order (yes/no)", "DiasAtrasoPos": "Days of delay (+1 day)",
          "DiasEntrega": "Total delivery time (+1 day)", "QtdItens": "Items in order (+1)",
          "MultiVendedor": "More than one seller", "FretePctProduto": "Freight % of product (+1 pp)",
          "LogValor": "log(order value)", "Boleto": "Paid by boleto"}
    linhas = []
    for c, rot in cols.items():
        linhas.append(dict(variavel=rot, variavel_en=en[c], coef=r2(m.params[c], 4), odds=r2(math.exp(m.params[c]), 3),
                           lo=r2(math.exp(ci.loc[c, 0]), 3), hi=r2(math.exp(ci.loc[c, 1]), 3),
                           p=float(f"{m.pvalues[c]:.3g}")))
    auc = roc_auc_score((d.review_score <= 2).astype(int), m.predict(X))
    return dict(linhas=linhas, auc=r2(auc, 3), pseudo_r2=r2(m.prsquared, 3), n=int(m.nobs))


def testes(f):
    out = []
    ent = f[(f.Entregue == 1) & f.review_score.notna()]
    a = ent[ent.AtrasoDias <= 0].review_score
    b = ent[ent.AtrasoDias > 0].review_score
    U, p = stats.mannwhitneyu(a, b, alternative="two-sided")
    rb = 1 - 2 * U / (len(a) * len(b))  # correlação rank-bisserial
    out.append(dict(teste="Mann-Whitney U", pergunta="A nota muda quando o pedido atrasa?",
                    estatistica=f"U = {U:,.0f}".replace(",", "."), p=float(f"{p:.3g}"),
                    efeito=f"r rank-bisserial = {br(abs(rb))}",
                    conclusao=f"Nota média {br(a.mean())} no prazo vs {br(b.mean())} com atraso",
                    teste_en="Mann-Whitney U", pergunta_en="Does the rating change when the order is late?",
                    estatistica_en=f"U = {U:,.0f}", efeito_en=f"rank-biserial r = {us(abs(rb))}",
                    conclusao_en=f"Average rating {us(a.mean())} on time vs {us(b.mean())} late"))

    tab = pd.crosstab(ent.AtrasoDias > 0, ent.review_score <= 2)
    chi2, p, dof, _ = stats.chi2_contingency(tab)
    V = math.sqrt(chi2 / (tab.values.sum() * (min(tab.shape) - 1)))
    out.append(dict(teste="Qui-quadrado de independência", pergunta="Atraso e nota ruim são independentes?",
                    estatistica=f"χ² = {chi2:,.0f} (gl = {dof})".replace(",", "."), p=float(f"{p:.3g}"),
                    efeito=f"V de Cramér = {br(V)}", conclusao="Associação forte: rejeita-se a independência",
                    teste_en="Chi-square test of independence", pergunta_en="Are delay and bad reviews independent?",
                    estatistica_en=f"χ² = {chi2:,.0f} (df = {dof})", efeito_en=f"Cramér's V = {us(V)}",
                    conclusao_en="Strong association: independence is rejected"))

    e2 = f[f.Entregue == 1].merge(pd.DataFrame([(k, v[1]) for k, v in UF_META.items()], columns=["customer_state", "Regiao"]),
                                  on="customer_state")
    grupos = [g.DiasEntrega.dropna().values for _, g in e2.groupby("Regiao")]
    H, p = stats.kruskal(*grupos)
    eps2 = (H - len(grupos) + 1) / (len(e2) - len(grupos))
    med = e2.groupby("Regiao").DiasEntrega.median().sort_values()
    out.append(dict(teste="Kruskal-Wallis", pergunta="O prazo de entrega difere entre regiões?",
                    estatistica=f"H = {H:,.0f}".replace(",", "."), p=float(f"{p:.3g}"),
                    efeito=f"ε² = {br(eps2)}",
                    conclusao=f"Mediana de {br(med.iloc[0], 1)} dias ({med.index[0]}) a {br(med.iloc[-1], 1)} dias ({med.index[-1]})",
                    teste_en="Kruskal-Wallis", pergunta_en="Does delivery time differ across regions?",
                    estatistica_en=f"H = {H:,.0f}", efeito_en=f"ε² = {us(eps2)}",
                    conclusao_en=f"Median from {us(med.iloc[0], 1)} days ({REGIAO_EN[med.index[0]]}) to {us(med.iloc[-1], 1)} days ({REGIAO_EN[med.index[-1]]})"))

    v = f[f.Valido == 1]
    m = v.order_purchase_timestamp
    t17 = v[(m >= "2017-01-01") & (m <= "2017-08-31 23:59:59")].GMV.dropna().values
    t18 = v[(m >= "2018-01-01") & (m <= FIM_SERIE)].GMV.dropna().values
    tstat, p = stats.ttest_ind(t18, t17, equal_var=False)
    bs = [RNG.choice(t18, len(t18)).mean() - RNG.choice(t17, len(t17)).mean() for _ in range(2000)]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    out.append(dict(teste="t de Welch + bootstrap", pergunta="O ticket médio de 2018 é diferente do de 2017?",
                    estatistica=f"t = {br(tstat)}", p=float(f"{p:.3g}"),
                    efeito=f"Δ = R$ {br(t18.mean() - t17.mean())} (IC95% {br(lo)} a {br(hi)})",
                    conclusao=f"Ticket R$ {br(t17.mean())} → R$ {br(t18.mean())} (jan–ago): diferença não significativa",
                    teste_en="Welch's t + bootstrap", pergunta_en="Is the 2018 average order value different from 2017?",
                    estatistica_en=f"t = {us(tstat)}", efeito_en=f"Δ = R$ {us(t18.mean() - t17.mean())} (95% CI {us(lo)} to {us(hi)})",
                    conclusao_en=f"AOV R$ {us(t17.mean())} → R$ {us(t18.mean())} (Jan–Aug): not significant"))

    # Normalidade do log do ticket (log-normal?)
    lt = np.log(v.GMV[v.GMV > 0].sample(5000, random_state=SEED))
    ks = stats.kstest((lt - lt.mean()) / lt.std(), "norm")
    out.append(dict(teste="Kolmogorov-Smirnov", pergunta="O ticket segue uma distribuição log-normal?",
                    estatistica=f"D = {br(ks.statistic, 3)}", p=float(f"{ks.pvalue:.3g}"),
                    efeito=f"assimetria do log = {br(stats.skew(lt))}",
                    conclusao="Próximo de log-normal, mas com cauda pesada (KS rejeita em n grande)",
                    teste_en="Kolmogorov-Smirnov", pergunta_en="Does order value follow a log-normal distribution?",
                    estatistica_en=f"D = {us(ks.statistic, 3)}", efeito_en=f"skewness of log = {us(stats.skew(lt))}",
                    conclusao_en="Close to log-normal, but heavy-tailed (KS rejects at large n)"))
    return out


def kaplan_meier(f):
    """S(t) = Π (1 - d_i / n_i). Evento = entrega; pedidos ainda em trânsito são censurados no corte da base."""
    corte = f.order_purchase_timestamp.max()
    d = f[(f.Valido == 1)].copy()
    d["T"] = np.where(d.Entregue == 1, d.DiasEntrega, (corte - d.order_purchase_timestamp).dt.total_seconds() / 86400)
    d["E"] = d.Entregue
    d = d.merge(pd.DataFrame([(k, v[1]) for k, v in UF_META.items()], columns=["customer_state", "Regiao"]),
                on="customer_state")
    d = d[d["T"].notna() & (d["T"] >= 0)]
    out, linhas = {}, []
    grade = np.arange(0, 61)
    for reg, g in d.groupby("Regiao"):
        T = np.floor(g["T"].values).astype(int)
        E = g["E"].values
        S, s = [], 1.0
        n_risco = len(T)
        cont = pd.DataFrame(dict(T=T, E=E)).groupby("T").agg(d=("E", "sum"), c=("E", "size"))
        surv = {}
        for tt, row in cont.iterrows():
            if n_risco > 0:
                s *= (1 - row.d / n_risco)
            surv[tt] = s
            n_risco -= row.c
        last = 1.0
        for tt in grade:
            if tt in surv:
                last = surv[tt]
            S.append(last)
        mediana = int(next((tt for tt in grade if S[tt] <= 0.5), 60))
        p90 = int(next((tt for tt in grade if S[tt] <= 0.1), 60))
        out[reg] = dict(S=[r2(v * 100, 2) for v in S], mediana=mediana, p90=p90, n=int(len(g)))
        linhas += [dict(Regiao=reg, Dia=int(tt), Sobrevivencia=S[tt]) for tt in grade]
    return dict(grade=grade.tolist(), regioes=out), pd.DataFrame(linhas)


def modelo_frete(it):
    d = it[(it.order_status != "canceled") & (it.freight_value > 0) & (it.PesoKg > 0) & (it.VolumeLitros > 0)].dropna(
        subset=["DistanciaKm"]).copy()
    d["lnF"] = np.log(d.freight_value)
    d["lnPeso"] = np.log(d.PesoKg)
    d["lnVol"] = np.log(d.VolumeLitros)
    d["lnDist"] = np.log1p(d.DistanciaKm / 100)
    X = sm.add_constant(d[["lnPeso", "lnVol", "lnDist", "MesmaUF"]])
    m = sm.OLS(d.lnF, X).fit(cov_type="HC3")
    b = m.params
    smear = np.mean(np.exp(m.resid))  # correção de Duan para retransformar log
    med_peso, med_vol, med_dist = d.PesoKg.median(), d.VolumeLitros.median(), d[d.MesmaUF == 0].DistanciaKm.median()

    def F(peso, vol, dist, mesma=0):
        return smear * np.exp(b.const + b.lnPeso * np.log(peso) + b.lnVol * np.log(vol)
                              + b.lnDist * np.log1p(dist / 100) + b.MesmaUF * mesma)

    F0 = F(med_peso, med_vol, med_dist)
    dF_dpeso = b.lnPeso * F0 / med_peso                     # ∂F/∂peso (R$ por kg)
    dF_ddist = b.lnDist * F0 / (100 + med_dist) * 100       # ∂F/∂dist (R$ por +100 km) — regra da cadeia
    pesos = np.round(np.geomspace(0.1, 30, 40), 3)
    curvas = {f"{dist} km": [r2(F(p, med_vol, dist)) for p in pesos] for dist in (300, 1000, 2500)}
    coef = [dict(termo=n, coef=r2(b[c], 4), se=r2(m.bse[c], 4), p=float(f"{m.pvalues[c]:.3g}"))
            for c, n in [("lnPeso", "ln(peso)"), ("lnVol", "ln(volume)"), ("lnDist", "ln(1 + dist/100)"),
                         ("MesmaUF", "Mesma UF")]]
    return dict(r2=r2(m.rsquared, 3), n=int(m.nobs), coef=coef, F0=r2(F0), peso_med=r2(med_peso, 3),
                vol_med=r2(med_vol, 2), dist_med=r2(med_dist, 0), dF_dpeso=r2(dF_dpeso, 2),
                dF_ddist=r2(dF_ddist, 2), elast_peso=r2(b.lnPeso, 3), elast_vol=r2(b.lnVol, 3),
                pesos=pesos.tolist(), curvas=curvas)


def lorenz_gini(it):
    v = it[~it.order_status.isin(STATUS_INVALIDOS)]
    rec = np.sort(v.groupby("seller_id").price.sum().values)
    cum = np.concatenate([[0], np.cumsum(rec) / rec.sum()])
    xs = np.linspace(0, 1, len(cum))
    area = np.trapezoid(cum, xs)                      # ∫ L(x) dx
    gini = 1 - 2 * area
    top10 = rec[::-1][: max(1, len(rec) // 10)].sum() / rec.sum() * 100
    top1 = rec[::-1][: max(1, len(rec) // 100)].sum() / rec.sum() * 100
    idx = np.unique(np.round(np.linspace(0, len(cum) - 1, 101)).astype(int))
    tabela = pd.DataFrame(dict(PctVendedores=xs[idx], PctReceita=cum[idx]))
    return dict(x=[r2(x * 100, 1) for x in xs[idx]], L=[r2(c * 100, 2) for c in cum[idx]],
                gini=r2(gini, 3), area=r2(area, 4), top10=r2(top10, 1), top1=r2(top1, 1),
                vendedores=int(len(rec))), tabela


def rfm_kmeans(f):
    v = f[(f.Valido == 1) & (f.order_purchase_timestamp <= FIM_SERIE)]
    ref = FIM_SERIE.normalize() + pd.Timedelta(days=1)
    r = v.groupby("customer_unique_id").agg(R=("order_purchase_timestamp", lambda s: (ref - s.max()).days),
                                            F=("order_id", "nunique"), M=("GMV", "sum"))
    r = r[r.M > 0]
    Z = StandardScaler().fit_transform(np.column_stack([r.R, np.log1p(r.F), np.log(r.M)]))
    samp = RNG.choice(len(Z), 8000, replace=False)
    sil = {}
    for k in range(3, 7):
        km = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(Z)
        sil[k] = silhouette_score(Z[samp], km.labels_[samp])
    k_best = 4 if sil[4] >= max(sil.values()) - 0.03 else max(sil, key=sil.get)  # 4 = interpretável
    km = KMeans(n_clusters=k_best, n_init=10, random_state=SEED).fit(Z)
    r["cluster"] = km.labels_
    g = r.groupby("cluster").agg(clientes=("R", "size"), R=("R", "mean"), F=("F", "mean"), M=("M", "mean"),
                                 receita=("M", "sum"))
    g["pct_clientes"] = g.clientes / g.clientes.sum() * 100
    g["pct_receita"] = g.receita / g.receita.sum() * 100

    # nomeia pelos centróides
    nomes = {}
    rec_med = g.R.median()
    for c, row in g.iterrows():
        if row.F > 1.5:
            nomes[c] = "Recorrentes"
        elif row.M >= g.M.max() * 0.999 or (row.M > g.M.median() * 1.6):
            nomes[c] = "Alto valor"
        elif row.R <= rec_med:
            nomes[c] = "Novos / recentes"
        else:
            nomes[c] = "Hibernando"
    # garante nomes únicos
    vistos = {}
    for c in g.index:
        n = nomes[c]
        if n in vistos.values():
            nomes[c] = n + (" (antigos)" if g.loc[c, "R"] > rec_med else " (recentes)")
        vistos[c] = nomes[c]
    g["segmento"] = g.index.map(nomes)
    seg_en = {"Alto valor": "High value", "Hibernando": "Hibernating", "Novos / recentes": "New / recent",
              "Recorrentes": "Repeat buyers"}
    traduz = lambda n: next((v + n[len(k):].replace("(antigos)", "(older)").replace("(recentes)", "(recent)")
                             for k, v in seg_en.items() if n.startswith(k)), n)
    segs = [dict(segmento=row.segmento, segmento_en=traduz(row.segmento), clientes=int(row.clientes), R=r2(row.R, 0), F=r2(row.F, 2),
                 M=r2(row.M), pct_clientes=r2(row.pct_clientes, 1), pct_receita=r2(row.pct_receita, 1))
            for _, row in g.sort_values("pct_receita", ascending=False).iterrows()]
    taxa_recompra = (r.F > 1).mean() * 100
    tabela = r.reset_index().rename(columns={"customer_unique_id": "ClienteUnicoID", "R": "RecenciaDias",
                                             "F": "Frequencia", "M": "Monetario"})
    tabela["Segmento"] = tabela.cluster.map(nomes)
    return dict(segmentos=segs, k=k_best, silhueta={int(k): r2(s, 3) for k, s in sil.items()},
                recompra=r2(taxa_recompra, 2), clientes=int(len(r))), tabela.drop(columns="cluster")


def sazonalidade_anomalias(f):
    v = f[(f.Valido == 1) & (f.order_purchase_timestamp >= INICIO_SERIE) & (f.order_purchase_timestamp <= FIM_SERIE)]
    dias = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
    hm = v.groupby([v.order_purchase_timestamp.dt.dayofweek, v.order_purchase_timestamp.dt.hour]).size()
    heat = [[int(dw), int(h), int(n)] for (dw, h), n in hm.items()]
    daily = v.groupby(v.DataCompra).size().asfreq("D", fill_value=0)
    med = daily.rolling(29, center=True, min_periods=10).median()
    mad = (daily - med).abs().rolling(29, center=True, min_periods=10).median()
    z = 0.6745 * (daily - med) / mad.replace(0, np.nan)
    anom = z[z.abs() > 3.5].sort_values(key=abs, ascending=False)
    lista = [dict(data=d.strftime("%Y-%m-%d"), pedidos=int(daily[d]), esperado=r2(med[d], 0), z=r2(z[d], 1))
             for d in anom.index[:8]]
    return dict(dias=dias, dias_en=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], heat=heat, daily_datas=list(daily.index.strftime("%Y-%m-%d")),
                daily=[int(x) for x in daily.values], daily_med=[r2(x, 1) for x in med.values],
                anomalias=lista, flags=[d.strftime("%Y-%m-%d") for d in anom.index])


def por_uf(f):
    v = f[f.Valido == 1]
    g = v.groupby("customer_state")
    df = pd.DataFrame(dict(gmv=g.GMV.sum(), pedidos=g.size(), ticket=g.GMV.mean(),
                           dias=g.DiasEntrega.mean(), nota=g.review_score.mean(),
                           atraso=g.apply(lambda d: (d.AtrasoDias > 0).sum() / max(d.Entregue.sum(), 1) * 100,
                                          include_groups=False),
                           frete_pct=g.Frete.sum() / g.Produtos.sum() * 100))
    out = []
    for uf, row in df.iterrows():
        meta = UF_META[uf]
        out.append(dict(uf=uf, nome=meta[0], regiao=meta[1], x=meta[4], y=meta[5], gmv=r2(row.gmv),
                        pedidos=int(row.pedidos), ticket=r2(row.ticket), dias=r2(row.dias, 1),
                        nota=r2(row.nota, 2), atraso=r2(row.atraso, 1), frete_pct=r2(row.frete_pct, 1)))
    return out


def por_categoria(it, f):
    v = it[~it.order_status.isin(STATUS_INVALIDOS)].merge(
        f[["order_id", "review_score", "AtrasoDias", "Entregue"]], on="order_id", how="left")
    g = v.groupby("Categoria")
    en = g.CategoriaEN.first()
    df = pd.DataFrame(dict(receita=g.price.sum(), itens=g.size(), pedidos=g.order_id.nunique(),
                           nota=g.review_score.mean(), preco=g.price.mean(),
                           frete_pct=g.freight_value.sum() / g.price.sum() * 100)).sort_values("receita", ascending=False)
    total = df.receita.sum()
    df["pct"] = df.receita / total * 100
    df["pct_acum"] = df.pct.cumsum()
    top = df.head(15)
    return [dict(categoria=c, categoria_en=en[c], receita=r2(row.receita), pedidos=int(row.pedidos), nota=r2(row.nota, 2),
                 preco=r2(row.preco), frete_pct=r2(row.frete_pct, 1), pct=r2(row.pct, 1),
                 pct_acum=r2(row.pct_acum, 1)) for c, row in top.iterrows()], int(len(df))


def spearman(f):
    d = f[(f.Entregue == 1)][["GMV", "Frete", "DiasEntrega", "AtrasoDias", "review_score", "Parcelas",
                              "QtdItens", "DistanciaKm"]].dropna()
    rot = ["Valor", "Frete", "Dias entrega", "Atraso", "Nota", "Parcelas", "Itens", "Distância"]
    c = d.corr(method="spearman").values
    return dict(rotulos=rot, rotulos_en=["Value", "Freight", "Delivery days", "Delay", "Rating", "Installments",
                                          "Items", "Distance"], matriz=[[r2(x, 2) for x in linha] for linha in c], n=int(len(d)))


def pagamentos(f):
    v = f[f.Valido == 1]
    mix = v.FormaPagamento.value_counts(normalize=True) * 100
    nomes = {"credit_card": "Cartão de crédito", "boleto": "Boleto", "voucher": "Voucher", "debit_card": "Débito"}
    # elasticidade das parcelas ao valor: ln(parcelas) = a + b ln(valor)
    c = v[(v.FormaPagamento == "credit_card") & (v.Parcelas >= 1) & (v.GMV > 0)]
    b, a = np.polyfit(np.log(c.GMV), np.log(c.Parcelas), 1)
    en = {"credit_card": "Credit card", "boleto": "Boleto (bank slip)", "voucher": "Voucher", "debit_card": "Debit card"}
    return dict(mix=[dict(forma=nomes.get(k, k), forma_en=en.get(k, k), pct=r2(p, 1)) for k, p in mix.items() if k in nomes],
                elast_parcelas=r2(b, 3))


def embutir_no_html(html: Path, payload: str):
    """Embute o JSON no index.html (entre os marcadores <!--DADOS-->) para o dashboard abrir sem servidor."""
    if not html.exists():
        return
    txt = html.read_text(encoding="utf-8")
    ini, fim = "<!--DADOS-->", "<!--/DADOS-->"
    i, j = txt.find(ini), txt.find(fim)
    if i < 0 or j < 0:
        return
    seguro = payload.replace("</", "<\\/")
    bloco = f'{ini}<script id="dados" type="application/json">{seguro}</script>{fim}'
    html.write_text(txt[:i] + bloco + txt[j + len(fim):], encoding="utf-8")


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True, type=Path, help="pasta com os CSVs originais da Olist")
    ap.add_argument("--out", default=Path(__file__).resolve().parents[1] / "data" / "processed", type=Path)
    ap.add_argument("--json", default=Path(__file__).resolve().parents[1] / "docs" / "data.json", type=Path)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    print("» carregando CSVs…")
    tabelas = carregar(a.raw)
    modelo, f, it = montar_modelo(tabelas)

    print("» análises…")
    logi, t_logi = curva_logistica(f)
    risco, t_risco = risco_atraso(f)
    km, t_km = kaplan_meier(f)
    lor, t_lor = lorenz_gini(it)
    rfm, t_rfm = rfm_kmeans(f)
    cats, n_cats = por_categoria(it, f)
    mensal = serie_mensal(f)

    dados = dict(
        gerado_em=pd.Timestamp.now().strftime("%Y-%m-%d"),
        periodo=dict(inicio="2016-09-04", fim="2018-10-17", serie_inicio="2017-01", serie_fim="2018-08"),
        kpis=kpis(f),
        mensal=dict(meses=list(mensal.index), **{c: [r2(x, 3 if c == "crescimento_log" else 2) for x in mensal[c]]
                                                 for c in mensal.columns}),
        logistica=logi, risco=risco, logit=logit_multivariado(f), testes=testes(f), km=km,
        frete=modelo_frete(it), lorenz=lor, rfm=rfm, sazonal=sazonalidade_anomalias(f),
        ufs=por_uf(f), categorias=cats, n_categorias=n_cats, spearman=spearman(f), pagamentos=pagamentos(f),
        totais=dict(pedidos=int(len(f)), clientes=int(f.customer_unique_id.nunique()),
                    vendedores=int(it.seller_id.nunique()), produtos=int(it.product_id.nunique())),
    )

    print("» gravando saídas…")
    a.json.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    a.json.write_text(payload, encoding="utf-8")
    embutir_no_html(a.json.parent / "index.html", payload)

    for nome, df in modelo.items():
        df.to_csv(a.out / f"{nome}.csv", index=False, encoding="utf-8", float_format="%.4f", date_format="%Y-%m-%d")
    t_logi.to_csv(a.out / "aCurvaLogistica.csv", index=False, float_format="%.6f")
    t_risco.to_csv(a.out / "aRiscoAtraso.csv", index=False, float_format="%.6f")
    t_km.to_csv(a.out / "aKaplanMeier.csv", index=False, float_format="%.6f")
    t_lor.to_csv(a.out / "aLorenz.csv", index=False, float_format="%.6f")
    t_rfm.to_csv(a.out / "aRFM.csv", index=False, float_format="%.2f")
    params = [("Logistica_K_mil", logi["K"]), ("Logistica_r", logi["r"]), ("Logistica_t0", logi["t0"]),
              ("Logistica_R2", logi["r2"]),
              ("Risco_L", risco["L"]), ("Risco_U", risco["U"]), ("Risco_k", risco["k"]), ("Risco_x0", risco["x0"]),
              ("Gini_Vendedores", lor["gini"]), ("Frete_R2", dados["frete"]["r2"]),
              ("Frete_dF_dPeso", dados["frete"]["dF_dpeso"]), ("Frete_dF_dDist100km", dados["frete"]["dF_ddist"]),
              ("RFM_Recompra_pct", rfm["recompra"])]
    pd.DataFrame(params, columns=["Parametro", "Valor"]).to_csv(a.out / "aParametros.csv", index=False)
    pd.DataFrame(dados["testes"])[["teste", "pergunta", "estatistica", "p", "efeito", "conclusao"]].to_csv(
        a.out / "aTestesHipotese.csv", index=False)
    pd.DataFrame(dados["logit"]["linhas"])[["variavel", "coef", "odds", "lo", "hi", "p"]].to_csv(
        a.out / "aLogitOddsRatio.csv", index=False)
    print("ok ✔")


if __name__ == "__main__":
    main()
