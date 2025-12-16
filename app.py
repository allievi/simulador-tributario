import streamlit as st
import pandas as pd
import numpy as np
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
# Estimativa de quanto do DAS corresponde a impostos substituídos (PIS/COFINS/ICMS/ISS)
# Isso varia muito, mas vamos usar uma média para simulação: ~30% a 40% do valor do DAS.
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
    
    # 3. Comparativo de Créditos (Competitividade)
    # Cenário A: Mantém Simples (Credito é uma fração do que pagou)
    credito_gerado_simples = das_pagar * percentual_transferivel_simples
    
    # Cenário B: Regime Normal/Híbrido (Credito Cheio sobre o faturamento)
    # Nota: No híbrido pagaria mais imposto, mas aqui focamos no crédito gerado pro cliente.
    credito_gerado_full = fat_mensal * aliq_ibs_cbs
    
    meses.append(data_atual.strftime("%m/%Y"))
    faturamentos.append(fat_mensal)
    impostos_simples.append(das_pagar)
    creditos_simples.append(credito_gerado_simples)
    creditos_full.append(credito_gerado_full)
    
    # Avança Data
    prox_mes = data_atual.month + 1
    prox_ano = data_atual.year + (1 if prox_mes > 12 else 0)
    prox_mes = 1 if prox_mes > 12 else prox_mes
    data_atual = date(prox_ano, prox_mes, 1)

df = pd.DataFrame({
    "Mês": meses,
    "Faturamento": faturamentos,
    "DAS a Pagar": impostos_simples,
    "Crédito Gerado (Simples)": creditos_simples,
    "Crédito Gerado (Regime Normal)": creditos_full
})

# --- 3. DASHBOARD ---

tab1, tab2 = st.tabs(["💰 Fluxo de Caixa (Impostos)", "🤝 Competitividade (Créditos)"])

with tab1:
    col1, col2 = st.columns(2)
    col1.metric("Total DAS Projetado (até 2033)", f"R$ {sum(impostos_simples):,.2f}")
    col2.metric("Faturamento Acumulado", f"R$ {sum(faturamentos):,.2f}")
    
    st.subheader("Evolução do Pagamento de Impostos")
    st.line_chart(df, x="Mês", y="DAS a Pagar")

with tab2:
    st.markdown("### Por que isso importa?")
    st.write("""
    Grandes empresas (seus clientes) vão preferir fornecedores que geram mais crédito de IBS/CBS.
    O gráfico abaixo mostra a diferença entre o crédito que você gera hoje (Simples) e o que geraria no Regime Normal.
    **Se a distância for muito grande, você corre risco de perder contratos B2B.**
    """)
    
    # Gráfico comparativo
    chart_data = df[["Mês", "Crédito Gerado (Simples)", "Crédito Gerado (Regime Normal)"]]
    st.line_chart(chart_data, x="Mês", color=["#FF4B4B", "#00CC96"]) # Vermelho Simples, Verde Normal
    
    diferenca_total = sum(creditos_full) - sum(creditos_simples)
    st.warning(f"⚠️ **Gap de Competitividade:** Seu cliente deixaria de recuperar **R$ {diferenca_total:,.2f}** em créditos ao longo do período comprando de você no modelo atual versus um fornecedor do Regime Normal.")

# Tabela final
with st.expander("Ver Tabela de Dados Completa"):
    st.dataframe(df.style.format("R$ {:,.2f}", subset=df.columns[1:]))
