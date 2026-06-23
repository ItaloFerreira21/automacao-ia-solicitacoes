from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.rpa import (
    executar_ciclo_rpa,
    listar_planilhas_pendentes,
    montar_nome_saida,
    salvar_arquivo_entrada_rpa,
)
from src.validadores import COLUNAS_OBRIGATORIAS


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


def test_montar_nome_saida() -> None:
    assert montar_nome_saida(Path("solicitacoes.xlsx")) == "solicitacoes_classificada.xlsx"


def test_listar_planilhas_pendentes_ignora_temporarios_e_outros_formatos(tmp_path) -> None:
    entrada = tmp_path / "entrada"
    entrada.mkdir()
    (entrada / "solicitacoes.xlsx").write_bytes(b"")
    (entrada / "~$solicitacoes.xlsx").write_bytes(b"")
    (entrada / "solicitacoes.csv").write_text("id", encoding="utf-8")

    pendentes = listar_planilhas_pendentes(entrada)

    assert [arquivo.name for arquivo in pendentes] == ["solicitacoes.xlsx"]


def test_executar_ciclo_rpa_processa_planilha_valida(tmp_path) -> None:
    entrada = tmp_path / "entrada"
    saida = tmp_path / "saida"
    processados = tmp_path / "processados"
    erros = tmp_path / "erros"
    entrada.mkdir()

    caminho_entrada = entrada / "solicitacoes.xlsx"
    criar_dataframe_valido().to_excel(caminho_entrada, index=False)

    resultados = executar_ciclo_rpa(
        entrada,
        saida,
        processados,
        erros,
        modo_classificador="regras",
    )

    assert len(resultados) == 1
    assert (saida / "solicitacoes_classificada.xlsx").exists()
    assert (processados / "solicitacoes.xlsx").exists()
    assert not caminho_entrada.exists()


def test_executar_ciclo_rpa_move_planilha_invalida_para_erros(tmp_path) -> None:
    entrada = tmp_path / "entrada"
    saida = tmp_path / "saida"
    processados = tmp_path / "processados"
    erros = tmp_path / "erros"
    entrada.mkdir()

    caminho_entrada = entrada / "solicitacoes_invalidas.xlsx"
    pd.DataFrame([{"id": 1}]).to_excel(caminho_entrada, index=False)

    resultados = executar_ciclo_rpa(
        entrada,
        saida,
        processados,
        erros,
        modo_classificador="regras",
    )

    assert resultados == []
    assert (erros / "solicitacoes_invalidas.xlsx").exists()
    assert (erros / "relatorio_erros.csv").exists()
    assert not caminho_entrada.exists()

    relatorio = pd.read_csv(erros / "relatorio_erros.csv")
    assert len(relatorio) == 1
    assert relatorio.loc[0, "arquivo"] == "solicitacoes_invalidas.xlsx"
    assert relatorio.loc[0, "tipo_erro"] == "ValidacaoPlanilhaErro"
    assert "Colunas obrigatorias ausentes" in relatorio.loc[0, "mensagem"]


def test_salvar_arquivo_entrada_rpa_salva_com_nome_seguro(tmp_path) -> None:
    destino = salvar_arquivo_entrada_rpa("../solicitacoes.xlsx", b"conteudo", tmp_path)

    assert destino == tmp_path / "solicitacoes.xlsx"
    assert destino.read_bytes() == b"conteudo"


def test_salvar_arquivo_entrada_rpa_rejeita_extensao_invalida(tmp_path) -> None:
    try:
        salvar_arquivo_entrada_rpa("solicitacoes.csv", b"conteudo", tmp_path)
    except ValueError as erro:
        assert "apenas arquivos .xlsx" in str(erro)
    else:
        raise AssertionError("Extensao invalida deveria gerar ValueError.")
