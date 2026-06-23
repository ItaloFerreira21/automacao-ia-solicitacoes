from __future__ import annotations

from io import BytesIO
import logging
from pathlib import Path
from typing import BinaryIO

import pandas as pd

from src.validadores import (
    EXTENSOES_EXCEL_PERMITIDAS,
    ValidacaoPlanilhaErro,
    validar_arquivo_excel,
    validar_colunas_obrigatorias,
)


logger = logging.getLogger(__name__)


def carregar_planilha(caminho: str | Path) -> pd.DataFrame:
    caminho_validado = validar_arquivo_excel(caminho)

    try:
        dataframe = pd.read_excel(caminho_validado, engine="openpyxl")
    except Exception as erro:
        raise ValidacaoPlanilhaErro("Nao foi possivel ler a planilha de entrada.") from erro

    dataframe.columns = [str(coluna).strip() for coluna in dataframe.columns]
    validar_colunas_obrigatorias(dataframe)

    logger.info(
        "Planilha carregada e validada. Linhas: %s. Colunas: %s.",
        len(dataframe),
        len(dataframe.columns),
    )
    return dataframe


def carregar_planilha_enviada(nome_arquivo: str, arquivo: BinaryIO) -> pd.DataFrame:
    if Path(nome_arquivo).suffix.lower() not in EXTENSOES_EXCEL_PERMITIDAS:
        raise ValidacaoPlanilhaErro("Formato invalido. Use um arquivo Excel .xlsx.")

    try:
        arquivo.seek(0)
        dataframe = pd.read_excel(arquivo, engine="openpyxl")
    except Exception as erro:
        raise ValidacaoPlanilhaErro("Nao foi possivel ler a planilha enviada.") from erro

    dataframe.columns = [str(coluna).strip() for coluna in dataframe.columns]
    validar_colunas_obrigatorias(dataframe)
    return dataframe


def salvar_planilha(dataframe: pd.DataFrame, caminho: str | Path) -> Path:
    caminho_saida = Path(caminho)

    if caminho_saida.suffix.lower() != ".xlsx":
        raise ValidacaoPlanilhaErro("Formato de saida invalido. Use um arquivo Excel .xlsx.")

    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_excel(caminho_saida, index=False, engine="openpyxl")

    logger.info(
        "Planilha enriquecida salva. Linhas: %s. Colunas: %s.",
        len(dataframe),
        len(dataframe.columns),
    )
    return caminho_saida


def gerar_excel_em_memoria(dataframe: pd.DataFrame) -> bytes:
    buffer = BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        dataframe.to_excel(writer, index=False, sheet_name="Solicitacoes")

    return buffer.getvalue()
