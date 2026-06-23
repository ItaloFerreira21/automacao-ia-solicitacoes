from __future__ import annotations

from io import BytesIO

import pandas as pd
import pytest

from src.utils import carregar_planilha_enviada, gerar_excel_em_memoria
from src.validadores import (
    COLUNAS_OBRIGATORIAS,
    ValidacaoPlanilhaErro,
)


def criar_dataframe_valido() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "id": 1,
                "solicitante": "Ana Silva",
                "departamento": "Financeiro",
                "tipo_solicitacao": "Relatorio",
                "descricao": "Criar relatorio mensal de indicadores.",
                "prioridade": "Media",
                "status": "Aberta",
                "data_abertura": "2026-06-22",
            }
        ],
        columns=COLUNAS_OBRIGATORIAS,
    )


def criar_excel_em_buffer(dataframe: pd.DataFrame) -> BytesIO:
    buffer = BytesIO()
    dataframe.to_excel(buffer, index=False)
    buffer.seek(0)
    return buffer


def test_carregar_planilha_enviada_com_colunas_validas() -> None:
    buffer = criar_excel_em_buffer(criar_dataframe_valido())

    dataframe = carregar_planilha_enviada("solicitacoes.xlsx", buffer)

    assert list(dataframe.columns) == list(COLUNAS_OBRIGATORIAS)
    assert len(dataframe) == 1


def test_carregar_planilha_enviada_rejeita_extensao_invalida() -> None:
    buffer = BytesIO(b"id,solicitante\n1,Ana\n")

    with pytest.raises(ValidacaoPlanilhaErro, match="Formato invalido"):
        carregar_planilha_enviada("solicitacoes.csv", buffer)


def test_gerar_excel_em_memoria() -> None:
    conteudo = gerar_excel_em_memoria(criar_dataframe_valido())

    assert conteudo.startswith(b"PK")
    assert len(conteudo) > 0
