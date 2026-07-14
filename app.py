import streamlit as st
import requests
import pandas as pd

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(
    page_title="Busca Werneckiana do Saber", 
    page_icon="🎓",
    layout="wide"
)

# --- CARREGAMENTO DA BASE DO SCIMAGO (PANDAS) ---
@st.cache_data
def carregar_scimago():
    try:
        df = pd.read_csv("scimagojr.csv", sep=";")
        return df
    except FileNotFoundError:
        st.error("⚠️ Arquivo 'scimagojr.csv' não encontrado no repositório.")
        return None
    except Exception as e:
        st.error(f"⚠️ Erro ao ler a base do SCImago: {e}")
        return None

df_sjr = carregar_scimago()

# --- FUNÇÕES AUXILIARES ---
def decodificar_resumo(abstract_inverted_index):
    if not abstract_inverted_index:
        return "Resumo não disponível."
    
    palavras = []
    for palavra, posicoes in abstract_inverted_index.items():
        for pos in posicoes:
            palavras.append((pos, palavra))
    
    palavras.sort(key=lambda x: x[0])
    return " ".join([p[1] for p in palavras])

def mapear_quartil_real(issn_l, df):
    if not issn_l or df is None: return "Sem SJR"
    issn_limpo = issn_l.replace("-", "")
    try:
        resultado = df[df['Issn'].astype(str).str.contains(issn_limpo, na=False)]
        if not resultado.empty:
            quartil = resultado.iloc[0]['SJR Best Quartile']
            if pd.notna(quartil) and str(quartil).strip() != "":
                return str(quartil)
            return "Sem Quartil"
        return "Não Indexado"
    except Exception:
        return "Erro de Leitura"

# --- INTERFACE VISUAL E BARRA LATERAL ---
st.title("🔍 Busca Werneckiana do Saber")
st.markdown("Busca independente focada em artigos indexados, com cruzamento do Quartil (Q) real do **SCImago (SJR)** e exportação de dados.")

st.sidebar.header("Filtros Metodológicos")
escopo = st.sidebar.radio("Selecione o Eixo:", ("Diálogo Local-Global (Completo)", "Apenas Global", "Apenas Local"))
st.sidebar.markdown("---")
st.sidebar.markdown("**Métricas de Impacto (SJR)**")

# Agora as caixinhas guardam valores que o código vai respeitar
exibir_q1 = st.sidebar.checkbox("Exibir Q1", value=True)
exibir_q2 = st.sidebar.checkbox("Exibir Q2", value=True)
exibir_q3 = st.sidebar.checkbox("Exibir Q3", value=True)
exibir_q4 = st.sidebar.checkbox("Exibir Q4", value=True)

# --- CRÉDITOS E CITAÇÃO ---
st.sidebar.markdown("---")
st.sidebar.markdown("### 📌 Como citar esta ferramenta")
st.sidebar.info("""
**Ribeiro, E. A. W.** (2026). *Busca Werneckiana do Saber: Motor de busca metodológica cruzada (Local-Global)* [Computer software]. Zenodo. 
https://doi.org/10.5281/zenodo.21301731

Disponível em: https://buscadorwerneckiano.streamlit.app
""")
st.sidebar.markdown("🔒 *Registro INPI: BR 51 2026 (Aguardando Numeração)*")

# --- ÁREA DE BUSCA CENTRAL ---
st.markdown("### O que você está buscando?")
termo_busca = st.text_input(
    label="Digite os termos da pesquisa:", 
    placeholder="Ex: personal finance AND online gambling AND high school",
    label_visibility="collapsed"
)

botao_buscar = st.button("Executar Busca", type="primary")

# --- LÓGICA DE BUSCA REAL E EXPORTAÇÃO ---
if botao_buscar:
    if not termo_busca.strip():
        st.warning("⚠️ Por favor, digite um termo para pesquisar.")
    else:
        st.info(f"🔄 Consultando bases indexadas e filtrando resultados para: **'{termo_busca}'**...")
        
        # Aumentamos a rede para 100 artigos para ter volume suficiente após o corte rigoroso
        url = f"https://api.openalex.org/works?search={termo_busca}&filter=type:article&per_page=100"
        
        cabecalho = {
            "User-Agent": "BuscaWerneckiana/1.1 (mailto:revista@estrabao.press)"
        }
        
        try:
            resposta = requests.get(url, headers=cabecalho)
            
            if resposta.status_code != 200:
                st.error(f"A base de dados bloqueou o acesso temporariamente. Código do erro: {resposta.status_code}")
            else:
                dados = resposta.json()
                resultados = dados.get("results", [])
                
                if not resultados:
                    st.error("Nenhum artigo retornado pelas bases globais. Tente termos mais amplos ou em inglês.")
                else:
                    dados_exportacao = []
                    artigos_exibidos = 0
                    
                    for artigo in resultados:
                        # Extração Básica
                        primary_location = artigo.get("primary_location", {})
                        source = primary_location.get("source", {}) if primary_location else {}
                        issn_l = source.get("issn_l", "") if source else ""
                        nome_revista = source.get("display_name", "Revista não identificada") if source else "Revista não identificada"
                        
                        # Verificação de Quartil (Global)
                        quartil = mapear_quartil_real(issn_l, df_sjr)
                        is_sjr = quartil not in ["Não Indexado", "Sem SJR", "Erro de Leitura"]
                        
                        # Verificação SciELO (Local)
                        is_scielo = False
                        for loc in artigo.get("locations", []):
                            if loc and loc.get("source"):
                                nome_fonte = str(loc["source"].get("display_name", "")).lower()
                                org_fonte = str(loc["source"].get("host_organization_name", "")).lower()
                                if "scielo" in nome_fonte or "scielo" in org_fonte:
                                    is_scielo = True
                                    break
                        
                        # ----------------------------------------------------
                        # O "LEÃO DE CHÁCARA": APLICANDO OS FILTROS DA INTERFACE
                        # ----------------------------------------------------
                        
                        # 1. Filtro de Eixo
                        if escopo == "Apenas Global" and not is_sjr:
                            continue
                        if escopo == "Apenas Local" and not is_scielo:
                            continue
                        if escopo == "Diálogo Local-Global (Completo)" and not (is_sjr or is_scielo):
                            continue
                            
                        # 2. Filtro de Quartil (só avalia se o artigo for global)
                        if is_sjr:
                            if quartil == "Q1" and not exibir_q1: continue
                            if quartil == "Q2" and not exibir_q2: continue
                            if quartil == "Q3" and not exibir_q3: continue
                            if quartil == "Q4" and not exibir_q4: continue
                            
                        # Se passou por todos os filtros, preparamos os dados para exibir
                        artigos_exibidos += 1
                        
                        titulo = artigo.get("title", "Título não informado")
                        doi = artigo.get("doi", "DOI não disponível")
                        
                        conceitos = artigo.get("concepts", [])
                        palavras_chave = ", ".join([c.get("display_name") for c in conceitos[:5]]) if conceitos else "Não informadas"
                        
                        resumo_bruto = artigo.get("abstract_inverted_index", {})
                        resumo_legivel = decodificar_resumo(resumo_bruto)
                        
                        cor_q = "green" if is_sjr else "blue"
                        eixo_texto = "🌐 Global" if is_sjr else "🇧🇷 Local (SciELO)"
                        if is_sjr and is_scielo: eixo_texto = "🌐 Global & 🇧🇷 Local"
                        
                        dados_exportacao.append({
                            "Título do Artigo": titulo,
                            "Revista": nome_revista,
                            "ISSN": issn_l,
                            "Quartil SJR": quartil if is_sjr else "SciELO",
                            "Eixo": eixo_texto,
                            "Palavras-chave": palavras_chave,
                            "DOI / Link": doi,
                            "Resumo": resumo_legivel
                        })
                        
                        with st.container():
                            st.markdown(f"#### 📄 {artigos_exibidos}. {titulo}")
                            c1, c2, c3 = st.columns([2, 1, 1])
                            with c1: st.markdown(f"**Revista:** {nome_revista}")
                            with c2: st.markdown(f"**Impacto:** :{cor_q}[{quartil if is_sjr else 'SciELO'}]")
                            with c3: st.markdown(f"**Eixo:** {eixo_texto}")
                            st.markdown(f"**Palavras-chave:** {palavras_chave}")
                            with st.expander("➕ Ler Resumo Completo"):
                                st.write(resumo_legivel)
                            if doi and doi != "DOI não disponível":
                                st.markdown(f"[🔗 Acessar Artigo Original]({doi})")
                            st.markdown("---")
                    
                    # Finalização
                    if artigos_exibidos == 0:
                        st.warning("Nenhum artigo passou pelos filtros metodológicos rigorosos. Tente ampliar os termos de busca.")
                    else:
                        st.success(f"✅ {artigos_exibidos} artigos aprovados pelos filtros! Role até o final para exportar a planilha.")
                        
                        df_export = pd.DataFrame(dados_exportacao)
                        csv = df_export.to_csv(index=False, sep=';', encoding='utf-8-sig')
                        
                        st.markdown("### 📥 Salvar Resultados")
                        st.download_button(
                            label="Download da Planilha de Revisão (Excel/CSV)",
                            data=csv,
                            file_name=f"busca_revisao_{termo_busca[:15].replace(' ', '_')}.csv",
                            mime="text/csv",
                            type="primary"
                        )
                        
        except Exception as e:
            st.error(f"Erro de conexão com a API: {e}")
