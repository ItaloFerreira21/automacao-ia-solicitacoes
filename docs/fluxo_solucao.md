# Fluxo da solucao

## Entrada

A entrada principal e uma planilha Excel `.xlsx` com as colunas:

- `id`
- `solicitante`
- `departamento`
- `tipo_solicitacao`
- `descricao`
- `prioridade`
- `status`
- `data_abertura`

O arquivo pode ser processado de duas formas:

- Via terminal, usando `data/solicitacoes_internas.xlsx`.
- Via Streamlit, fazendo upload de uma planilha `.xlsx`.

## Processamento

1. O sistema valida se o arquivo existe, quando executado por terminal.
2. O sistema valida se a extensao e `.xlsx`.
3. O `pandas` carrega os dados da planilha.
4. Os nomes das colunas sao normalizados com remocao de espacos laterais.
5. O sistema valida se todas as colunas obrigatorias existem.
6. Caso a planilha ja tenha colunas enriquecidas, essas colunas antigas sao removidas antes do reprocessamento.
7. O sistema seleciona o motor de classificacao.
8. Cada descricao e analisada pela estrategia configurada: regras locais, IA simulada, Gemini API ou modo hibrido.
9. O sistema gera categoria, resumo, prioridade sugerida, responsavel, proxima acao, risco e justificativa.

## Saida

A saida mantem as colunas originais e adiciona:

- `resumo`
- `categoria_ia`
- `prioridade_sugerida`
- `responsavel_sugerido`
- `proxima_acao`
- `risco`
- `justificativa`

No terminal, a saida e salva em:

```bash
data/solicitacoes_classificadas.xlsx
```

No Streamlit, a saida fica disponivel para visualizacao e download.

## RPA de arquivos

A RPA monitora uma pasta de entrada e processa arquivos `.xlsx` de forma automatizada.

Fluxo:

1. A planilha e colocada em `rpa/entrada`.
2. A RPA identifica arquivos pendentes.
3. Cada arquivo e validado e classificado.
4. A planilha enriquecida e salva em `rpa/saida`.
5. O arquivo original vai para `rpa/processados`.
6. Arquivos invalidos ou com erro vao para `rpa/erros`.
7. O erro e registrado em `rpa/erros/relatorio_erros.csv`.

O modo `--once` executa apenas um ciclo. Sem `--once`, a RPA roda continuamente usando o intervalo configurado.

## Interface Streamlit

A interface permite:

- enviar uma planilha;
- usar a planilha de exemplo local;
- selecionar planilhas geradas pela RPA em `rpa/saida`;
- selecionar o motor de classificacao;
- aplicar filtros por categoria, prioridade, risco, departamento e descricao;
- visualizar os dados originais;
- visualizar a planilha classificada;
- consultar metricas de solicitacoes, categorias, prioridade alta/critica e risco alto;
- consultar graficos de distribuicao por categoria, prioridade e risco;
- baixar a planilha enriquecida.

## Integracao futura com IA generativa

A evolucao prevista e substituir ou complementar as regras por palavra-chave com uma chamada controlada a uma API de IA generativa.

O arquivo `src/prompts.py` ja define um prompt estruturado com:

- contexto;
- objetivo;
- dados de entrada;
- formato esperado da saida;
- regras de classificacao;
- restricoes;
- criterios de qualidade;
- cuidados de seguranca e privacidade.

Mesmo com IA generativa, a recomendacao e manter validacoes deterministicas antes e depois da chamada ao modelo.

Na implementacao atual, o modo `gemini` valida a resposta JSON e usa fallback local se a chamada falhar.

O modo `hibrido` reduz chamadas externas ao usar regras primeiro e acionar Gemini apenas quando a regra retorna `Solicitacao Geral` ou encontra sinais de ambiguidade.

A IA nao controla o processo. Ela apoia a decisao gerando campos estruturados; o Python valida, controla, persiste e audita o fluxo.
