from __future__ import annotations

from pathlib import Path

import pandas as pd


COLUNAS_OBRIGATORIAS: tuple[str, ...] = (
    "id",
    "solicitante",
    "departamento",
    "tipo_solicitacao",
    "descricao",
    "prioridade",
    "status",
    "data_abertura",
)

EXTENSOES_EXCEL_PERMITIDAS: tuple[str, ...] = (".xlsx",)


class ValidacaoPlanilhaErro(ValueError):
    """Erro esperado para entradas de planilha invalidas."""


def validar_arquivo_excel(caminho: str | Path) -> Path:
    caminho_validado = Path(caminho)

    if not caminho_validado.exists():
        raise FileNotFoundError(f"Arquivo de entrada nao encontrado: {caminho_validado}")

    if not caminho_validado.is_file():
        raise ValidacaoPlanilhaErro("O caminho informado nao aponta para um arquivo.")

    if caminho_validado.suffix.lower() not in EXTENSOES_EXCEL_PERMITIDAS:
        raise ValidacaoPlanilhaErro("Formato invalido. Use um arquivo Excel .xlsx.")

    return caminho_validado


def validar_colunas_obrigatorias(dataframe: pd.DataFrame) -> None:
    if dataframe is None:
        raise ValidacaoPlanilhaErro("A planilha nao foi carregada corretamente.")

    colunas_existentes = set(dataframe.columns)
    colunas_faltantes = [
        coluna for coluna in COLUNAS_OBRIGATORIAS if coluna not in colunas_existentes
    ]

    if colunas_faltantes:
        colunas = ", ".join(colunas_faltantes)
        raise ValidacaoPlanilhaErro(f"Colunas obrigatorias ausentes: {colunas}")
