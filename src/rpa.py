from __future__ import annotations

import argparse
import csv
import logging
import os
from pathlib import Path
import shutil
import time

from dotenv import load_dotenv

from src.classificador import criar_classificador, enriquecer_solicitacoes
from src.main import BASE_DIR, configurar_logging, obter_modo_classificador
from src.utils import carregar_planilha, salvar_planilha


PASTA_RPA = BASE_DIR / "rpa"
PASTA_ENTRADA_PADRAO = PASTA_RPA / "entrada"
PASTA_SAIDA_PADRAO = PASTA_RPA / "saida"
PASTA_PROCESSADOS_PADRAO = PASTA_RPA / "processados"
PASTA_ERROS_PADRAO = PASTA_RPA / "erros"
NOME_RELATORIO_ERROS = "relatorio_erros.csv"

logger = logging.getLogger(__name__)


def carregar_configuracao_rpa() -> tuple[Path, Path, Path, Path, int]:
    load_dotenv(BASE_DIR / ".env")

    entrada = Path(os.getenv("RPA_PASTA_ENTRADA", PASTA_ENTRADA_PADRAO))
    saida = Path(os.getenv("RPA_PASTA_SAIDA", PASTA_SAIDA_PADRAO))
    processados = Path(os.getenv("RPA_PASTA_PROCESSADOS", PASTA_PROCESSADOS_PADRAO))
    erros = Path(os.getenv("RPA_PASTA_ERROS", PASTA_ERROS_PADRAO))
    intervalo = int(os.getenv("RPA_INTERVALO_SEGUNDOS", "30"))

    return entrada, saida, processados, erros, intervalo


def preparar_pastas(*pastas: Path) -> None:
    for pasta in pastas:
        pasta.mkdir(parents=True, exist_ok=True)


def listar_planilhas_pendentes(pasta_entrada: Path) -> list[Path]:
    if not pasta_entrada.exists():
        return []

    return sorted(
        caminho
        for caminho in pasta_entrada.iterdir()
        if caminho.is_file()
        and caminho.suffix.lower() == ".xlsx"
        and not caminho.name.startswith("~$")
    )


def montar_nome_saida(caminho_entrada: Path) -> str:
    return f"{caminho_entrada.stem}_classificada.xlsx"


def mover_com_nome_unico(origem: Path, destino_pasta: Path) -> Path:
    destino_pasta.mkdir(parents=True, exist_ok=True)
    destino = destino_pasta / origem.name

    if not destino.exists():
        shutil.move(str(origem), str(destino))
        return destino

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    destino = destino_pasta / f"{origem.stem}_{timestamp}{origem.suffix}"
    shutil.move(str(origem), str(destino))
    return destino


def montar_caminho_unico(destino_pasta: Path, nome_arquivo: str) -> Path:
    destino_pasta.mkdir(parents=True, exist_ok=True)
    nome_seguro = Path(nome_arquivo).name
    destino = destino_pasta / nome_seguro

    if not destino.exists():
        return destino

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    return destino_pasta / f"{destino.stem}_{timestamp}{destino.suffix}"


def salvar_arquivo_entrada_rpa(
    nome_arquivo: str,
    conteudo: bytes,
    pasta_entrada: Path,
) -> Path:
    nome_seguro = Path(nome_arquivo).name

    if Path(nome_seguro).suffix.lower() != ".xlsx":
        raise ValueError("A RPA aceita apenas arquivos .xlsx.")

    destino = montar_caminho_unico(pasta_entrada, nome_seguro)
    destino.write_bytes(conteudo)
    return destino


def registrar_erro_rpa(
    pasta_erros: Path,
    arquivo: str,
    tipo_erro: str,
    mensagem: str,
    destino_arquivo: Path,
) -> Path:
    pasta_erros.mkdir(parents=True, exist_ok=True)
    caminho_relatorio = pasta_erros / NOME_RELATORIO_ERROS
    criar_cabecalho = not caminho_relatorio.exists()

    with caminho_relatorio.open("a", newline="", encoding="utf-8") as arquivo_csv:
        campos = ["data_hora", "arquivo", "tipo_erro", "mensagem", "destino_arquivo"]
        writer = csv.DictWriter(arquivo_csv, fieldnames=campos)

        if criar_cabecalho:
            writer.writeheader()

        writer.writerow(
            {
                "data_hora": time.strftime("%Y-%m-%d %H:%M:%S"),
                "arquivo": arquivo,
                "tipo_erro": tipo_erro,
                "mensagem": mensagem,
                "destino_arquivo": str(destino_arquivo),
            }
        )

    return caminho_relatorio


def processar_planilha_rpa(
    caminho_entrada: Path,
    pasta_saida: Path,
    pasta_processados: Path,
    pasta_erros: Path,
    modo_classificador: str,
) -> Path | None:
    try:
        logger.info("RPA processando arquivo: %s", caminho_entrada.name)
        dataframe = carregar_planilha(caminho_entrada)
        classificador = criar_classificador(modo_classificador)
        dataframe_enriquecido = enriquecer_solicitacoes(dataframe, classificador)

        caminho_saida = pasta_saida / montar_nome_saida(caminho_entrada)
        salvar_planilha(dataframe_enriquecido, caminho_saida)
        mover_com_nome_unico(caminho_entrada, pasta_processados)

        logger.info("RPA concluiu arquivo: %s", caminho_saida.name)
        return caminho_saida
    except Exception as erro:
        logger.error(
            "RPA falhou ao processar arquivo %s. Motivo: %s",
            caminho_entrada.name,
            erro.__class__.__name__,
        )
        destino_erro = mover_com_nome_unico(caminho_entrada, pasta_erros)
        registrar_erro_rpa(
            pasta_erros=pasta_erros,
            arquivo=caminho_entrada.name,
            tipo_erro=erro.__class__.__name__,
            mensagem=str(erro),
            destino_arquivo=destino_erro,
        )
        return None


def executar_ciclo_rpa(
    pasta_entrada: Path,
    pasta_saida: Path,
    pasta_processados: Path,
    pasta_erros: Path,
    modo_classificador: str,
) -> list[Path]:
    preparar_pastas(pasta_entrada, pasta_saida, pasta_processados, pasta_erros)
    planilhas = listar_planilhas_pendentes(pasta_entrada)

    if not planilhas:
        logger.info("RPA nao encontrou planilhas pendentes.")
        return []

    resultados: list[Path] = []

    for planilha in planilhas:
        resultado = processar_planilha_rpa(
            planilha,
            pasta_saida,
            pasta_processados,
            pasta_erros,
            modo_classificador,
        )
        if resultado:
            resultados.append(resultado)

    return resultados


def executar_rpa(once: bool = False) -> None:
    configurar_logging()
    entrada, saida, processados, erros, intervalo = carregar_configuracao_rpa()
    modo = obter_modo_classificador()

    logger.info("RPA iniciada. Modo classificador: %s", modo)

    while True:
        executar_ciclo_rpa(entrada, saida, processados, erros, modo)

        if once:
            logger.info("RPA finalizada em modo execucao unica.")
            return

        time.sleep(intervalo)


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RPA para processar planilhas de solicitacoes.")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Executa apenas um ciclo de processamento e finaliza.",
    )
    return parser


if __name__ == "__main__":
    argumentos = criar_parser().parse_args()
    executar_rpa(once=argumentos.once)
