import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, text
import datetime

# --- CONFIGURAÇÃO E CONEXÃO ---
st.set_page_config(page_title="SND - GACC", layout="wide")

def get_engine():
    # Puxa a URL dos "Secrets" que configuraremos no Streamlit Cloud
    db_url = st.secrets["postgres_url"]
    return create_engine(db_url)

engine = get_engine()

# --- LÓGICA DE INTERFACE ---
st.title("🏥 Sistema de Gestão SND - Hospital GACC")
st.markdown("---")

menu = ["🏠 Início", "📦 Estoque", "🔄 Movimentações", "📝 Cadastros"]
escolha = st.sidebar.selectbox("Menu de Navegação", menu)

# --- TELA: ESTOQUE ---
if escolha == "📦 Estoque":
    st.header("📋 Inventário em Tempo Real")
    df = pd.read_sql("SELECT * FROM produtos", engine)
    
    if not df.empty:
        # Lógica de Nutrição: Alerta de estoque baixo para dietas especiais
        df['Status'] = df.apply(lambda x: "🚨 REPOR" if x['saldo'] <= x['min_estoque'] else "✅ OK", axis=1)
        st.dataframe(df, use_container_width=True)
    else:
        st.info("Nenhum produto cadastrado.")

# --- TELA: MOVIMENTAÇÕES (ENTRADAS/SAÍDAS) ---
elif escolha == "🔄 Movimentações":
    st.header("🔄 Registrar Entrada ou Saída")
    df_p = pd.read_sql("SELECT id, nome FROM produtos", engine)
    
    with st.form("mov_form"):
        prod_sel = st.selectbox("Selecione o Item", df_p['nome'].tolist())
        tipo = st.radio("Tipo", ["Entrada", "Saída"])
        qtd = st.number_input("Quantidade", min_value=0.1)
        if st.form_submit_button("Confirmar Registro"):
            # Pega o ID do produto
            p_id = int(df_p[df_p['nome'] == prod_sel]['id'].values[0])
            fator = 1 if tipo == "Entrada" else -1
            
            with engine.connect() as conn:
                # Atualiza o saldo do produto
                conn.execute(text("UPDATE produtos SET saldo = saldo + :q WHERE id = :id"), 
                             {"q": qtd * fator, "id": p_id})
                # Registra a movimentação no histórico
                conn.execute(text("INSERT INTO movimentacoes (produto_id, tipo, quantidade) VALUES (:id, :t, :q)"),
                             {"id": p_id, "t": tipo, "q": qtd})
                conn.commit()
            st.success(f"{tipo} de {qtd} registrada para {prod_sel}!")

# --- TELA: CADASTROS ---
elif escolha == "📝 Cadastros":
    st.header("📝 Cadastrar Novo Insumo")
    with st.form("cad_form"):
        nome = st.text_input("Nome do Produto")
        cat = st.text_input("Categoria (Ex: Dieta Enteral, Secos)")
        min_est = st.number_input("Estoque Mínimo", min_value=0.0)
        un = st.selectbox("Unidade", ["kg", "L", "unidade", "frasco"])
        
        if st.form_submit_button("Salvar Produto"):
            with engine.connect() as conn:
                conn.execute(text("INSERT INTO produtos (nome, categoria, min_estoque, unidade) VALUES (:n, :c, :m, :u)"),
                             {"n": nome, "c": cat, "m": min_est, "u": un})
                conn.commit()
            st.success("Produto cadastrado com sucesso!")