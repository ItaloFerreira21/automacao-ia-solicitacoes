# Documentacao tecnica

## Visao geral

O projeto `automacao-ia-solicitacoes` simula uma automacao corporativa para leitura, validacao, classificacao e enriquecimento de solicitacoes internas registradas em planilha Excel.

A versao atual nao usa API real de IA. A classificacao e feita por regras baseadas em palavras-chave, mantendo o comportamento simples, auditavel e testavel.

## Componentes principais

- `src/main.py`: orquestra leitura, validacao, enriquecimento e salvamento da planilha.
- `src/validadores.py`: valida existencia do arquivo, extensao `.xlsx` e colunas obrigatorias.
- `src/utils.py`: centraliza leitura e escrita de planilhas, incluindo suporte a upload em memoria.
- `src/classificador.py`: concentra a camada de classificacao, com contrato comum para regras locais e IA simulada.
- `src/prompts.py`: define prompt estruturado para futura integracao com IA generativa.
- `app.py`: interface Streamlit para demonstracao visual.
- `src/rpa.py`: automacao de pasta para processar planilhas recebidas.
- `tests/`: cobre validacoes, leitura, classificacao e geracao de Excel em memoria.

## Fluxo de processamento

1. A planilha de entrada e carregada.
2. O arquivo e validado quanto a extensao e estrutura.
3. As colunas obrigatorias sao verificadas.
4. Cada solicitacao recebe campos enriquecidos.
5. A planilha final e salva em Excel ou disponibilizada para download via Streamlit.

## Regras de negocio

Categorias:

- `Analise de Dados`: relatorio, dashboard, indicador, metrica ou analise.
- `Automacao de Processo`: e-mail, aprovacao, tarefa repetitiva, envio automatico, rotina manual ou alerta.
- `Integracao de Sistemas`: API, integracao, sistema, banco de dados, webhook ou sincronizacao.
- `Inteligencia Artificial`: resumo, chatbot, prompt, IA, inteligencia artificial ou modelo generativo.
- `Solicitacao Geral`: fallback quando nenhuma regra e identificada.

Prioridades:

- `Baixa`
- `Media`
- `Alta`
- `Critica`

A prioridade sugerida considera a prioridade informada, palavras de urgencia e sinais de impacto operacional.

Riscos:

- `Baixo`: baixo impacto e ausencia de indicadores sensiveis.
- `Medio`: automacoes, IA, erros, retrabalho ou dependencia operacional moderada.
- `Alto`: integracoes, dados sensiveis, sistemas internos, exposicao de informacoes ou prioridade critica.

## Decisoes tecnicas

- `pandas` foi usado para manipulacao tabular.
- `openpyxl` foi usado como engine de leitura e escrita Excel.
- `pytest` cobre os comportamentos principais.
- `Streamlit` foi adicionado como camada demonstravel, sem misturar regra de negocio com interface.
- A classificacao e idempotente: uma planilha ja classificada pode ser reprocessada sem duplicar colunas calculadas.
- A camada de classificacao usa uma estrategia abstrata para permitir troca futura entre regras locais, IA simulada e API real.
- A interface usa filtros e graficos nativos do Streamlit para evitar dependencias visuais adicionais.
- A RPA usa varredura periodica de pasta, sem automacao insegura de tela.
- O Streamlit pode consumir a planilha de exemplo, upload manual ou arquivos gerados pela RPA.
- A RPA gera `relatorio_erros.csv` para apoiar auditoria operacional de arquivos invalidos.

## Camada de classificacao

A camada foi desenhada em torno de um contrato comum:

- Entrada: uma solicitacao representada como dicionario.
- Saida: `ResultadoClassificacao`, com resumo, categoria, prioridade, responsavel, proxima acao, risco e justificativa.

Estrategias atuais:

- `ClassificadorPorRegras`: implementacao padrao, deterministica e testavel.
- `ClassificadorIASimulado`: monta o prompt estruturado, nao chama API externa e usa regras locais como fallback.
- `ClassificadorGemini`: chama a Gemini API quando ha chave configurada e valida a resposta JSON antes de usar.
- `ClassificadorHibrido`: usa regras locais primeiro e aciona Gemini apenas para casos gerais ou ambiguos.

O modo pode ser configurado com `MODO_CLASSIFICADOR`:

- `regras`
- `ia_simulada`
- `gemini`
- `hibrido`

O Gemini usa `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_MAX_TENTATIVAS` e `GEMINI_INTERVALO_RETRY_SEGUNDOS`. Se a chave estiver ausente ou ocorrer erro de API/JSON, o fallback por regras e acionado. Erros temporarios, como `503 UNAVAILABLE` por alta demanda do modelo, passam por novas tentativas antes do fallback. Erros de cota esgotada, como `429 RESOURCE_EXHAUSTED` com mensagem de quota/plano, usam fallback direto.

## Papel da IA generativa

A IA generativa atua como camada de apoio a decisao. Ela interpreta solicitacoes internas e gera informacoes estruturadas para analise, priorizacao e tomada de decisao.

Responsabilidades da IA:

- resumir a solicitacao;
- classificar a categoria;
- sugerir prioridade;
- sugerir responsavel;
- identificar risco;
- sugerir proxima acao;
- gerar justificativa objetiva;
- padronizar a linguagem da analise.

Responsabilidades do codigo tradicional:

- validar arquivos e colunas obrigatorias;
- tratar campos vazios ou invalidos;
- controlar o fluxo de execucao;
- validar a resposta da IA;
- aplicar fallback quando a IA falhar;
- salvar a planilha final;
- registrar logs seguros;
- evitar exposicao de dados sensiveis.

Regra principal: a IA apoia a decisao, mas o sistema controla o processo.

## Limitacoes conhecidas

- As regras por palavra-chave nao entendem contexto semantico complexo.
- A classificacao depende da qualidade da descricao preenchida.
- A interface atual nao possui autenticacao.
- A planilha de exemplo contem dados ficticios e nao representa volume real corporativo.

## Possiveis melhorias

- Integrar uma API de IA generativa usando o prompt de `src/prompts.py`.
- Adicionar configuracao externa para palavras-chave e regras.
- Criar dashboard com graficos de volume por area, risco e prioridade.
- Adicionar autenticacao e controle de acesso em ambiente corporativo.
- Persistir historico em banco de dados.
- Implementar logs estruturados e monitoramento.
