# Seguranca

## Cuidados aplicados

- Segredos nao sao definidos no codigo.
- `.env` e ignorado pelo Git.
- `.env.example` contem apenas nomes de variaveis e valores ficticios.
- O sistema valida extensao de arquivo antes da leitura.
- O sistema valida colunas obrigatorias antes do processamento.
- Dados externos da planilha nao sao executados como codigo.
- Nao ha uso de `eval`, `exec` ou comandos de sistema baseados na planilha.
- Logs registram eventos operacionais sem imprimir conteudo completo das solicitacoes.
- Regras de negocio ficam separadas da interface e do ponto de entrada.
- A IA simulada nao envia dados para servicos externos.
- A integracao Gemini e opcional e usa fallback local quando nao ha chave ou ha erro de resposta.
- O modo hibrido reduz envio de dados a API externa ao chamar IA apenas quando necessario.
- A RPA processa apenas arquivos `.xlsx` e ignora arquivos temporarios do Excel iniciados com `~$`.
- A RPA registra erros em CSV sem incluir conteudo completo da planilha.
- A resposta da IA e validada antes de ser usada na planilha final.

## Boas praticas inspiradas no OWASP

- Validacao de entrada: arquivos e colunas sao verificados antes do uso.
- Principio do menor privilegio: a aplicacao nao precisa de acesso a recursos externos na versao atual.
- Seguranca por design: segredos sao preparados para uso via variaveis de ambiente.
- Tratamento de erros: falhas esperadas geram mensagens controladas.
- Evitar injecao: textos da planilha sao tratados como dados, nao como instrucoes executaveis.

## Dados sensiveis

Solicitacoes internas podem conter dados pessoais, financeiros, operacionais ou informacoes restritas.

Recomendacoes:

- Evitar inserir senhas, tokens, CPF, dados bancarios ou informacoes sigilosas na descricao.
- Mascarar ou remover dados sensiveis antes de enviar para uma API externa.
- Limitar quem pode acessar a interface em ambiente corporativo.
- Revisar politicas de retencao das planilhas geradas.

## Variaveis de ambiente

O projeto usa `.env.example` para documentar configuracoes esperadas:

- `PLANILHA_ENTRADA`
- `PLANILHA_SAIDA`
- `IA_API_KEY`

Chaves reais devem ficar apenas no `.env`, que nao deve ser versionado.

## Riscos conhecidos

- A interface Streamlit atual nao possui autenticacao.
- Uploads podem conter dados sensiveis se usados fora de ambiente controlado.
- Regras por palavra-chave podem classificar incorretamente solicitacoes ambiguas.
- Uma futura integracao com IA pode expor dados a terceiros se nao houver governanca adequada.
- O uso da Gemini API pode enviar conteudo da planilha para um provedor externo.
- Modo incorreto de classificacao pode gerar falha operacional se nao for validado.
- Pastas monitoradas por RPA podem receber arquivos indevidos se nao houver controle de acesso.

## Recomendacoes para ambiente corporativo

- Executar a aplicacao em rede interna ou ambiente autenticado.
- Definir limite de tamanho de upload.
- Registrar logs estruturados sem dados sensiveis.
- Revisar prompts e respostas da IA antes de automatizar decisoes.
- Usar apenas dados ficticios, anonimizados ou aprovados para envio a APIs externas.
- Validar politica de privacidade, retencao e uso de dados do provedor de IA antes de usar dados reais.
- Nunca permitir que a IA execute acoes criticas sem validacao do codigo.
- Adicionar aprovacao humana para solicitacoes de risco alto.
- Criar politica de descarte ou arquivamento das planilhas processadas.
- Restringir permissao de escrita na pasta de entrada da RPA.
