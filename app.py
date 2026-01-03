import streamlit as st
import pandas as pd
import plotly.graph_objects as go

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Gerador de Cartas de Controle", layout="wide")

st.title("📊 Cartas de Controle (SPC) Interativas")
st.markdown("Faça upload do seu Excel para gerar cartas de controle automaticamente.")

# --- 1. UPLOAD DO ARQUIVO ---
uploaded_file = st.file_uploader("Arraste seu arquivo Excel ou CSV aqui", type=["xlsx", "xls", "csv"])

if uploaded_file is not None:
    # Leitura do arquivo (Cache para não recarregar toda hora)
    @st.cache_data
    def carregar_dados(file):
        if file.name.endswith('.csv'):
            return pd.read_csv(file)
        else:
            return pd.read_excel(file)

    try:
        df = carregar_dados(uploaded_file)
        df = df.apply(pd.to_numeric, errors="coerce") # Garante números

        # --- 2. FILTRAGEM DE COLUNAS ---
        # Removemos colunas que não são medidas
        cols_ignorar = ['Type', 'Shift', 'subgroup', 'data', 'hora'] # adicione outras se precisar
        cols_dados = [c for c in df.columns if c not in cols_ignorar]
        
        df_calculo = df[cols_dados]
        
        # Mostra um preview dos dados
        with st.expander("Ver dados carregados"):
            st.dataframe(df_calculo.head())

        # --- 3. CÁLCULOS ESTATÍSTICOS ---
        medias = df_calculo.mean(axis=1)
        amplitudes = df_calculo.max(axis=1) - df_calculo.min(axis=1)
        desvios = df_calculo.std(axis=1, ddof=1)
        
        # Estatísticas Globais
        media_global = medias.mean()
        sigma_estimado = desvios.mean() # Simplificação para S-chart
        
        # --- 4. BARRA LATERAL (CONTROLES) ---
        st.sidebar.header("Configurações da Carta")
        
        tipo_carta = st.sidebar.selectbox(
            "Qual carta você quer visualizar?",
            ["Média (X-Barra)", "Amplitude (R)", "Desvio Padrão (S)"]
        )

        # Slider para escolher quantos pontos mostrar (Resolve o problema do gráfico ilegível)
        qtd_pontos = st.sidebar.slider(
            "Quantos pontos visualizar (do final para o início)?", 
            min_value=50, 
            max_value=len(df), 
            value=200,
            step=50
        )

        # --- 5. PREPARAÇÃO DOS DADOS PARA PLOTAGEM ---
        # Filtra apenas os últimos N pontos selecionados
        if tipo_carta == "Média (X-Barra)":
            dados_plot = medias.tail(qtd_pontos)
            titulo = "Carta X-Barra (Médias das Amostras)"
            # Limites
            lsc = media_global + 3 * sigma_estimado
            lic = media_global - 3 * sigma_estimado
            centro = media_global
            
        elif tipo_carta == "Amplitude (R)":
            dados_plot = amplitudes.tail(qtd_pontos)
            titulo = "Carta R (Amplitude)"
            centro = amplitudes.mean()
            lsc = centro * 2.11 # Aproximação grosseira (ideal usar tabela D4 baseada no n)
            lic = 0
            
        else: # Carta S
            dados_plot = desvios.tail(qtd_pontos)
            titulo = "Carta S (Desvio Padrão)"
            centro = desvios.mean()
            lsc = centro + 3 * desvios.std()
            lic = max(0, centro - 3 * desvios.std())

        indices = dados_plot.index

        # --- 6. PLOTAGEM COM PLOTLY (INTERATIVO) ---
        fig = go.Figure()

        # Linha dos dados
        fig.add_trace(go.Scatter(
            x=indices, 
            y=dados_plot, 
            mode='lines+markers',
            name='Medida',
            line=dict(color='#1f77b4')
        ))

        # Linhas de Controle
        fig.add_hline(y=lsc, line_dash="dash", line_color="red", annotation_text="LSC")
        fig.add_hline(y=centro, line_color="green", annotation_text="Média")
        fig.add_hline(y=lic, line_dash="dash", line_color="red", annotation_text="LIC")

        fig.update_layout(
            title=f"{titulo} - Últimos {qtd_pontos} subgrupos",
            xaxis_title="Subgrupo",
            yaxis_title="Valor",
            height=600,
            template="plotly_white",
            hovermode="x unified"
        )

        st.plotly_chart(fig, use_container_width=True)
        
        # Métricas rápidas
        col1, col2, col3 = st.columns(3)
        col1.metric("LSC (Limite Superior)", f"{lsc:.3f}")
        col2.metric("Linha Central", f"{centro:.3f}")
        col3.metric("LIC (Limite Inferior)", f"{lic:.3f}")

    except Exception as e:
        st.error(f"Erro ao processar o arquivo: {e}")
        st.info("Verifique se o arquivo tem apenas colunas numéricas além das colunas de identificação.")

else:
    st.info("Aguardando upload do arquivo...")