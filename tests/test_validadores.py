from __future__ import annotations

import pandas as pd
import pytest

from src.utils import carregar_planilha
from src.validadores import (
    COLUNAS_OBRIGATORIAS,
    ValidacaoPlanilhaErro,
    validar_colunas_obrigatorias,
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


def test_validar_colunas_obrigatorias_com_sucesso() -> None:
    dataframe = criar_dataframe_valido()

    validar_colunas_obrigatorias(dataframe)


def test_validar_colunas_obrigatorias_informa_colunas_faltantes() -> None:
    dataframe = criar_dataframe_valido().drop(columns=["descricao", "status"])

    with pytest.raises(ValidacaoPlanilhaErro) as erro:
        validar_colunas_obrigatorias(dataframe)

    mensagem = str(erro.value)
    assert "descricao" in mensagem
    assert "status" in mensagem


def test_carregar_planilha_excel_com_colunas_validas(tmp_path) -> None:
    caminho = tmp_path / "solicitacoes_internas.xlsx"
    criar_dataframe_valido().to_excel(caminho, index=False)

    dataframe = carregar_planilha(caminho)

    assert list(dataframe.columns) == list(COLUNAS_OBRIGATORIAS)
    assert len(dataframe) == 1


def test_carregar_planilha_rejeita_extensao_invalida(tmp_path) -> None:
    caminho = tmp_path / "solicitacoes_internas.csv"
    caminho.write_text("id,solicitante\n1,Ana\n", encoding="utf-8")

    with pytest.raises(ValidacaoPlanilhaErro, match="Formato invalido"):
        carregar_planilha(caminho)
