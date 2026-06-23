from __future__ import annotations

import json

import pandas as pd

from src.classificador import (
    CATEGORIA_ANALISE_DADOS,
    CATEGORIA_AUTOMACAO,
    CATEGORIA_GERAL,
    CATEGORIA_IA,
    CATEGORIA_INTEGRACAO,
    COLUNAS_ENRIQUECIDAS,
    ClassificacaoIAErro,
    ClassificadorGemini,
    ClassificadorHibrido,
    ClassificadorIASimulado,
    ClassificadorPorRegras,
    ResultadoClassificacao,
    classificar_categoria,
    classificar_risco,
    criar_classificador,
    deve_acionar_ia,
    enriquecer_solicitacoes,
    resumir_descricao,
    sugerir_prioridade,
    sugerir_responsavel,
    validar_resultado_classificacao,
)


def test_classificar_categoria_por_palavras_chave() -> None:
    assert classificar_categoria("Criar dashboard com métricas mensais.") == CATEGORIA_ANALISE_DADOS
    assert classificar_categoria("Automatizar envio automático de e-mail.") == CATEGORIA_AUTOMACAO
    assert classificar_categoria("Integrar sistema interno via API.") == CATEGORIA_INTEGRACAO
    assert classificar_categoria("Criar chatbot com IA generativa.") == CATEGORIA_IA


def test_classificar_categoria_padrao_como_solicitacao_geral() -> None:
    assert classificar_categoria("Atualizar orientacao interna da area.") == CATEGORIA_GERAL


def test_tratar_descricao_vazia() -> None:
    assert classificar_categoria("") == CATEGORIA_GERAL
    assert classificar_categoria(None) == CATEGORIA_GERAL
    assert resumir_descricao("") == "Descricao nao informada."


def test_sugerir_prioridade_considera_urgencia_palavras_e_impacto() -> None:
    assert sugerir_prioridade("Baixa", "Processo parado com bloqueio operacional.") == "Crítica"
    assert sugerir_prioridade("Média", "Existe erro recorrente e retrabalho.") == "Alta"
    assert sugerir_prioridade("Baixa", "Ajuste simples de cadastro.") == "Baixa"


def test_classificar_risco() -> None:
    assert classificar_risco("Integrar sistema interno via API.", CATEGORIA_INTEGRACAO, "Alta") == "Alto"
    assert classificar_risco("Processar dados sensíveis de clientes.", CATEGORIA_ANALISE_DADOS, "Média") == "Alto"
    assert classificar_risco("Ajuste simples de texto.", CATEGORIA_GERAL, "Baixa") == "Baixo"


def test_sugerir_responsavel_por_categoria() -> None:
    assert sugerir_responsavel(CATEGORIA_ANALISE_DADOS) == "Dados / BI"
    assert sugerir_responsavel(CATEGORIA_AUTOMACAO) == "TI / Automação"
    assert sugerir_responsavel(CATEGORIA_INTEGRACAO) == "TI / Desenvolvimento"
    assert sugerir_responsavel(CATEGORIA_IA) == "Inovação / IA"
    assert sugerir_responsavel(CATEGORIA_GERAL) == "Área responsável pelo processo"


def test_enriquecer_solicitacoes_adiciona_colunas_esperadas() -> None:
    dataframe = pd.DataFrame(
        [
            {
                "id": 1,
                "solicitante": "Ana Silva",
                "departamento": "Financeiro",
                "tipo_solicitacao": "Relatorio",
                "descricao": "Criar relatório de indicadores.",
                "prioridade": "Média",
                "status": "Aberta",
                "data_abertura": "2026-06-22",
            }
        ]
    )

    resultado = enriquecer_solicitacoes(dataframe)

    assert list(resultado.columns[-len(COLUNAS_ENRIQUECIDAS) :]) == list(COLUNAS_ENRIQUECIDAS)

    assert resultado.loc[0, "categoria_ia"] == CATEGORIA_ANALISE_DADOS
    assert resultado.loc[0, "responsavel_sugerido"] == "Dados / BI"


def test_enriquecer_solicitacoes_reprocessa_planilha_ja_classificada_sem_colunas_duplicadas() -> None:
    dataframe = pd.DataFrame(
        [
            {
                "id": 1,
                "solicitante": "Ana Silva",
                "departamento": "Financeiro",
                "tipo_solicitacao": "Relatorio",
                "descricao": "Criar relatório de indicadores.",
                "prioridade": "Média",
                "status": "Aberta",
                "data_abertura": "2026-06-22",
            }
        ]
    )

    primeira_saida = enriquecer_solicitacoes(dataframe)
    segunda_saida = enriquecer_solicitacoes(primeira_saida)

    assert not segunda_saida.columns.duplicated().any()
    assert list(segunda_saida.columns[-len(COLUNAS_ENRIQUECIDAS) :]) == list(COLUNAS_ENRIQUECIDAS)
    assert segunda_saida["categoria_ia"].nunique() == 1


def test_criar_classificador_por_modo() -> None:
    assert isinstance(criar_classificador("regras"), ClassificadorPorRegras)
    assert isinstance(criar_classificador("ia_simulada"), ClassificadorIASimulado)
    assert isinstance(criar_classificador("gemini", api_key=""), ClassificadorGemini)
    assert isinstance(criar_classificador("hibrido", api_key=""), ClassificadorHibrido)


def test_criar_classificador_rejeita_modo_invalido() -> None:
    try:
        criar_classificador("externo")
    except ValueError as erro:
        assert "Modo de classificador invalido" in str(erro)
    else:
        raise AssertionError("Modo invalido deveria gerar ValueError.")


def test_classificador_ia_simulado_usa_contrato_de_resultado() -> None:
    classificador = ClassificadorIASimulado()

    resultado = classificador.classificar(
        {
            "descricao": "Criar chatbot com IA para resumo de chamados.",
            "prioridade": "Alta",
        }
    )

    assert isinstance(resultado, ResultadoClassificacao)
    assert resultado.categoria_ia == CATEGORIA_IA
    assert resultado.responsavel_sugerido == "Inovação / IA"


def test_enriquecer_solicitacoes_aceita_classificador_customizado() -> None:
    class ClassificadorFixo:
        def classificar(self, solicitacao):
            return ResultadoClassificacao(
                resumo="Resumo fixo",
                categoria_ia=CATEGORIA_GERAL,
                prioridade_sugerida="Baixa",
            responsavel_sugerido="Area teste",
            proxima_acao="Acao teste",
            risco="Baixo",
            justificativa="Justificativa teste",
        )

    dataframe = pd.DataFrame(
        [
            {
                "id": 1,
                "solicitante": "Ana Silva",
                "departamento": "Financeiro",
                "tipo_solicitacao": "Relatorio",
                "descricao": "Criar relatório de indicadores.",
                "prioridade": "Média",
                "status": "Aberta",
                "data_abertura": "2026-06-22",
            }
        ]
    )

    resultado = enriquecer_solicitacoes(dataframe, ClassificadorFixo())

    assert resultado.loc[0, "resumo"] == "Resumo fixo"
    assert resultado.loc[0, "responsavel_sugerido"] == "Area teste"


def test_validar_resultado_classificacao_aceita_json_valido() -> None:
    resultado = validar_resultado_classificacao(
        {
            "resumo": "Resumo gerado",
            "categoria_ia": CATEGORIA_ANALISE_DADOS,
            "prioridade_sugerida": "Alta",
            "responsavel_sugerido": "Dados / BI",
            "proxima_acao": "Validar escopo.",
            "risco": "Médio",
            "justificativa": "A demanda envolve indicadores e impacto operacional.",
        }
    )

    assert resultado.categoria_ia == CATEGORIA_ANALISE_DADOS
    assert resultado.prioridade_sugerida == "Alta"


def test_validar_resultado_classificacao_rejeita_categoria_invalida() -> None:
    try:
        validar_resultado_classificacao(
            {
                "resumo": "Resumo gerado",
                "categoria_ia": "Categoria inexistente",
                "prioridade_sugerida": "Alta",
                "responsavel_sugerido": "Dados / BI",
                "proxima_acao": "Validar escopo.",
                "risco": "Médio",
                "justificativa": "A demanda envolve indicadores e impacto operacional.",
            }
        )
    except ClassificacaoIAErro as erro:
        assert "categoria invalida" in str(erro)
    else:
        raise AssertionError("Categoria invalida deveria gerar ClassificacaoIAErro.")


def test_classificador_gemini_sem_chave_usa_fallback_por_regras() -> None:
    classificador = ClassificadorGemini(api_key="")

    resultado = classificador.classificar(
        {
            "descricao": "Criar dashboard com indicadores financeiros.",
            "prioridade": "Média",
        }
    )

    assert resultado.categoria_ia == CATEGORIA_ANALISE_DADOS
    assert resultado.responsavel_sugerido == "Dados / BI"


def test_classificador_gemini_extrai_json_de_bloco_markdown() -> None:
    classificador = ClassificadorGemini(api_key="")
    dados = classificador._extrair_json(
        """```json
{
  "resumo": "Resumo gerado",
  "categoria_ia": "Análise de Dados",
  "prioridade_sugerida": "Alta",
  "responsavel_sugerido": "Dados / BI",
  "proxima_acao": "Validar escopo.",
  "risco": "Médio",
  "justificativa": "A demanda envolve indicadores e impacto operacional."
}
```"""
    )

    assert dados["categoria_ia"] == CATEGORIA_ANALISE_DADOS


def test_classificador_gemini_desabilita_chamadas_apos_primeira_falha() -> None:
    class ClassificadorGeminiFalho(ClassificadorGemini):
        def __init__(self):
            super().__init__(api_key="chave-ficticia", intervalo_retry=0)
            self.chamadas = 0

        def _gerar_resposta(self, prompt: str) -> str:
            self.chamadas += 1
            raise RuntimeError("falha simulada")

    classificador = ClassificadorGeminiFalho()
    solicitacao = {
        "descricao": "Atualizar processo interno sem detalhes.",
        "prioridade": "Média",
    }

    primeiro = classificador.classificar(solicitacao)
    segundo = classificador.classificar(solicitacao)

    assert primeiro.categoria_ia == CATEGORIA_GERAL
    assert segundo.categoria_ia == CATEGORIA_GERAL
    assert classificador.chamadas == 1


def test_classificador_gemini_tenta_novamente_em_erro_transitorio() -> None:
    class ClassificadorGeminiInstavel(ClassificadorGemini):
        def __init__(self):
            super().__init__(
                api_key="chave-ficticia",
                max_tentativas=3,
                intervalo_retry=0,
            )
            self.chamadas = 0

        def _gerar_resposta(self, prompt: str) -> str:
            self.chamadas += 1
            if self.chamadas < 3:
                raise RuntimeError("503 UNAVAILABLE high demand")

            return json.dumps(
                {
                    "resumo": "Resumo gerado pela IA",
                    "categoria_ia": "Análise de Dados",
                    "prioridade_sugerida": "Alta",
                    "responsavel_sugerido": "Dados / BI",
                    "proxima_acao": "Validar indicadores necessários.",
                    "risco": "Médio",
                    "justificativa": "A solicitação envolve indicadores corporativos.",
                }
            )

    classificador = ClassificadorGeminiInstavel()

    resultado = classificador.classificar(
        {
            "descricao": "Criar dashboard executivo com indicadores.",
            "prioridade": "Alta",
        }
    )

    assert resultado.resumo == "Resumo gerado pela IA"
    assert resultado.categoria_ia == CATEGORIA_ANALISE_DADOS
    assert classificador.chamadas == 3


def test_classificador_gemini_nao_tenta_novamente_quando_cota_esgotada() -> None:
    class ClassificadorGeminiSemCota(ClassificadorGemini):
        def __init__(self):
            super().__init__(
                api_key="chave-ficticia",
                max_tentativas=3,
                intervalo_retry=0,
            )
            self.chamadas = 0

        def _gerar_resposta(self, prompt: str) -> str:
            self.chamadas += 1
            raise RuntimeError(
                "429 RESOURCE_EXHAUSTED You exceeded your current quota, "
                "please check your plan and billing details."
            )

    classificador = ClassificadorGeminiSemCota()

    resultado = classificador.classificar(
        {
            "descricao": "Avaliar melhoria operacional.",
            "prioridade": "Média",
        }
    )

    assert resultado.categoria_ia == CATEGORIA_GERAL
    assert classificador.chamadas == 1


def test_deve_acionar_ia_para_categoria_geral_ou_ambiguidade() -> None:
    resultado_geral = ResultadoClassificacao(
        resumo="Resumo",
        categoria_ia=CATEGORIA_GERAL,
        prioridade_sugerida="Média",
        responsavel_sugerido="Area",
        proxima_acao="Acao",
        risco="Baixo",
        justificativa="Justificativa",
    )
    resultado_dados = ResultadoClassificacao(
        resumo="Resumo",
        categoria_ia=CATEGORIA_ANALISE_DADOS,
        prioridade_sugerida="Média",
        responsavel_sugerido="Dados / BI",
        proxima_acao="Acao",
        risco="Baixo",
        justificativa="Justificativa",
    )

    assert deve_acionar_ia(resultado_geral, "Atualizar processo interno.")
    assert deve_acionar_ia(resultado_dados, "Avaliar melhoria no dashboard gerencial.")
    assert not deve_acionar_ia(resultado_dados, "Criar dashboard de indicadores.")


def test_classificador_hibrido_nao_chama_ia_quando_regras_resolvem() -> None:
    class ClassificadorIAFalhaSeChamado:
        def classificar(self, solicitacao):
            raise AssertionError("IA nao deveria ser chamada.")

    classificador = ClassificadorHibrido(classificador_ia=ClassificadorIAFalhaSeChamado())

    resultado = classificador.classificar(
        {
            "descricao": "Criar dashboard de indicadores financeiros.",
            "prioridade": "Média",
        }
    )

    assert resultado.categoria_ia == CATEGORIA_ANALISE_DADOS


def test_classificador_hibrido_chama_ia_em_caso_ambiguo() -> None:
    class ClassificadorIAFixo:
        def classificar(self, solicitacao):
            return ResultadoClassificacao(
                resumo="Classificado pela IA",
                categoria_ia=CATEGORIA_AUTOMACAO,
                prioridade_sugerida="Alta",
                responsavel_sugerido="TI / Automação",
                proxima_acao="Validar fluxo.",
                risco="Médio",
                justificativa="A demanda indica oportunidade de automação.",
            )

    classificador = ClassificadorHibrido(classificador_ia=ClassificadorIAFixo())

    resultado = classificador.classificar(
        {
            "descricao": "Avaliar melhoria no fluxo financeiro com possivel ganho operacional.",
            "prioridade": "Média",
        }
    )

    assert resultado.resumo == "Classificado pela IA"
    assert resultado.categoria_ia == CATEGORIA_AUTOMACAO
