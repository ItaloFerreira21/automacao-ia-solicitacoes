from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.classificador import (
    MODO_CLASSIFICADOR_GEMINI,
    MODO_CLASSIFICADOR_HIBRIDO,
    MODO_CLASSIFICADOR_IA_SIMULADA,
    MODO_CLASSIFICADOR_REGRAS,
    criar_classificador,
    enriquecer_solicitacoes,
)
from src.main import obter_modo_classificador
from src.rpa import (
    carregar_configuracao_rpa,
    executar_ciclo_rpa,
    salvar_arquivo_entrada_rpa,
)
from src.utils import (
    carregar_planilha,
    carregar_planilha_enviada,
    gerar_excel_em_memoria,
)
from src.validadores import COLUNAS_OBRIGATORIAS, ValidacaoPlanilhaErro


BASE_DIR = Path(__file__).resolve().parent
PLANILHA_EXEMPLO = BASE_DIR / "data" / "solicitacoes_internas.xlsx"
PASTA_RPA_SAIDA = BASE_DIR / "rpa" / "saida"

FONTE_EXEMPLO = "Analisar planilha de exemplo"
FONTE_UPLOAD = "Analisar upload temporário"
FONTE_RPA = "Analisar planilha processada pela RPA"

COLUNAS_ATENCAO = [
    "id",
    "departamento",
    "categoria_ia",
    "prioridade_sugerida",
    "risco",
    "proxima_acao",
    "justificativa",
]

st.set_page_config(
    page_title="Triagem Inteligente de Solicitações Internas",
    layout="wide",
    initial_sidebar_state="expanded",
)


def formatar_modo(modo: str) -> str:
    return {
        MODO_CLASSIFICADOR_REGRAS: "Regras locais",
        MODO_CLASSIFICADOR_IA_SIMULADA: "IA simulada",
        MODO_CLASSIFICADOR_GEMINI: "Gemini API",
        MODO_CLASSIFICADOR_HIBRIDO: "Híbrido",
    }[modo]


def obter_opcoes(dataframe: pd.DataFrame, coluna: str) -> list[str]:
    valores = dataframe[coluna].dropna().astype(str).sort_values().unique()
    return list(valores)


def listar_saidas_rpa() -> list[Path]:
    if not PASTA_RPA_SAIDA.exists():
        return []

    return sorted(
        [
            caminho
            for caminho in PASTA_RPA_SAIDA.iterdir()
            if caminho.is_file() and caminho.suffix.lower() == ".xlsx"
        ],
        key=lambda caminho: caminho.stat().st_mtime,
        reverse=True,
    )


def carregar_fonte_dados(fonte: str, arquivo_upload, caminho_rpa: Path | None):
    if fonte == FONTE_EXEMPLO:
        dataframe_entrada = carregar_planilha(PLANILHA_EXEMPLO)
        return dataframe_entrada, f"Exemplo local: {PLANILHA_EXEMPLO.name}", True

    if fonte == FONTE_UPLOAD:
        if arquivo_upload is None:
            return None, "", False
        dataframe_entrada = carregar_planilha_enviada(arquivo_upload.name, arquivo_upload)
        return dataframe_entrada, f"Upload temporário: {arquivo_upload.name}", True

    if fonte == FONTE_RPA:
        if caminho_rpa is None:
            return None, "", False
        dataframe_entrada = carregar_planilha(caminho_rpa)
        return dataframe_entrada, f"Planilha processada pela RPA: {caminho_rpa.name}", False

    raise ValueError("Fonte de dados inválida.")


def normalizar_colunas_visualizacao(dataframe: pd.DataFrame) -> pd.DataFrame:
    resultado = dataframe.copy()

    if "justificativa" not in resultado.columns:
        resultado["justificativa"] = "Justificativa não disponível nesta planilha."

    return resultado


def filtrar_dataframe(dataframe: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.divider()
    st.sidebar.subheader("Filtros")

    categorias = st.sidebar.multiselect(
        "Categoria",
        options=obter_opcoes(dataframe, "categoria_ia"),
    )
    prioridades = st.sidebar.multiselect(
        "Prioridade sugerida",
        options=obter_opcoes(dataframe, "prioridade_sugerida"),
    )
    riscos = st.sidebar.multiselect(
        "Risco",
        options=obter_opcoes(dataframe, "risco"),
    )
    departamentos = st.sidebar.multiselect(
        "Departamento",
        options=obter_opcoes(dataframe, "departamento"),
    )
    busca = st.sidebar.text_input("Buscar na descrição")

    filtrado = dataframe.copy()

    if categorias:
        filtrado = filtrado[filtrado["categoria_ia"].isin(categorias)]
    if prioridades:
        filtrado = filtrado[filtrado["prioridade_sugerida"].isin(prioridades)]
    if riscos:
        filtrado = filtrado[filtrado["risco"].isin(riscos)]
    if departamentos:
        filtrado = filtrado[filtrado["departamento"].isin(departamentos)]
    if busca.strip():
        filtrado = filtrado[
            filtrado["descricao"].astype(str).str.contains(busca.strip(), case=False, na=False)
        ]

    return filtrado


def exibir_metricas(dataframe) -> None:
    total = int(len(dataframe))
    categorias = int(dataframe["categoria_ia"].nunique()) if total else 0
    altas = (
        int(dataframe["prioridade_sugerida"].isin(["Alta", "Crítica"]).sum())
        if total
        else 0
    )
    riscos_altos = int(dataframe["risco"].eq("Alto").sum()) if total else 0

    col_total, col_categorias, col_prioridade, col_risco = st.columns(4)
    col_total.metric("Total de Solicitações", total)
    col_categorias.metric("Categorias Identificadas", categorias)
    col_prioridade.metric("Prioridade Alta/Crítica", altas)
    col_risco.metric("Solicitações de Alto Risco", riscos_altos)


def contar_por_coluna(
    dataframe: pd.DataFrame,
    coluna: str,
    nome_total: str = "total",
) -> pd.DataFrame:
    if dataframe.empty:
        return pd.DataFrame(columns=[coluna, nome_total])

    return dataframe[coluna].value_counts().rename_axis(coluna).reset_index(name=nome_total)


def exibir_estado_inicial() -> None:
    st.info("Selecione uma fonte de dados na barra lateral para iniciar.")

    with st.expander("Modelo esperado da planilha", expanded=True):
        st.dataframe(
            pd.DataFrame(columns=COLUNAS_OBRIGATORIAS),
            width="stretch",
            hide_index=True,
        )


def exibir_envio_rpa() -> None:
    with st.sidebar.expander("Envio oficial para RPA", expanded=False):
        arquivo_rpa = st.file_uploader(
            "Enviar planilha para processamento",
            type=["xlsx"],
            key="upload_rpa",
            help="O arquivo será salvo em rpa/entrada e processado pela RPA.",
        )

        if st.button("Enviar e processar pela RPA", disabled=arquivo_rpa is None):
            try:
                entrada, saida, processados, erros, _intervalo = carregar_configuracao_rpa()
                caminho_entrada = salvar_arquivo_entrada_rpa(
                    arquivo_rpa.name,
                    arquivo_rpa.getvalue(),
                    entrada,
                )

                with st.spinner("Processando planilha pela RPA..."):
                    resultados = executar_ciclo_rpa(
                        entrada,
                        saida,
                        processados,
                        erros,
                        obter_modo_classificador(),
                    )

                if resultados:
                    st.success(f"RPA concluída: {resultados[-1].name}")
                    st.info(
                        "Selecione 'Analisar planilha processada pela RPA' "
                        "em Fonte de dados para visualizar o resultado."
                    )
                else:
                    st.warning(
                        "A RPA não gerou saída. Verifique rpa/erros e relatorio_erros.csv."
                    )
            except Exception as erro:
                st.error(f"Falha ao enviar para a RPA: {erro}")


st.title("Triagem Inteligente de Solicitações Internas")
st.caption("Sistema de apoio à análise, classificação e priorização de solicitações corporativas.")

st.sidebar.header("Configuração")
exibir_envio_rpa()
modo_classificador = st.sidebar.selectbox(
    "Motor de classificação",
    options=[
        MODO_CLASSIFICADOR_REGRAS,
        MODO_CLASSIFICADOR_IA_SIMULADA,
        MODO_CLASSIFICADOR_GEMINI,
        MODO_CLASSIFICADOR_HIBRIDO,
    ],
    format_func=formatar_modo,
)
fonte_dados = st.sidebar.radio(
    "Fonte de dados",
    options=[FONTE_EXEMPLO, FONTE_UPLOAD, FONTE_RPA],
)

if modo_classificador == MODO_CLASSIFICADOR_GEMINI:
    st.sidebar.info(
        "O modo Gemini usa GEMINI_API_KEY do .env. Sem chave válida, o app usa regras locais."
    )
elif modo_classificador == MODO_CLASSIFICADOR_HIBRIDO:
    st.sidebar.info(
        "O modo híbrido usa regras locais primeiro e chama Gemini apenas em casos gerais ou ambíguos."
    )

arquivo = None
caminho_rpa_selecionado = None

if fonte_dados == FONTE_UPLOAD:
    arquivo = st.file_uploader(
        "Planilha de solicitações",
        type=["xlsx"],
        help="Arquivo Excel com as colunas obrigatórias do projeto.",
    )
    st.info(
        "O upload temporário é processado apenas nesta sessão. "
        "Para manter histórico, use o fluxo da RPA."
    )
elif fonte_dados == FONTE_RPA:
    arquivos_rpa = listar_saidas_rpa()

    if arquivos_rpa:
        caminho_rpa_selecionado = st.sidebar.selectbox(
            "Arquivo classificado",
            options=arquivos_rpa,
            format_func=lambda caminho: caminho.name,
        )
        st.caption(f"Planilha processada selecionada: {caminho_rpa_selecionado.name}")
    else:
        st.warning("Nenhuma planilha classificada encontrada em rpa/saida.")

with st.expander("Colunas obrigatórias", expanded=False):
    st.write(", ".join(COLUNAS_OBRIGATORIAS))

try:
    dataframe_entrada, origem, precisa_classificar = carregar_fonte_dados(
        fonte_dados,
        arquivo,
        caminho_rpa_selecionado,
    )

    if dataframe_entrada is None:
        exibir_estado_inicial()
        st.stop()

    if precisa_classificar:
        classificador = criar_classificador(modo_classificador)
        dataframe_saida = enriquecer_solicitacoes(dataframe_entrada, classificador)
    else:
        dataframe_saida = normalizar_colunas_visualizacao(dataframe_entrada)

    arquivo_saida = gerar_excel_em_memoria(dataframe_saida)
except (FileNotFoundError, ValueError, ValidacaoPlanilhaErro) as erro:
    st.error(str(erro))
    st.stop()

st.success(f"Planilha carregada com sucesso. {origem}")

dataframe_filtrado = filtrar_dataframe(dataframe_saida)

exibir_metricas(dataframe_filtrado)

if dataframe_filtrado.empty:
    st.warning("Nenhuma solicitação encontrada com os filtros selecionados.")

aba_visao_geral, aba_entrada, aba_saida, aba_resumo = st.tabs(
    ["Visão geral", "Entrada", "Classificada", "Resumo"]
)

with aba_visao_geral:
    st.subheader("Distribuição das Solicitações Classificadas")
    col_categoria, col_prioridade = st.columns(2)

    with col_categoria:
        st.markdown("**Por Categoria**")
        st.bar_chart(
            contar_por_coluna(dataframe_filtrado, "categoria_ia"),
            x="categoria_ia",
            y="total",
        )
    with col_prioridade:
        st.markdown("**Por Prioridade Sugerida**")
        st.bar_chart(
            contar_por_coluna(dataframe_filtrado, "prioridade_sugerida"),
            x="prioridade_sugerida",
            y="total",
        )

    col_risco, col_departamento = st.columns(2)
    with col_risco:
        st.markdown("**Por Risco**")
        st.bar_chart(contar_por_coluna(dataframe_filtrado, "risco"), x="risco", y="total")
    with col_departamento:
        st.markdown("**Por Departamento**")
        st.bar_chart(
            contar_por_coluna(dataframe_filtrado, "departamento"),
            x="departamento",
            y="total",
        )

    st.subheader("Solicitações que Merecem Atenção")
    atencao = dataframe_filtrado[
        dataframe_filtrado["prioridade_sugerida"].isin(["Alta", "Crítica"])
        | dataframe_filtrado["risco"].eq("Alto")
    ]
    st.dataframe(
        atencao[COLUNAS_ATENCAO],
        width="stretch",
        hide_index=True,
    )

with aba_entrada:
    st.dataframe(dataframe_entrada, width="stretch", hide_index=True)

with aba_saida:
    st.dataframe(dataframe_filtrado, width="stretch", hide_index=True)
    st.download_button(
        "Baixar planilha exibida",
        data=arquivo_saida,
        file_name="solicitacoes_classificadas.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

with aba_resumo:
    col_categoria, col_risco = st.columns(2)
    with col_categoria:
        st.subheader("Por Categoria")
        st.dataframe(
            contar_por_coluna(dataframe_filtrado, "categoria_ia"),
            width="stretch",
            hide_index=True,
        )
    with col_risco:
        st.subheader("Por Risco")
        st.dataframe(
            contar_por_coluna(dataframe_filtrado, "risco"),
            width="stretch",
            hide_index=True,
        )

    st.subheader("Por Departamento")
    st.dataframe(
        contar_por_coluna(dataframe_filtrado, "departamento"),
        width="stretch",
        hide_index=True,
    )
