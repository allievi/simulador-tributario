import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import date

# Configuração da Página
st.set_page_config(page_title="Simulador Estratégico Simples Nacional", layout="wide")

st.title("🚀 Simulador Estratégico: Simples Nacional vs. Reforma (2025-2033)")
st.markdown("""
Esta ferramenta projeta o fluxo de caixa tributário e compara a **geração de créditos**, 
fator crucial para manter contratos B2B na nova Reforma Tributária.
""")

# --- 1. BARRA LATERAL (PARÂMETROS) ---
st.sidebar.header("1. Dados da Empresa")
faturamento_atual = st.sidebar.number_input("Faturamento Mensal Atual (R$)", value=50000.0)
rbt12_inicial = st.sidebar.number_input("RBT12 Atual (12 meses)", value=600000.0)
crescimento_anual = st.sidebar.slider("Crescimento Anual Projetado (%)", 0, 50, 10)
anexo = st.sidebar.selectbox("Anexo de Tributação", ["Anexo I (Comércio)", "Anexo III (Serviços)"])

st.sidebar.header("2. Parâmetros da Reforma")
aliq_ibs_cbs = st.sidebar.number_input("Alíquota de Ref. IBS/CBS (Futuro)", value=26.5, help="Estimativa da alíquota cheia do novo sistema (IV A).") / 100
percentual_transferivel_simples = st.sidebar.slider("% do DAS que vira Crédito (Hoje)", 0, 100, 35, help="Estimativa de qual fatia do seu DAS equivale a ISS/ICMS transferível.") / 100

# Dados Simplificados das Tabelas (Vigentes)
tabelas = {
    "Anexo I (Comércio)": [
        (180000, 0.04, 0), (360000, 0.073, 5940), (720000, 0.095, 13860),
        (1800000, 0.107, 22500), (3600000, 0.143, 87300), (4800000, 0.19, 378000)
    ],
    "Anexo III (Serviços)": [
        (180000, 0.06, 0), (360000, 0.112, 9360), (720000, 0.135, 17640),
        (1800000, 0.16, 35640), (3600000, 0.21, 125640), (4800000, 0.33, 648000)
    ]
}

# --- 2. MOTOR DE CÁLCULO ---
def calcular_simples(rbt12, tabela):
    faixa = None
    for limite, aliq, deducao in tabela:
        if rbt12 <= limite:
            faixa = (aliq, deducao)
            break
    if not faixa: faixa = tabela[-1][1:]
    aliq_nominal, deducao = faixa
    if rbt12 <= 0: return 0, 0
    aliq_efetiva = ((rbt12 * aliq_nominal) - deducao) / rbt12
    return max(0, aliq_efetiva), aliq_nominal

# Projeção
meses, faturamentos, impostos_simples = [], [], []
creditos_simples, creditos_full = [], []
rbt12_atual = rbt12_inicial
fat_mensal = faturamento_atual
taxa_mensal = (1 + (crescimento_anual / 100)) ** (1/12) - 1
data_atual = date(2025, 1, 1)
data_fim = date(2033, 12, 1)

while data_atual <= data_fim:
    # 1. Crescimento
    fat_mensal *= (1 + taxa_mensal)
    rbt12_atual = (rbt12_atual - (rbt12_atual/12)) + fat_mensal
    
    # 2. Cálculo Simples Nacional
    aliq_efetiva, _ = calcular_simples(rbt12_atual, tabelas[anexo])
    das_pagar = fat_mensal * aliq_efetiva
    
    # 3. Comparativo de Créditos
    credito_gerado_simples = das_pagar * percentual_transferivel_simples
    credito_gerado_full = fat_mensal * aliq_ibs_cbs
    
    meses.append(data_atual.strftime("%Y-%m")) # Formato melhor para ordenação
    faturamentos.append(fat_mensal)
    impostos_simples.append(das_pagar)
    creditos_simples.append(credito_gerado_simples)
    creditos_full.append(credito_gerado_full)
    
    prox_mes = data_atual.month + 1
    prox_ano = data_atual.year + (1 if prox_mes > 12 else 0)
    prox_mes = 1 if prox_mes > 12 else prox_mes
    data_atual = date(prox_ano, prox_mes, 1)

df = pd.DataFrame({
    "Mês": meses,
    "Faturamento": faturamentos,
    "DAS a Pagar": impostos_simples,
    "Crédito Simples": creditos_simples,
    "Crédito Normal": creditos_full
})

# --- 3. DASHBOARD VISUAL (PLOTLY) ---

tab1, tab2 = st.tabs(["💰 Fluxo de Caixa (Eixo Duplo)", "🤝 Competitividade (Gap de Crédito)"])

with tab1:
    st.subheader("Evolução: Faturamento vs. Imposto a Pagar")
    
    # Cria gráfico com 2 eixos Y
    fig1 = make_subplots(specs=[[{"secondary_y": True}]])

    # Adiciona Barras de Faturamento (Eixo Esquerdo)
    fig1.add_trace(
        go.Bar(x=df["Mês"], y=df["Faturamento"], name="Faturamento (R$)", marker_color='#dbeafe', opacity=0.6),
        secondary_y=False,
    )

    # Adiciona Linha de Imposto (Eixo Direito)
    fig1.add_trace(
        go.Scatter(x=df["Mês"], y=df["DAS a Pagar"], name="Imposto (DAS)", mode='lines+markers', line=dict(color='#dc2626', width=3)),
        secondary_y=True,
    )

    # Configurações de Layout
    fig1.update_layout(
        title_text="Faturamento (Barras) vs Imposto (Linha)",
        hovermode="x unified"
    )
    fig1.update_yaxes(title_text="<b>Faturamento</b>", secondary_y=False)
    fig1.update_yaxes(title_text="<b>Imposto a Pagar</b>", secondary_y=True)

    st.plotly_chart(fig1, use_container_width=True)
    
    col1, col2 = st.columns(2)
    col1.metric("Total Faturamento", f"R$ {sum(faturamentos):,.2f}")
    col2.metric("Total Impostos", f"R$ {sum(impostos_simples):,.2f}")

with tab2:
    st.subheader("O 'Gap' de Competitividade: Créditos Tributários")
    st.write("A área vermelha abaixo representa o **crédito que seu cliente deixa de ganhar** comprando de você (Simples) em comparação a um fornecedor do Regime Normal.")

    fig2 = go.Figure()

    # Linha Superior (Regime Normal - Crédito Cheio)
    fig2.add_trace(go.Scatter(
        x=df["Mês"], y=df["Crédito Normal"],
        name="Crédito Gerado (Regime Normal)",
        mode='lines',
        line=dict(color='green', width=2),
        fill=None
    ))

    # Linha Inferior (Simples - Crédito Reduzido)
    # O 'fill=tonexty' preenche o espaço até a linha anterior (a verde), criando a área visual do GAP
    fig2.add_trace(go.Scatter(
        x=df["Mês"], y=df["Crédito Simples"],
        name="Crédito Gerado (Simples Nacional)",
        mode='lines',
        line=dict(color='red', width=2),
        fill='tonexty', # Preenche a área até a linha verde
        fillcolor='rgba(255, 0, 0, 0.2)' # Vermelho transparente
    ))

    fig2.update_layout(
        title="Diferença de Recuperação de Crédito para o Cliente",
        yaxis_title="Valor do Crédito (R$)",
        hovermode="x unified"
    )

    st.plotly_chart(fig2, use_container_width=True)
    
    diferenca = sum(creditos_full) - sum(creditos_simples)
    st.error(f"Perda Total de Crédito para o Cliente: R$ {diferenca:,.2f}")

# Tabela detalhada
with st.expander("Ver Tabela de Dados Completa"):
    st.dataframe(df.style.format({
        "Faturamento": "R$ {:,.2f}",
        "DAS a Pagar": "R$ {:,.2f}",
        "Crédito Simples": "R$ {:,.2f}",
        "Crédito Normal": "R$ {:,.2f}"
    }))
