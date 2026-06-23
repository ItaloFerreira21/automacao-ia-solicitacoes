# Automação IA Solicitações

Projeto Python para estudo de automação corporativa, análise de solicitações internas e uso responsável de IA generativa como apoio à decisão.

A solução lê planilhas de solicitações, valida a estrutura dos dados, classifica cada demanda, sugere prioridade, responsável, risco, próxima ação e justificativa, além de disponibilizar os resultados por planilha, RPA de arquivos e interface Streamlit.

## Problema de Negócio

Empresas recebem solicitações internas por planilhas, e-mails ou formulários. Muitas dessas demandas precisam ser organizadas antes de chegar às áreas responsáveis.

Este projeto simula uma solução para:

- padronizar a análise de solicitações;
- reduzir triagem manual;
- apoiar priorização;
- identificar riscos;
- gerar uma base estruturada para gestores, BI ou automações;
- demonstrar uso prático de IA generativa com validação e fallback.

## Principais Recursos

- Leitura de planilhas Excel com `pandas`.
- Validação de arquivo e colunas obrigatórias.
- Classificação por regras locais.
- Integração opcional com Gemini API.
- Modo híbrido: regras primeiro, IA apenas em casos gerais ou ambíguos.
- Fallback automático para regras locais se a IA falhar.
- Interface Streamlit para análise visual.
- RPA de arquivos para processar planilhas em pasta de entrada.
- Relatório de erros da RPA.
- Testes automatizados com `pytest`.
- Documentação técnica, fluxo e segurança.

## Tecnologias

- Python 3
- pandas
- openpyxl
- python-dotenv
- pytest
- Streamlit
- Google Gen AI SDK (`google-genai`)
- logging

## Estrutura do Projeto

```text
automacao-ia-solicitacoes/
├── app.py
├── data/
│   ├── .gitkeep
│   ├── solicitacoes_internas.xlsx
│   └── solicitacoes_classificadas.xlsx
├── docs/
│   ├── documentacao_tecnica.md
│   ├── fluxo_solucao.md
│   └── seguranca.md
├── rpa/
│   ├── entrada/
│   ├── saida/
│   ├── processados/
│   └── erros/
├── src/
│   ├── __init__.py
│   ├── classificador.py
│   ├── main.py
│   ├── prompts.py
│   ├── rpa.py
│   ├── utils.py
│   └── validadores.py
├── tests/
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## Papel da IA Generativa

A IA generativa atua como camada de apoio à decisão. Ela não controla o sistema sozinha.

A IA pode:

- resumir a solicitação;
- classificar a categoria;
- sugerir prioridade;
- sugerir responsável;
- identificar risco;
- sugerir próxima ação;
- gerar justificativa objetiva;
- padronizar a linguagem da análise.

O código Python continua responsável por:

- validar arquivos e colunas;
- controlar o fluxo;
- tratar erros;
- validar a resposta da IA;
- aplicar fallback;
- salvar planilhas;
- registrar logs seguros;
- impedir execução insegura de dados externos.

Regra principal:

```text
A IA apoia a decisão, mas o sistema controla o processo.
```

## Colunas da Planilha de Entrada

A planilha de entrada deve conter:

- `id`
- `solicitante`
- `departamento`
- `tipo_solicitacao`
- `descricao`
- `prioridade`
- `status`
- `data_abertura`

O projeto já inclui uma planilha fictícia com 15 solicitações em:

```text
data/solicitacoes_internas.xlsx
```

## Colunas Geradas na Saída

A planilha final mantém os dados originais e adiciona:

- `resumo`
- `categoria_ia`
- `prioridade_sugerida`
- `responsavel_sugerido`
- `proxima_acao`
- `risco`
- `justificativa`

## Instalação

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuração

Crie um arquivo `.env` com base no `.env.example`:

```bash
cp .env.example .env
```

Exemplo:

```bash
PLANILHA_ENTRADA=data/solicitacoes_internas.xlsx
PLANILHA_SAIDA=data/solicitacoes_classificadas.xlsx
MODO_CLASSIFICADOR=hibrido

GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash
GEMINI_MAX_TENTATIVAS=3
GEMINI_INTERVALO_RETRY_SEGUNDOS=1

RPA_PASTA_ENTRADA=rpa/entrada
RPA_PASTA_SAIDA=rpa/saida
RPA_PASTA_PROCESSADOS=rpa/processados
RPA_PASTA_ERROS=rpa/erros
RPA_INTERVALO_SEGUNDOS=30
```

Nunca versionar `.env` com chave real.

## Motores de Classificação

O projeto suporta quatro modos:

- `regras`: classificação local por palavras-chave.
- `ia_simulada`: monta o prompt, mas usa regras como fallback sem chamar API externa.
- `gemini`: usa Gemini API quando `GEMINI_API_KEY` está configurada.
- `hibrido`: usa regras locais primeiro e chama Gemini apenas em casos gerais ou ambíguos.

Quando a Gemini retorna erro temporário, como `503 UNAVAILABLE` por alta demanda, o sistema tenta novamente conforme `GEMINI_MAX_TENTATIVAS` e depois usa fallback por regras. Quando o erro indica cota esgotada, como `429 RESOURCE_EXHAUSTED` com mensagem de quota/plano, o sistema cai direto no fallback para evitar consumo desnecessário de chamadas.

Recomendação para uso geral:

```bash
MODO_CLASSIFICADOR=hibrido
```

## Execução por Terminal

```bash
python3 -m src.main
```

Saída gerada:

```text
data/solicitacoes_classificadas.xlsx
```

## Interface Streamlit

Execute:

```bash
streamlit run app.py
```

A interface apresenta o painel:

```text
Triagem Inteligente de Solicitações Internas
Sistema de apoio à análise, classificação e priorização de solicitações corporativas.
```

Recursos da interface:

- seleção do motor de classificação;
- envio oficial de planilha para processamento pela RPA;
- análise da planilha de exemplo;
- análise de upload temporário;
- análise de planilhas processadas pela RPA em `rpa/saida`;
- filtros por categoria, prioridade, risco, departamento e descrição;
- cards com Total de Solicitações, Categorias Identificadas, Prioridade Alta/Crítica e Solicitações de Alto Risco;
- gráficos por Categoria, Prioridade Sugerida, Risco e Departamento;
- tabela de solicitações que merecem atenção;
- download da planilha exibida.

Fontes de dados disponíveis:

- `Analisar planilha de exemplo`: usa a base fictícia em `data/solicitacoes_internas.xlsx`.
- `Analisar upload temporário`: processa a planilha enviada apenas na sessão atual do Streamlit. O arquivo não é salvo automaticamente.
- `Analisar planilha processada pela RPA`: lê arquivos já processados e persistidos em `rpa/saida`.

Em um fluxo corporativo, o caminho mais auditável é usar a RPA para persistir entrada, saída, processados e erros.

Na barra lateral, a seção `Envio oficial para RPA` permite enviar uma planilha, salvar em `rpa/entrada`, executar um ciclo da RPA e gerar a saída persistida em `rpa/saida`.

## RPA de Arquivos

A RPA simula um robô corporativo que processa planilhas colocadas em uma pasta de entrada.

Pastas:

- `rpa/entrada`: planilhas pendentes.
- `rpa/saida`: planilhas classificadas.
- `rpa/processados`: arquivos originais processados com sucesso.
- `rpa/erros`: arquivos que falharam.

Executar uma vez:

```bash
python3 -m src.rpa --once
```

Executar continuamente:

```bash
python3 -m src.rpa
```

Quando um arquivo falha, a RPA registra:

```text
rpa/erros/relatorio_erros.csv
```

O relatório contém:

- data e hora;
- nome do arquivo;
- tipo do erro;
- mensagem;
- destino do arquivo movido.

## Testes

```bash
pytest
```

Ou, sem ativar o ambiente virtual:

```bash
.venv/bin/python -m pytest
```

## Segurança e Boas Práticas

- Segredos ficam no `.env`, não no código.
- `.env` é ignorado pelo Git.
- Arquivos de entrada são validados antes do processamento.
- Colunas obrigatórias são verificadas.
- Dados externos não são executados como código.
- Não há uso de `eval` ou `exec`.
- Logs não expõem chave, prompt completo ou conteúdo sensível.
- Respostas da IA são validadas antes de entrar na planilha.
- O sistema usa fallback por regras se a IA falhar.
- A RPA registra erros sem derrubar o lote inteiro.

Use apenas dados fictícios, anonimizados ou aprovados ao testar APIs externas.

## Documentação Complementar

- `docs/documentacao_tecnica.md`: visão técnica, regras, decisões e limitações.
- `docs/fluxo_solucao.md`: fluxo de entrada, processamento, saída, RPA e IA.
- `docs/seguranca.md`: práticas de segurança, riscos e recomendações.

## Possíveis Evoluções

- Cache de respostas da IA.
- Processamento em lote na Gemini API.
- Dashboard Power BI consumindo a planilha final.
- Notificação automática por e-mail ou Teams.
- Agendamento da RPA.
- Autenticação na interface Streamlit.
- Persistência em banco de dados.
