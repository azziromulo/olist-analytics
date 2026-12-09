# Olist Analytics · cálculo diferencial e estatística avançada no e-commerce brasileiro

🇧🇷 Português · [🇺🇸 English](#english)

Dashboard de portfólio construído sobre os ~100 mil pedidos reais (anonimizados) da Olist, de 2016 a 2018. O projeto vai além dos KPIs: usa **derivadas** para medir a velocidade e a aceleração do crescimento, o **efeito marginal** de cada dia de atraso na nota do cliente, **derivadas parciais** do frete, **integrais numéricas** para o índice de Gini, **análise de sobrevivência**, **regressão logística**, **K-Means** e **testes de hipótese**.

O mesmo conteúdo está disponível em duas versões:

| Versão | Onde | O que tem |
|---|---|---|
| **Dashboard HTML** | [`docs/index.html`](docs/index.html) · GitHub Pages | 7 seções interativas (ECharts + KaTeX), **PT/EN** (botão no menu ou `?lang=en`), tema escuro/claro, equações renderizadas |
| **Power BI (.pbip)** | [`powerbi/OlistAnalytics.pbip`](powerbi/) | Modelo estrela em TMDL, 84 medidas DAX (incluindo derivadas, integral e Gini em DAX), 4 páginas, tema próprio |

> 🔗 **Ver online:** `https://azziromulo.github.io/olist-analytics/` · em inglês: `https://azziromulo.github.io/olist-analytics/?lang=en` (após ativar o GitHub Pages, veja abaixo)

![Visão geral](docs/img/preview-visao-geral.png)

---

## Principais achados

| Pergunta | Método | Resposta |
|---|---|---|
| Quando a Olist cresceu mais rápido? | Curva logística, R″(t) = 0 | Na semana de **04/08/2017**, ganhando ~R$ 3,7 mil de receita semanal a cada semana. Em ago/2018 já operava a **93,9 %** do teto estimado (K ≈ R$ 297 mil/semana). |
| Quanto custa, em nota, cada dia de atraso? | Logística de 4 parâmetros (MLE) e derivada dp/dx | Antecipar quase não ajuda (9,4 % de notas ruins). O pior ponto é o **3,7º dia de atraso**: cada dia extra soma **+14,4 p.p.** de chance de nota 1–2 (IC 95 %: 12,9–16,0). O teto é 80 %. |
| O que mais pesa na nota ruim? | Regressão logística multivariada | Pedido atrasado: odds **5,1×**. Mais de um vendedor no pedido: odds **5,6×**, mesmo controlando o atraso. AUC 0,74. |
| Quanto tempo o Brasil espera? | Kaplan-Meier por região | Mediana de **8 dias** no Sudeste contra **20 dias** no Norte (Kruskal-Wallis, ε² = 0,15). |
| O que encarece o frete? | Modelo log-log e derivadas parciais | No item mediano, ∂F/∂peso = **R$ 4,82 por kg** e ∂F/∂distância = **R$ 1,04 por 100 km**. |
| A receita é concentrada? | Curva de Lorenz e integral | Gini dos vendedores = **0,791**: os 10 % maiores fazem 67 % da receita. |
| O cliente volta? | RFM + K-Means | Só **3 %** recompram. O segmento "Alto valor" tem 30 % dos clientes e 58 % da receita. |
| O ticket subiu em 2018? | t de Welch + bootstrap | Não: +R$ 2,07 (IC 95 % −1,37 a 5,34; p = 0,24). O crescimento veio de volume. |

![Cálculo diferencial](docs/img/preview-calculo.png)

## Métodos

**Crescimento logístico e derivadas** (ajuste robusto com perda soft-L1 na receita semanal):

$$R(t)=\frac{K}{1+e^{-r(t-t_0)}},\qquad R'(t)=rR\left(1-\frac{R}{K}\right),\qquad R''(t)=rR'\left(1-\frac{2R}{K}\right)$$

O ponto de inflexão $t_0$ é onde $R''(t)=0$, e a velocidade máxima é $R'(t_0)=rK/4$. A derivada analítica é comparada com a derivada numérica (diferença central da média móvel de 13 semanas). No Power BI, as mesmas ideias aparecem em DAX como diferenças finitas (Δ1 ≈ R′, Δ2 ≈ R″), taxa contínua $\ln(R_t/R_{t-1})$ e a integral da curva por soma de Riemann.

**Efeito marginal do atraso** (máxima verossimilhança, IC por bootstrap):

$$p(x)=L+\frac{U-L}{1+e^{-k(x-x_0)}},\qquad \frac{dp}{dx}=\frac{k(p-L)(U-p)}{U-L},\qquad \max\frac{dp}{dx}=\frac{k(U-L)}{4}$$

**Frete** (OLS com erros robustos HC3, retransformação de Duan):

$$\ln F=\beta_0+\beta_1\ln P+\beta_2\ln V+\beta_3\ln\left(1+\tfrac{d}{100}\right)+\beta_4U,\qquad \frac{\partial F}{\partial P}=\beta_1\frac{F}{P},\qquad \frac{\partial F}{\partial d}=\beta_3\frac{F}{100+d}$$

**Gini** pela integral da curva de Lorenz (regra do trapézio): $G = 1-2\int_0^1 L(x)\,dx$. Em DAX, também como $G=\frac{2\sum i\,x_i}{n\sum x_i}-\frac{n+1}{n}$, dinâmico por filtro.

**Também:** Kaplan-Meier $\hat S(t)=\prod_{t_i\le t}(1-d_i/n_i)$, Mann-Whitney (r rank-bisserial), qui-quadrado (V de Cramér), Kruskal-Wallis (ε²), Kolmogorov-Smirnov, correlação de Spearman, z-score robusto (MAD) para anomalias, elasticidade parcelas × valor.

## Estrutura

```
olist-analytics/
├── analysis/
│   ├── olist_analise.py      # ETL + estatística + cálculo → data/processed e docs/data.json
│   └── requirements.txt
├── data/processed/           # modelo estrela (f*, d*) e saídas analíticas (a*) em CSV
├── docs/                     # GitHub Pages
│   ├── index.html            # dashboard (dados embutidos, abre sem servidor)
│   ├── data.json
│   └── img/
└── powerbi/
    ├── OlistAnalytics.pbip
    ├── OlistAnalytics.SemanticModel/   # TMDL: tabelas, relacionamentos, medidas
    ├── OlistAnalytics.Report/          # PBIR: 4 páginas, tema OlistDark
    ├── MEDIDAS_DAX.md                  # todas as medidas documentadas
    └── tema_olist_dark.json
```

## Como reproduzir

```bash
# 1. Dados brutos (8 CSVs da Olist)
git clone https://github.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist data/raw

# 2. Ambiente
pip install -r analysis/requirements.txt

# 3. Pipeline (≈1 min): gera data/processed/*.csv, docs/data.json e atualiza docs/index.html
python analysis/olist_analise.py --raw data/raw/files
```

## Power BI

1. Abra `powerbi/OlistAnalytics.pbip` no Power BI Desktop (versão recente; se ele pedir, ative em *Opções › Recursos em versão prévia* o formato PBIP/PBIR).
2. O parâmetro **PastaDados** aponta para os CSVs deste repositório no GitHub (`raw.githubusercontent.com/azziromulo/olist-analytics/main/data/processed`). Para usar a cópia local, vá em *Transformar dados › Editar parâmetros* e informe a pasta, por exemplo `C:\olist-analytics\data\processed`.
3. Clique em **Atualizar**. Na primeira vez, escolha acesso **Anônimo** para o GitHub.

Páginas: **Visão geral** (KPIs com seta ▲ verde / ▼ vermelha vs ano anterior), **Crescimento e cálculo**, **Satisfação e atraso** (com simulador what-if de dias de atraso) e **Logística e clientes**.

Valores de conferência após o refresh: Receita jan–ago/2018 = R$ 8.593.138 · Pedidos = 53.531 · Gini (DAX) = 0,791 · Pearson atraso × nota = −0,269.

## GitHub Pages

*Settings › Pages › Deploy from a branch › `main` / `docs`*. O dashboard fica em `https://<usuario>.github.io/olist-analytics/`.

## Créditos

Dados: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (CC BY-NC-SA 4.0), espelhado em [spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist](https://github.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist).
Análise e visualização: **Romulo Azzi** · [github.com/azziromulo](https://github.com/azziromulo)

---

## English

**Olist Analytics · differential calculus and advanced statistics in Brazilian e-commerce.** A portfolio dashboard built on ~100,000 real (anonymized) Olist orders from 2016 to 2018. It goes beyond KPIs: **derivatives** measure the speed and acceleration of growth, the **marginal effect** of each day of delay on customer ratings, **partial derivatives** of freight, **numerical integration** for the Gini index, plus **survival analysis**, **logistic regression**, **K-Means** and **hypothesis tests**.

- **HTML dashboard** ([`docs/index.html`](docs/index.html)): 7 interactive sections in Portuguese and English (toggle in the menu, or open with `?lang=en`), dark/light theme, rendered equations. Live at `https://azziromulo.github.io/olist-analytics/?lang=en` once GitHub Pages is on.
- **Power BI** ([`powerbi/OlistAnalytics.pbip`](powerbi/)): star schema in TMDL, 84 DAX measures (derivatives as finite differences, Riemann-sum integral, Gini and Pearson correlation in DAX), 4 report pages, custom dark theme. The report labels are in Portuguese.

![Overview (English)](docs/img/preview-overview-en.png)

### Key findings

| Question | Method | Answer |
|---|---|---|
| When did Olist grow fastest? | Logistic curve, R″(t) = 0 | Week of **Aug 4, 2017**, adding ~R$ 3.7K of weekly revenue every week. By Aug 2018 it ran at **93.9%** of the estimated ceiling (K ≈ R$ 297K/week). |
| What does each day of delay cost in ratings? | 4-parameter logistic (MLE) and its derivative dp/dx | Early delivery barely helps (9.4% bad reviews). The worst point is **day 3.7 of delay**: each extra day adds **+14.4 pp** to the chance of a 1–2 star review (95% CI 12.9–16.0). Ceiling: 80%. |
| What drives bad reviews? | Multivariate logistic regression | Late order: odds **5.1×**. More than one seller in the order: odds **5.6×**, even controlling for delay. AUC 0.74. |
| How long does Brazil wait? | Kaplan-Meier by region | Median of **8 days** in the Southeast vs **20 days** in the North (Kruskal-Wallis, ε² = 0.15). |
| What makes freight expensive? | Log-log model and partial derivatives | At the median item, ∂F/∂weight = **R$ 4.82 per kg** and ∂F/∂distance = **R$ 1.04 per 100 km**. |
| Is revenue concentrated? | Lorenz curve and integral | Seller Gini = **0.791**: the top 10% generate 67% of revenue. |
| Do customers come back? | RFM + K-Means | Only **3%** buy again. The "High value" segment holds 30% of customers and 58% of revenue. |
| Did order value rise in 2018? | Welch's t + bootstrap | No: +R$ 2.07 (95% CI −1.37 to 5.34; p = 0.24). Growth came from volume. |

### Run it

```bash
git clone https://github.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist data/raw
pip install -r analysis/requirements.txt
python analysis/olist_analise.py --raw data/raw/files
```

For Power BI, open `powerbi/OlistAnalytics.pbip`, point the **PastaDados** parameter to this repo's raw URL (default) or to your local `data/processed` folder, and refresh (choose **Anonymous** access for GitHub).

Data: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (CC BY-NC-SA 4.0). Analysis and visualization: **Romulo Azzi** · [github.com/azziromulo](https://github.com/azziromulo)
