# Medidas DAX · Olist Analytics

Gerado a partir do modelo semântico (`_Medidas`).

## 1. KPIs

### Receita (GMV)

GMV = preço dos itens + frete, apenas pedidos válidos (exclui cancelados e indisponíveis).

```dax
Receita (GMV) =
CALCULATE ( SUM ( fPedidos[GMV] ), fPedidos[Valido] = 1 )
```

### Receita Produtos

Soma do preço dos itens (sem frete).

```dax
Receita Produtos =
CALCULATE ( SUM ( fItens[Preco] ), fItens[Valido] = 1 )
```

### Pedidos

```dax
Pedidos =
CALCULATE ( COUNTROWS ( fPedidos ), fPedidos[Valido] = 1 )
```

### Ticket Médio

```dax
Ticket Médio =
DIVIDE ( [Receita (GMV)], [Pedidos] )
```

### Clientes Únicos

```dax
Clientes Únicos =
CALCULATE ( DISTINCTCOUNT ( fPedidos[ClienteUnicoID] ), fPedidos[Valido] = 1 )
```

### Nota Média

```dax
Nota Média =
CALCULATE ( AVERAGE ( fPedidos[Nota] ), fPedidos[Valido] = 1 )
```

### % Nota Ruim

Participação de avaliações com 1 ou 2 estrelas.

```dax
% Nota Ruim =
CALCULATE ( AVERAGE ( fPedidos[NotaRuim] ), fPedidos[Valido] = 1 )
```

### % No Prazo

Entregas com data real ≤ data estimada.

```dax
% No Prazo =
CALCULATE ( AVERAGE ( fPedidos[NoPrazo] ), fPedidos[Entregue] = 1 )
```

### Prazo Médio (dias)

```dax
Prazo Médio (dias) =
CALCULATE ( AVERAGE ( fPedidos[DiasEntrega] ), fPedidos[Entregue] = 1 )
```

### Frete % Produtos

```dax
Frete % Produtos =
DIVIDE (
    CALCULATE ( SUM ( fPedidos[Frete] ), fPedidos[Valido] = 1 ),
    CALCULATE ( SUM ( fPedidos[Produtos] ), fPedidos[Valido] = 1 )
)
```

## 2. Comparativo Y-1

### Receita (GMV) PY

Receita (GMV) no mesmo período do ano anterior.

```dax
Receita (GMV) PY =
CALCULATE ( [Receita (GMV)], SAMEPERIODLASTYEAR ( dCalendario[Data] ) )
```

### Pedidos PY

Pedidos no mesmo período do ano anterior.

```dax
Pedidos PY =
CALCULATE ( [Pedidos], SAMEPERIODLASTYEAR ( dCalendario[Data] ) )
```

### Ticket Médio PY

Ticket Médio no mesmo período do ano anterior.

```dax
Ticket Médio PY =
CALCULATE ( [Ticket Médio], SAMEPERIODLASTYEAR ( dCalendario[Data] ) )
```

### Nota Média PY

Nota Média no mesmo período do ano anterior.

```dax
Nota Média PY =
CALCULATE ( [Nota Média], SAMEPERIODLASTYEAR ( dCalendario[Data] ) )
```

### % No Prazo PY

% No Prazo no mesmo período do ano anterior.

```dax
% No Prazo PY =
CALCULATE ( [% No Prazo], SAMEPERIODLASTYEAR ( dCalendario[Data] ) )
```

### Receita Δ% YoY

```dax
Receita Δ% YoY =
DIVIDE ( [Receita (GMV)] - [Receita (GMV) PY], [Receita (GMV) PY] )
```

### Seta Receita

Seta para cima (verde) quando positivo, para baixo (vermelha) quando negativo.

```dax
Seta Receita =
VAR d = [Receita Δ% YoY]
RETURN
    IF ( ISBLANK ( d ), BLANK (), IF ( d >= 0, "▲ ", "▼ " ) & FORMAT ( d, "+0.0%;-0.0%;0.0%" ) & " vs ano anterior" )
```

### Cor Receita

Cor da seta para formatação condicional.

```dax
Cor Receita =
IF ( [Receita Δ% YoY] >= 0, "#53C556", "#EB6263" )
```

### Pedidos Δ% YoY

```dax
Pedidos Δ% YoY =
DIVIDE ( [Pedidos] - [Pedidos PY], [Pedidos PY] )
```

### Seta Pedidos

Seta para cima (verde) quando positivo, para baixo (vermelha) quando negativo.

```dax
Seta Pedidos =
VAR d = [Pedidos Δ% YoY]
RETURN
    IF ( ISBLANK ( d ), BLANK (), IF ( d >= 0, "▲ ", "▼ " ) & FORMAT ( d, "+0.0%;-0.0%;0.0%" ) & " vs ano anterior" )
```

### Cor Pedidos

Cor da seta para formatação condicional.

```dax
Cor Pedidos =
IF ( [Pedidos Δ% YoY] >= 0, "#53C556", "#EB6263" )
```

### Ticket Δ% YoY

```dax
Ticket Δ% YoY =
DIVIDE ( [Ticket Médio] - [Ticket Médio PY], [Ticket Médio PY] )
```

### Seta Ticket

Seta para cima (verde) quando positivo, para baixo (vermelha) quando negativo.

```dax
Seta Ticket =
VAR d = [Ticket Δ% YoY]
RETURN
    IF ( ISBLANK ( d ), BLANK (), IF ( d >= 0, "▲ ", "▼ " ) & FORMAT ( d, "+0.0%;-0.0%;0.0%" ) & " vs ano anterior" )
```

### Cor Ticket

Cor da seta para formatação condicional.

```dax
Cor Ticket =
IF ( [Ticket Δ% YoY] >= 0, "#53C556", "#EB6263" )
```

### Nota Δ% YoY

```dax
Nota Δ% YoY =
DIVIDE ( [Nota Média] - [Nota Média PY], [Nota Média PY] )
```

### Seta Nota

Seta para cima (verde) quando positivo, para baixo (vermelha) quando negativo.

```dax
Seta Nota =
VAR d = [Nota Δ% YoY]
RETURN
    IF ( ISBLANK ( d ), BLANK (), IF ( d >= 0, "▲ ", "▼ " ) & FORMAT ( d, "+0.0%;-0.0%;0.0%" ) & " vs ano anterior" )
```

### Cor Nota

Cor da seta para formatação condicional.

```dax
Cor Nota =
IF ( [Nota Δ% YoY] >= 0, "#53C556", "#EB6263" )
```

### No Prazo Δ p.p.

```dax
No Prazo Δ p.p. =
( [% No Prazo] - [% No Prazo PY] ) * 100
```

### Seta No Prazo

```dax
Seta No Prazo =
VAR d = [No Prazo Δ p.p.]
RETURN
    IF ( ISBLANK ( [% No Prazo PY] ), BLANK (), IF ( d >= 0, "▲ ", "▼ " ) & FORMAT ( d, "+0.0;-0.0;0.0" ) & " p.p. vs ano anterior" )
```

### Cor No Prazo

```dax
Cor No Prazo =
IF ( [No Prazo Δ p.p.] >= 0, "#53C556", "#EB6263" )
```

## 3. Cálculo diferencial

### Receita Mês Anterior

```dax
Receita Mês Anterior =
CALCULATE ( [Receita (GMV)], DATEADD ( dCalendario[Data], -1, MONTH ) )
```

### Receita 2 Meses Atrás

```dax
Receita 2 Meses Atrás =
CALCULATE ( [Receita (GMV)], DATEADD ( dCalendario[Data], -2, MONTH ) )
```

### Δ1 Velocidade (R$/mês)

1ª diferença finita: R(t) − R(t−1) ≈ R′(t). Velocidade de crescimento da receita.

```dax
Δ1 Velocidade (R$/mês) =
VAR atual = [Receita (GMV)]
VAR anterior = [Receita Mês Anterior]
RETURN
    IF ( NOT ISBLANK ( atual ) && NOT ISBLANK ( anterior ), atual - anterior )
```

### Δ2 Aceleração (R$/mês²)

2ª diferença finita: R(t) − 2R(t−1) + R(t−2) ≈ R″(t). Positiva = acelerando; negativa = desacelerando.

```dax
Δ2 Aceleração (R$/mês²) =
VAR r0 = [Receita (GMV)]
VAR r1 = [Receita Mês Anterior]
VAR r2 = [Receita 2 Meses Atrás]
RETURN
    IF ( NOT ISBLANK ( r0 ) && NOT ISBLANK ( r1 ) && NOT ISBLANK ( r2 ), r0 - 2 * r1 + r2 )
```

### Taxa de Crescimento Instantânea

d ln R / dt ≈ ln(R(t)/R(t−1)): taxa de crescimento contínua mês a mês.

```dax
Taxa de Crescimento Instantânea =
VAR atual = [Receita (GMV)]
VAR anterior = [Receita Mês Anterior]
RETURN
    IF ( atual > 0 && anterior > 0, LN ( atual / anterior ) )
```

### Logística K (R$ mil/sem)

Capacidade de saturação K da curva logística (receita semanal, R$ mil).

```dax
Logística K (R$ mil/sem) =
LOOKUPVALUE ( aParametros[Valor], aParametros[Parametro], "Logistica_K_mil" )
```

### Logística r

Taxa intrínseca de crescimento r (por semana).

```dax
Logística r =
LOOKUPVALUE ( aParametros[Valor], aParametros[Parametro], "Logistica_r" )
```

### Logística t0

Ponto de inflexão em semanas desde 08/01/2017.

```dax
Logística t0 =
LOOKUPVALUE ( aParametros[Valor], aParametros[Parametro], "Logistica_t0" )
```

### Logística R²

```dax
Logística R² =
LOOKUPVALUE ( aParametros[Valor], aParametros[Parametro], "Logistica_R2" )
```

### Data de Inflexão

Onde R″(t) = 0: semana de crescimento mais rápido.

```dax
Data de Inflexão =
DATE ( 2017, 1, 8 ) + 7 * [Logística t0]
```

### Velocidade Máxima rK/4 (R$ mil/sem²)

R′(t0) = rK/4: maior ganho semanal de receita, em R$ mil por semana a cada semana.

```dax
Velocidade Máxima rK/4 (R$ mil/sem²) =
[Logística r] * [Logística K (R$ mil/sem)] / 4
```

### Logística Mensal (integral DAX)

Soma de Riemann diária da curva R(t)/7: integral da taxa semanal no período filtrado.

```dax
Logística Mensal (integral DAX) =
VAR K = [Logística K (R$ mil/sem)] * 1000
VAR r = [Logística r]
VAR t0 = [Logística t0]
RETURN
    SUMX (
        VALUES ( dCalendario[SemanaLogistica] ),
        DIVIDE ( K / ( 1 + EXP ( -r * ( dCalendario[SemanaLogistica] - t0 ) ) ), 7 )
    )
```

### Logística R1 (DAX)

1ª derivada analítica R′(t) = rR(1 − R/K) no meio do período (R$ mil/sem por semana).

```dax
Logística R1 (DAX) =
VAR K = [Logística K (R$ mil/sem)]
VAR r = [Logística r]
VAR t = AVERAGE ( dCalendario[SemanaLogistica] )
VAR Rt = K / ( 1 + EXP ( -r * ( t - [Logística t0] ) ) )
RETURN
    r * Rt * ( 1 - Rt / K )
```

### Logística R2 (DAX)

2ª derivada analítica R″(t) = rR′(1 − 2R/K).

```dax
Logística R2 (DAX) =
VAR K = [Logística K (R$ mil/sem)]
VAR r = [Logística r]
VAR t = AVERAGE ( dCalendario[SemanaLogistica] )
VAR Rt = K / ( 1 + EXP ( -r * ( t - [Logística t0] ) ) )
VAR Velocidade = r * Rt * ( 1 - Rt / K )
RETURN
    r * Velocidade * ( 1 - 2 * Rt / K )
```

### Curva Real (R$ mil)

```dax
Curva Real (R$ mil) =
SUM ( aCurvaLogistica[ReceitaRealMil] )
```

### Curva Logística (R$ mil)

```dax
Curva Logística (R$ mil) =
SUM ( aCurvaLogistica[ReceitaAjustadaMil] )
```

### R1 Analítica

```dax
R1 Analítica =
SUM ( aCurvaLogistica[Derivada1] )
```

### R1 Numérica (MM 13 sem)

```dax
R1 Numérica (MM 13 sem) =
SUM ( aCurvaLogistica[Derivada1Numerica] )
```

### R2 Analítica

```dax
R2 Analítica =
SUM ( aCurvaLogistica[Derivada2] )
```

## 4. Estatística

### Desvio Padrão do Ticket

```dax
Desvio Padrão do Ticket =
CALCULATE ( STDEV.S ( fPedidos[GMV] ), fPedidos[Valido] = 1 )
```

### Coeficiente de Variação

```dax
Coeficiente de Variação =
DIVIDE ( [Desvio Padrão do Ticket], [Ticket Médio] )
```

### Erro Padrão do Ticket

```dax
Erro Padrão do Ticket =
DIVIDE ( [Desvio Padrão do Ticket], SQRT ( [Pedidos] ) )
```

### IC95 Ticket Inferior

Limite inferior do IC 95% (aproximação normal, TCL).

```dax
IC95 Ticket Inferior =
[Ticket Médio] - 1.96 * [Erro Padrão do Ticket]
```

### IC95 Ticket Superior

```dax
IC95 Ticket Superior =
[Ticket Médio] + 1.96 * [Erro Padrão do Ticket]
```

### Mediana do Ticket

```dax
Mediana do Ticket =
CALCULATE ( MEDIAN ( fPedidos[GMV] ), fPedidos[Valido] = 1 )
```

### P90 do Ticket

```dax
P90 do Ticket =
CALCULATE ( PERCENTILE.INC ( fPedidos[GMV], 0.9 ), fPedidos[Valido] = 1 )
```

### Z-Score Receita Mensal

Quantos desvios-padrão o mês está acima/abaixo da média dos meses selecionados.

```dax
Z-Score Receita Mensal =
VAR atual = [Receita (GMV)]
VAR meses =
    CALCULATETABLE (
        ADDCOLUMNS ( VALUES ( dCalendario[AnoMes] ), "@r", [Receita (GMV)] ),
        ALLSELECTED ( dCalendario )
    )
VAR media = AVERAGEX ( meses, [@r] )
VAR dp = STDEVX.S ( meses, [@r] )
RETURN
    DIVIDE ( atual - media, dp )
```

### Tendência Linear (R$/mês)

Inclinação da regressão linear (mínimos quadrados) da receita mensal: dR/dt médio.

```dax
Tendência Linear (R$/mês) =
VAR pontos =
    CALCULATETABLE (
        FILTER (
            ADDCOLUMNS ( VALUES ( dCalendario[IndiceMes] ), "@y", [Receita (GMV)] ),
            NOT ISBLANK ( [@y] )
        ),
        ALLSELECTED ( dCalendario )
    )
VAR ajuste = LINESTX ( pontos, [@y], dCalendario[IndiceMes] )
RETURN
    MAXX ( ajuste, [Slope1] )
```

### R² Tendência Linear

```dax
R² Tendência Linear =
VAR pontos =
    CALCULATETABLE (
        FILTER (
            ADDCOLUMNS ( VALUES ( dCalendario[IndiceMes] ), "@y", [Receita (GMV)] ),
            NOT ISBLANK ( [@y] )
        ),
        ALLSELECTED ( dCalendario )
    )
RETURN
    MAXX ( LINESTX ( pontos, [@y], dCalendario[IndiceMes] ), [CoefficientOfDetermination] )
```

### Correlação Atraso x Nota (Pearson)

Coeficiente de correlação de Pearson entre dias de atraso e nota, calculado em DAX.

```dax
Correlação Atraso x Nota (Pearson) =
VAR t =
    FILTER (
        SELECTCOLUMNS (
            CALCULATETABLE ( fPedidos, fPedidos[Entregue] = 1 ),
            "x", fPedidos[AtrasoDias],
            "y", fPedidos[Nota]
        ),
        NOT ISBLANK ( [x] ) && NOT ISBLANK ( [y] )
    )
VAR mx = AVERAGEX ( t, [x] )
VAR my = AVERAGEX ( t, [y] )
VAR cov = SUMX ( t, ( [x] - mx ) * ( [y] - my ) )
VAR sx = SQRT ( SUMX ( t, ( [x] - mx ) ^ 2 ) )
VAR sy = SQRT ( SUMX ( t, ( [y] - my ) ^ 2 ) )
RETURN
    DIVIDE ( cov, sx * sy )
```

### Gini Vendedores (DAX)

Gini dinâmico: G = 2Σ i·xᵢ / (nΣxᵢ) − (n+1)/n com vendedores ordenados. Responde a filtros de UF, categoria e período.

```dax
Gini Vendedores (DAX) =
VAR t =
    FILTER (
        ADDCOLUMNS ( VALUES ( dVendedor[VendedorID] ), "@r", [Receita Produtos] ),
        [@r] > 0
    )
VAR n = COUNTROWS ( t )
VAR total = SUMX ( t, [@r] )
VAR ranqueado = ADDCOLUMNS ( t, "@i", RANKX ( t, [@r], , ASC, SKIP ) )
RETURN
    DIVIDE ( 2 * SUMX ( ranqueado, [@i] * [@r] ), n * total ) - DIVIDE ( n + 1, n )
```

### Gini Lorenz (integral trapézio)

G = 1 − 2∫L(x)dx pela regra do trapézio sobre a curva de Lorenz.

```dax
Gini Lorenz (integral trapézio) =
VAR pontos =
    ADDCOLUMNS (
        ALL ( aLorenz ),
        "@xa", VAR x = aLorenz[PctVendedores] RETURN MAXX ( FILTER ( ALL ( aLorenz ), aLorenz[PctVendedores] < x ), aLorenz[PctVendedores] ),
        "@la", VAR xb = aLorenz[PctVendedores] RETURN MAXX ( FILTER ( ALL ( aLorenz ), aLorenz[PctVendedores] < xb ), aLorenz[PctReceita] )
    )
VAR area =
    SUMX (
        FILTER ( pontos, NOT ISBLANK ( [@xa] ) ),
        ( aLorenz[PctVendedores] - [@xa] ) * ( aLorenz[PctReceita] + [@la] ) / 2
    )
RETURN
    1 - 2 * area
```

### Lorenz L(x)

```dax
Lorenz L(x) =
AVERAGE ( aLorenz[PctReceita] )
```

### Igualdade Perfeita

```dax
Igualdade Perfeita =
AVERAGE ( aLorenz[PctVendedores] )
```

### Sobrevivência KM

Kaplan-Meier: fração de pedidos ainda não entregues após t dias.

```dax
Sobrevivência KM =
AVERAGE ( aKaplanMeier[Sobrevivencia] )
```

## 5. Risco de atraso

### Risco L

Patamar de base de nota ruim (entregas no prazo).

```dax
Risco L =
LOOKUPVALUE ( aParametros[Valor], aParametros[Parametro], "Risco_L" ) / 100
```

### Risco U

Teto de nota ruim (atrasos longos).

```dax
Risco U =
LOOKUPVALUE ( aParametros[Valor], aParametros[Parametro], "Risco_U" ) / 100
```

### Risco k

```dax
Risco k =
LOOKUPVALUE ( aParametros[Valor], aParametros[Parametro], "Risco_k" )
```

### Risco x0

Dia de atraso com maior efeito marginal (inflexão).

```dax
Risco x0 =
LOOKUPVALUE ( aParametros[Valor], aParametros[Parametro], "Risco_x0" )
```

### Efeito Marginal Máximo

max dp/dx = k(U − L)/4, em pontos percentuais por dia.

```dax
Efeito Marginal Máximo =
[Risco k] * ( [Risco U] - [Risco L] ) / 4
```

### P(Nota Ruim) Modelo

```dax
P(Nota Ruim) Modelo =
AVERAGE ( aRiscoAtraso[ProbNotaRuim] )
```

### Efeito Marginal dp/dx

```dax
Efeito Marginal dp/dx =
AVERAGE ( aRiscoAtraso[EfeitoMarginal] )
```

### Dias de Atraso Simulados

```dax
Dias de Atraso Simulados =
SELECTEDVALUE ( pAtraso[Dias Atraso], 3 )
```

### P(Nota Ruim) Simulada

p(x) = L + (U − L)/(1 + e^(−k(x − x0))).

```dax
P(Nota Ruim) Simulada =
VAR x = [Dias de Atraso Simulados]
VAR L = [Risco L]
VAR U = [Risco U]
RETURN
    L + ( U - L ) / ( 1 + EXP ( - [Risco k] * ( x - [Risco x0] ) ) )
```

### dp/dx Simulado

Efeito marginal: quanto a probabilidade sobe com +1 dia de atraso.

```dax
dp/dx Simulado =
VAR L = [Risco L]
VAR U = [Risco U]
VAR p = [P(Nota Ruim) Simulada]
RETURN
    [Risco k] * ( p - L ) * ( U - p ) / ( U - L )
```

## 6. Clientes e frete

### Clientes RFM

```dax
Clientes RFM =
COUNTROWS ( aRFM )
```

### Recência Média (dias)

```dax
Recência Média (dias) =
AVERAGE ( aRFM[RecenciaDias] )
```

### Frequência Média

```dax
Frequência Média =
AVERAGE ( aRFM[Frequencia] )
```

### Valor Médio RFM

```dax
Valor Médio RFM =
AVERAGE ( aRFM[Monetario] )
```

### % Receita RFM

```dax
% Receita RFM =
DIVIDE ( SUM ( aRFM[Monetario] ), CALCULATE ( SUM ( aRFM[Monetario] ), ALL ( aRFM ) ) )
```

### % Clientes RFM

```dax
% Clientes RFM =
DIVIDE ( [Clientes RFM], CALCULATE ( [Clientes RFM], ALL ( aRFM ) ) )
```

### Taxa de Recompra

```dax
Taxa de Recompra =
DIVIDE ( CALCULATE ( [Clientes RFM], aRFM[Frequencia] > 1 ), [Clientes RFM] )
```

### dFrete/dPeso (R$ por kg)

Derivada parcial do frete em relação ao peso no item mediano.

```dax
dFrete/dPeso (R$ por kg) =
LOOKUPVALUE ( aParametros[Valor], aParametros[Parametro], "Frete_dF_dPeso" )
```

### dFrete/dDistância (R$ por 100 km)

Derivada parcial do frete em relação à distância no item mediano.

```dax
dFrete/dDistância (R$ por 100 km) =
LOOKUPVALUE ( aParametros[Valor], aParametros[Parametro], "Frete_dF_dDist100km" )
```
