from __future__ import annotations

import unicodedata

from src.prompts import montar_prompt_classificacao


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto)
    return texto.encode("ascii", "ignore").decode("ascii")


def test_montar_prompt_classificacao_inclui_dados_da_solicitacao() -> None:
    prompt = montar_prompt_classificacao(
        {
            "id": 10,
            "solicitante": "Ana Silva",
            "departamento": "Financeiro",
            "tipo_solicitacao": "Relatorio",
            "descricao": "Criar dashboard de indicadores.",
            "prioridade": "Alta",
            "status": "Aberta",
            "data_abertura": "2026-06-22",
        }
    )

    assert "id: 10" in prompt
    assert "solicitante: Ana Silva" in prompt
    assert "descricao: Criar dashboard de indicadores." in prompt


def test_montar_prompt_classificacao_define_regras_restricoes_e_saida_json() -> None:
    prompt = normalizar(montar_prompt_classificacao({}))

    assert "Formato esperado da saida" in prompt
    assert '"categoria_ia"' in prompt
    assert '"prioridade_sugerida"' in prompt
    assert '"justificativa"' in prompt
    assert "Regras de classificacao" in prompt
    assert "Restricoes" in prompt
    assert "Cuidados com seguranca e privacidade" in prompt
