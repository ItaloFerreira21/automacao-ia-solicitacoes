from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from src.classificador import criar_classificador, enriquecer_solicitacoes
from src.utils import carregar_planilha, salvar_planilha
from src.validadores import ValidacaoPlanilhaErro


BASE_DIR = Path(__file__).resolve().parents[1]
CAMINHO_PADRAO_ENTRADA = BASE_DIR / "data" / "solicitacoes_internas.xlsx"
CAMINHO_PADRAO_SAIDA = BASE_DIR / "data" / "solicitacoes_classificadas.xlsx"

logger = logging.getLogger(__name__)


def configurar_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )


def obter_caminho_entrada() -> Path:
    load_dotenv(BASE_DIR / ".env")
    return Path(os.getenv("PLANILHA_ENTRADA", CAMINHO_PADRAO_ENTRADA))


def obter_caminho_saida() -> Path:
    load_dotenv(BASE_DIR / ".env")
    return Path(os.getenv("PLANILHA_SAIDA", CAMINHO_PADRAO_SAIDA))


def obter_modo_classificador() -> str:
    load_dotenv(BASE_DIR / ".env")
    return os.getenv("MODO_CLASSIFICADOR", "regras")


def executar(
    caminho_entrada: str | Path | None = None,
    caminho_saida: str | Path | None = None,
    modo_classificador: str | None = None,
):
    configurar_logging()
    entrada = Path(caminho_entrada) if caminho_entrada else obter_caminho_entrada()
    saida = Path(caminho_saida) if caminho_saida else obter_caminho_saida()
    modo = modo_classificador or obter_modo_classificador()
    classificador = criar_classificador(modo)

    logger.info("Iniciando leitura e validacao da planilha de entrada.")
    dataframe = carregar_planilha(entrada)
    logger.info("Validacao concluida com sucesso. Linhas carregadas: %s", len(dataframe))

    logger.info("Iniciando enriquecimento das solicitacoes. Modo: %s", modo)
    dataframe_enriquecido = enriquecer_solicitacoes(dataframe, classificador)
    caminho_saida_gerado = salvar_planilha(dataframe_enriquecido, saida)
    logger.info("Processamento concluido. Arquivo gerado: %s", caminho_saida_gerado)

    return dataframe_enriquecido


if __name__ == "__main__":
    try:
        executar()
    except (FileNotFoundError, ValidacaoPlanilhaErro) as erro:
        logger.error("Processamento interrompido: %s", erro)
        raise SystemExit(1) from erro
