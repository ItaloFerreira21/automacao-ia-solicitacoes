from __future__ import annotations

from dataclasses import asdict
from dataclasses import dataclass
import json
import logging
import os
import re
import time
import unicodedata
from typing import Any, Mapping, Protocol

import pandas as pd

from src.prompts import montar_prompt_classificacao


logger = logging.getLogger(__name__)

CATEGORIA_ANALISE_DADOS = "Análise de Dados"
CATEGORIA_AUTOMACAO = "Automação de Processo"
CATEGORIA_INTEGRACAO = "Integração de Sistemas"
CATEGORIA_IA = "Inteligência Artificial"
CATEGORIA_GERAL = "Solicitação Geral"

COLUNAS_ENRIQUECIDAS: tuple[str, ...] = (
    "resumo",
    "categoria_ia",
    "prioridade_sugerida",
    "responsavel_sugerido",
    "proxima_acao",
    "risco",
    "justificativa",
)

MODO_CLASSIFICADOR_REGRAS = "regras"
MODO_CLASSIFICADOR_IA_SIMULADA = "ia_simulada"
MODO_CLASSIFICADOR_GEMINI = "gemini"
MODO_CLASSIFICADOR_HIBRIDO = "hibrido"

MODOS_CLASSIFICADOR_SUPORTADOS: tuple[str, ...] = (
    MODO_CLASSIFICADOR_REGRAS,
    MODO_CLASSIFICADOR_IA_SIMULADA,
    MODO_CLASSIFICADOR_GEMINI,
    MODO_CLASSIFICADOR_HIBRIDO,
)

CATEGORIAS_PERMITIDAS: tuple[str, ...] = (
    CATEGORIA_ANALISE_DADOS,
    CATEGORIA_AUTOMACAO,
    CATEGORIA_INTEGRACAO,
    CATEGORIA_IA,
    CATEGORIA_GERAL,
)

PRIORIDADES_PERMITIDAS: tuple[str, ...] = ("Baixa", "Média", "Alta", "Crítica")
RISCOS_PERMITIDOS: tuple[str, ...] = ("Baixo", "Médio", "Alto")

REGRAS_CATEGORIA: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        CATEGORIA_ANALISE_DADOS,
        ("relatorio", "dashboard", "indicador", "metrica", "analise"),
    ),
    (
        CATEGORIA_AUTOMACAO,
        (
            "e-mail",
            "email",
            "aprovacao",
            "tarefa repetitiva",
            "envio automatico",
            "rotina manual",
            "alerta",
        ),
    ),
    (
        CATEGORIA_INTEGRACAO,
        ("api", "integracao", "sistema", "banco de dados", "webhook", "sincronizacao"),
    ),
    (
        CATEGORIA_IA,
        ("resumo", "chatbot", "prompt", "ia", "inteligencia artificial", "modelo generativo"),
    ),
)

RESPONSAVEIS_POR_CATEGORIA: dict[str, str] = {
    CATEGORIA_ANALISE_DADOS: "Dados / BI",
    CATEGORIA_AUTOMACAO: "TI / Automação",
    CATEGORIA_INTEGRACAO: "TI / Desenvolvimento",
    CATEGORIA_IA: "Inovação / IA",
    CATEGORIA_GERAL: "Área responsável pelo processo",
}

NIVEIS_PRIORIDADE: dict[str, int] = {
    "baixa": 1,
    "media": 2,
    "alta": 3,
    "critica": 4,
}

ROTULOS_PRIORIDADE: dict[int, str] = {
    1: "Baixa",
    2: "Média",
    3: "Alta",
    4: "Crítica",
}

PALAVRAS_PRIORIDADE_CRITICA: tuple[str, ...] = (
    "critico",
    "critica",
    "bloqueio",
    "processo parado",
    "indisponivel",
)

PALAVRAS_PRIORIDADE_ALTA: tuple[str, ...] = (
    "urgente",
    "atraso",
    "erro",
    "prazo",
    "retrabalho",
)

PALAVRAS_IMPACTO_OPERACIONAL: tuple[str, ...] = (
    "impacto operacional",
    "operacional",
    "producao",
    "faturamento",
    "cliente",
    "clientes",
)

PALAVRAS_RISCO_ALTO: tuple[str, ...] = (
    "dados sensiveis",
    "informacao sensivel",
    "informacoes sensiveis",
    "senha",
    "cpf",
    "lgpd",
    "exposicao",
    "vazamento",
    "sistema interno",
    "banco de dados",
    "prazo critico",
    "muitas areas",
    "varias areas",
)

PALAVRAS_RISCO_MEDIO: tuple[str, ...] = (
    "erro",
    "prazo",
    "retrabalho",
    "aprovacao",
    "rotina manual",
    "alerta",
)

PALAVRAS_AMBIGUIDADE: tuple[str, ...] = (
    "avaliar",
    "melhorar",
    "otimizar",
    "entender",
    "definir",
    "apoio",
    "suporte",
    "ajudar",
    "ideia",
    "sugestao",
)


@dataclass(frozen=True)
class ResultadoClassificacao:
    resumo: str
    categoria_ia: str
    prioridade_sugerida: str
    responsavel_sugerido: str
    proxima_acao: str
    risco: str
    justificativa: str


class ClassificacaoIAErro(RuntimeError):
    """Erro esperado ao chamar ou interpretar uma classificacao por IA."""


def _ler_inteiro_env(nome: str, padrao: int) -> int:
    try:
        return int(os.getenv(nome, str(padrao)))
    except ValueError:
        logger.warning("Variavel %s invalida. Usando valor padrao: %s", nome, padrao)
        return padrao


def _ler_float_env(nome: str, padrao: float) -> float:
    try:
        return float(os.getenv(nome, str(padrao)))
    except ValueError:
        logger.warning("Variavel %s invalida. Usando valor padrao: %s", nome, padrao)
        return padrao


def _erro_gemini_transitorio(erro: Exception) -> bool:
    detalhe = normalizar_texto(str(erro))
    sinais_nao_transitorios = (
        "exceeded your current quota",
        "check your plan and billing",
        "quota exceeded",
        "billing details",
    )

    if any(sinal in detalhe for sinal in sinais_nao_transitorios):
        return False

    sinais_transitorios = (
        "503",
        "unavailable",
        "high demand",
        "temporarily",
        "rate limit",
        "timeout",
    )
    return any(sinal in detalhe for sinal in sinais_transitorios)


class EstrategiaClassificacao(Protocol):
    def classificar(self, solicitacao: Mapping[str, Any]) -> ResultadoClassificacao:
        """Classifica uma solicitacao e retorna os campos enriquecidos."""


def normalizar_texto(valor: Any) -> str:
    if valor is None:
        return ""

    try:
        if pd.isna(valor):
            return ""
    except TypeError:
        pass

    texto = str(valor).strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", texto)


def contem_palavra_chave(texto_normalizado: str, palavra_chave: str) -> bool:
    palavra_normalizada = normalizar_texto(palavra_chave)

    if not texto_normalizado or not palavra_normalizada:
        return False

    if palavra_normalizada == "ia":
        return re.search(r"(?<![a-z0-9])ia(?![a-z0-9])", texto_normalizado) is not None

    return palavra_normalizada in texto_normalizado


def contem_alguma_palavra(texto_normalizado: str, palavras_chave: tuple[str, ...]) -> bool:
    return any(contem_palavra_chave(texto_normalizado, palavra) for palavra in palavras_chave)


def classificar_categoria(descricao: Any) -> str:
    texto = normalizar_texto(descricao)

    for categoria, palavras_chave in REGRAS_CATEGORIA:
        if contem_alguma_palavra(texto, palavras_chave):
            return categoria

    return CATEGORIA_GERAL


def sugerir_responsavel(categoria: str) -> str:
    return RESPONSAVEIS_POR_CATEGORIA.get(categoria, RESPONSAVEIS_POR_CATEGORIA[CATEGORIA_GERAL])


def sugerir_prioridade(prioridade_informada: Any, descricao: Any) -> str:
    prioridade_base = normalizar_texto(prioridade_informada)
    texto = normalizar_texto(descricao)
    nivel = NIVEIS_PRIORIDADE.get(prioridade_base, NIVEIS_PRIORIDADE["media"])

    tem_impacto = contem_alguma_palavra(texto, PALAVRAS_IMPACTO_OPERACIONAL)
    tem_critico = contem_alguma_palavra(texto, PALAVRAS_PRIORIDADE_CRITICA)
    tem_alta = contem_alguma_palavra(texto, PALAVRAS_PRIORIDADE_ALTA)

    if tem_critico:
        nivel = 4
    elif tem_alta:
        nivel = max(nivel, 3)

    if tem_impacto:
        nivel = max(nivel, 3)
        if tem_critico or tem_alta:
            nivel = max(nivel, 4)

    return ROTULOS_PRIORIDADE[nivel]


def classificar_risco(descricao: Any, categoria: str, prioridade_sugerida: str) -> str:
    texto = normalizar_texto(descricao)

    if (
        categoria == CATEGORIA_INTEGRACAO
        or prioridade_sugerida == "Crítica"
        or contem_alguma_palavra(texto, PALAVRAS_RISCO_ALTO)
    ):
        return "Alto"

    if (
        prioridade_sugerida == "Alta"
        or categoria in (CATEGORIA_AUTOMACAO, CATEGORIA_IA)
        or contem_alguma_palavra(texto, PALAVRAS_RISCO_MEDIO)
    ):
        return "Médio"

    return "Baixo"


def resumir_descricao(descricao: Any, limite: int = 120) -> str:
    texto_original = "" if descricao is None else str(descricao).strip()

    try:
        if pd.isna(descricao):
            texto_original = ""
    except TypeError:
        pass

    texto = re.sub(r"\s+", " ", texto_original)

    if not texto:
        return "Descricao nao informada."

    if len(texto) <= limite:
        return texto

    return f"{texto[: limite - 3].rstrip()}..."


def sugerir_proxima_acao(categoria: str, prioridade_sugerida: str, risco: str) -> str:
    if risco == "Alto":
        return "Realizar avaliacao tecnica e de seguranca antes da execucao."

    if prioridade_sugerida in ("Alta", "Crítica"):
        return "Priorizar analise inicial e alinhar prazo com a area solicitante."

    if categoria == CATEGORIA_GERAL:
        return "Detalhar requisitos e encaminhar para a area responsavel."

    return "Registrar requisitos e validar escopo com a area solicitante."


def gerar_justificativa(
    categoria: str,
    prioridade_sugerida: str,
    risco: str,
    descricao: Any,
) -> str:
    texto = normalizar_texto(descricao)
    motivos: list[str] = []

    if categoria == CATEGORIA_GERAL:
        motivos.append("não foram identificadas palavras-chave suficientes para uma categoria específica")
    else:
        motivos.append(f"a solicitação apresenta sinais de {categoria}")

    if prioridade_sugerida in ("Alta", "Crítica"):
        motivos.append(f"a prioridade sugerida é {prioridade_sugerida} devido a urgência ou impacto operacional")

    if risco == "Alto":
        motivos.append("o risco é alto por envolver impacto crítico, integração ou possível dado sensível")
    elif risco == "Médio":
        motivos.append("o risco é médio por envolver automação, IA ou dependência operacional")

    if contem_alguma_palavra(texto, PALAVRAS_AMBIGUIDADE):
        motivos.append("há sinais de ambiguidade que exigem melhor detalhamento")

    return "A análise indica que " + "; ".join(motivos) + "."


def deve_acionar_ia(resultado_regras: ResultadoClassificacao, descricao: Any) -> bool:
    texto = normalizar_texto(descricao)

    return (
        resultado_regras.categoria_ia == CATEGORIA_GERAL
        or contem_alguma_palavra(texto, PALAVRAS_AMBIGUIDADE)
    )


def validar_resultado_classificacao(dados: Mapping[str, Any]) -> ResultadoClassificacao:
    campos_faltantes = [campo for campo in COLUNAS_ENRIQUECIDAS if campo not in dados]

    if campos_faltantes:
        campos = ", ".join(campos_faltantes)
        raise ClassificacaoIAErro(f"Resposta da IA sem campos obrigatorios: {campos}")

    resultado = ResultadoClassificacao(
        resumo=str(dados["resumo"]).strip() or "Descricao nao informada.",
        categoria_ia=str(dados["categoria_ia"]).strip(),
        prioridade_sugerida=str(dados["prioridade_sugerida"]).strip(),
        responsavel_sugerido=str(dados["responsavel_sugerido"]).strip(),
        proxima_acao=str(dados["proxima_acao"]).strip(),
        risco=str(dados["risco"]).strip(),
        justificativa=str(dados["justificativa"]).strip(),
    )

    if not resultado.justificativa:
        raise ClassificacaoIAErro("Resposta da IA contem justificativa vazia.")

    if resultado.categoria_ia not in CATEGORIAS_PERMITIDAS:
        raise ClassificacaoIAErro("Resposta da IA contem categoria invalida.")

    if resultado.prioridade_sugerida not in PRIORIDADES_PERMITIDAS:
        raise ClassificacaoIAErro("Resposta da IA contem prioridade invalida.")

    if resultado.risco not in RISCOS_PERMITIDOS:
        raise ClassificacaoIAErro("Resposta da IA contem risco invalido.")

    return resultado


class ClassificadorPorRegras:
    def classificar(self, solicitacao: Mapping[str, Any]) -> ResultadoClassificacao:
        descricao = solicitacao.get("descricao")
        prioridade = solicitacao.get("prioridade")

        resumo = resumir_descricao(descricao)
        categoria = classificar_categoria(descricao)
        prioridade_sugerida = sugerir_prioridade(prioridade, descricao)
        responsavel = sugerir_responsavel(categoria)
        risco = classificar_risco(descricao, categoria, prioridade_sugerida)
        proxima_acao = sugerir_proxima_acao(categoria, prioridade_sugerida, risco)
        justificativa = gerar_justificativa(categoria, prioridade_sugerida, risco, descricao)

        return ResultadoClassificacao(
            resumo=resumo,
            categoria_ia=categoria,
            prioridade_sugerida=prioridade_sugerida,
            responsavel_sugerido=responsavel,
            proxima_acao=proxima_acao,
            risco=risco,
            justificativa=justificativa,
        )


class ClassificadorIASimulado:
    """Prepara o caminho de IA sem realizar chamadas externas."""

    def __init__(self, fallback: EstrategiaClassificacao | None = None) -> None:
        self.fallback = fallback or ClassificadorPorRegras()

    def classificar(self, solicitacao: Mapping[str, Any]) -> ResultadoClassificacao:
        prompt = montar_prompt_classificacao(dict(solicitacao))

        if not prompt.strip():
            raise ValueError("Prompt de classificacao nao pode ser vazio.")

        return self.fallback.classificar(solicitacao)


class ClassificadorGemini:
    """Classificador com Gemini API e fallback por regras."""

    def __init__(
        self,
        api_key: str | None = None,
        modelo: str | None = None,
        fallback: EstrategiaClassificacao | None = None,
        max_tentativas: int | None = None,
        intervalo_retry: float | None = None,
    ) -> None:
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        self.modelo = modelo or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.fallback = fallback or ClassificadorPorRegras()
        self.max_tentativas = max(1, max_tentativas or _ler_inteiro_env("GEMINI_MAX_TENTATIVAS", 3))
        self.intervalo_retry = max(
            0.0,
            intervalo_retry
            if intervalo_retry is not None
            else _ler_float_env("GEMINI_INTERVALO_RETRY_SEGUNDOS", 1.0),
        )
        self._fallback_sem_chave_logado = False
        self._gemini_desabilitado_por_erro = False

    def classificar(self, solicitacao: Mapping[str, Any]) -> ResultadoClassificacao:
        if not self.api_key:
            if not self._fallback_sem_chave_logado:
                logger.info("Gemini API sem chave configurada. Usando fallback por regras.")
                self._fallback_sem_chave_logado = True
            return self.fallback.classificar(solicitacao)

        if self._gemini_desabilitado_por_erro:
            return self.fallback.classificar(solicitacao)

        prompt = montar_prompt_classificacao(dict(solicitacao))

        try:
            resposta = self._gerar_resposta_com_tentativas(prompt)
            dados = self._extrair_json(resposta)
            resultado = validar_resultado_classificacao(dados)
            logger.info("Classificacao realizada via Gemini API. Modelo: %s", self.modelo)
            return resultado
        except Exception as erro:
            self._gemini_desabilitado_por_erro = True
            logger.warning(
                "Falha na classificacao via Gemini API. Modelo: %s. "
                "Usando fallback por regras. Motivo: %s. Detalhe: %s",
                self.modelo,
                erro.__class__.__name__,
                str(erro)[:180],
            )
            return self.fallback.classificar(solicitacao)

    def _gerar_resposta_com_tentativas(self, prompt: str) -> str:
        ultima_falha: Exception | None = None

        for tentativa in range(1, self.max_tentativas + 1):
            try:
                return self._gerar_resposta(prompt)
            except Exception as erro:
                ultima_falha = erro

                if tentativa >= self.max_tentativas or not _erro_gemini_transitorio(erro):
                    raise

                logger.info(
                    "Gemini indisponivel temporariamente. Tentativa %s/%s. "
                    "Modelo: %s. Motivo: %s",
                    tentativa,
                    self.max_tentativas,
                    self.modelo,
                    erro.__class__.__name__,
                )

                if self.intervalo_retry > 0:
                    time.sleep(self.intervalo_retry)

        if ultima_falha is not None:
            raise ultima_falha

        raise ClassificacaoIAErro("Falha inesperada ao gerar resposta da Gemini API.")

    def _gerar_resposta(self, prompt: str) -> str:
        try:
            from google import genai
        except ImportError as erro:
            raise ClassificacaoIAErro("Pacote google-genai nao instalado.") from erro

        client = genai.Client(api_key=self.api_key)
        response = client.models.generate_content(
            model=self.modelo,
            contents=prompt,
            config={
                "response_mime_type": "application/json",
            },
        )
        return str(response.text or "")

    def _extrair_json(self, texto: str) -> Mapping[str, Any]:
        conteudo = texto.strip()

        if conteudo.startswith("```"):
            conteudo = re.sub(r"^```(?:json)?", "", conteudo, flags=re.IGNORECASE).strip()
            conteudo = re.sub(r"```$", "", conteudo).strip()

        try:
            dados = json.loads(conteudo)
        except json.JSONDecodeError as erro:
            raise ClassificacaoIAErro("Resposta da IA nao e um JSON valido.") from erro

        if not isinstance(dados, dict):
            raise ClassificacaoIAErro("Resposta da IA deve ser um objeto JSON.")

        return dados


class ClassificadorHibrido:
    """Usa regras primeiro e aciona Gemini apenas em casos ambiguos."""

    def __init__(
        self,
        classificador_regras: ClassificadorPorRegras | None = None,
        classificador_ia: EstrategiaClassificacao | None = None,
    ) -> None:
        self.classificador_regras = classificador_regras or ClassificadorPorRegras()
        self.classificador_ia = classificador_ia or ClassificadorGemini(
            fallback=self.classificador_regras
        )

    def classificar(self, solicitacao: Mapping[str, Any]) -> ResultadoClassificacao:
        resultado_regras = self.classificador_regras.classificar(solicitacao)

        if not deve_acionar_ia(resultado_regras, solicitacao.get("descricao")):
            logger.info("Classificacao hibrida resolvida por regras locais.")
            return resultado_regras

        logger.info("Classificacao hibrida acionando IA para solicitacao ambigua.")
        return self.classificador_ia.classificar(solicitacao)


def criar_classificador(
    modo: str | None = None,
    api_key: str | None = None,
) -> EstrategiaClassificacao:
    modo_normalizado = normalizar_texto(modo or MODO_CLASSIFICADOR_REGRAS)

    if modo_normalizado == MODO_CLASSIFICADOR_REGRAS:
        return ClassificadorPorRegras()

    if modo_normalizado == MODO_CLASSIFICADOR_IA_SIMULADA:
        return ClassificadorIASimulado()

    if modo_normalizado == MODO_CLASSIFICADOR_GEMINI:
        return ClassificadorGemini(api_key=api_key)

    if modo_normalizado == MODO_CLASSIFICADOR_HIBRIDO:
        return ClassificadorHibrido(
            classificador_ia=ClassificadorGemini(api_key=api_key),
        )

    modos = ", ".join(MODOS_CLASSIFICADOR_SUPORTADOS)
    raise ValueError(f"Modo de classificador invalido: {modo}. Use: {modos}.")


def enriquecer_solicitacoes(
    dataframe: pd.DataFrame,
    classificador: EstrategiaClassificacao | None = None,
) -> pd.DataFrame:
    resultado = dataframe.drop(
        columns=[coluna for coluna in COLUNAS_ENRIQUECIDAS if coluna in dataframe.columns],
        errors="ignore",
    ).copy()
    colunas_originais = list(resultado.columns)
    estrategia = classificador or ClassificadorPorRegras()

    classificacoes = pd.DataFrame(
        [
            asdict(estrategia.classificar(solicitacao))
            for solicitacao in resultado.to_dict(orient="records")
        ],
        columns=COLUNAS_ENRIQUECIDAS,
    )
    resultado = pd.concat(
        [
            resultado.reset_index(drop=True),
            classificacoes.reset_index(drop=True),
        ],
        axis=1,
    )

    return resultado[colunas_originais + list(COLUNAS_ENRIQUECIDAS)]
