# Gastos da Cota Parlamentar — Documentação

Atualizado em 30/11/2026.

## Ficha da ferramenta

| Campo | Preenchimento |
|---|---|
| Nome | Gastos da Cota Parlamentar (gastos-camara) |
| Responsável | Caio — [github.com/Caioviol2](https://github.com/Caioviol2) |
| Quem usa | Público geral (painel) e portfólio |
| Status | Em produção |
| Última atualização | 30/11/2026 |
| Link da página | https://caioviol2.github.io/gastos-camara/ |
| Automações | GitHub Actions: `Pipeline` (semanal) e `Testes` (a cada push) |
| Acesso necessário | Nenhum para ver o painel; permissão no repositório para alterar |

## 1. Visão geral

**O que é.** Um pipeline que baixa os gastos da cota parlamentar publicados pela Câmara, organiza em um data warehouse e publica um painel.

**Para que serve.** Transforma arquivos grandes e difíceis de ler em respostas diretas. Mostra quanto foi gasto, por quem, com o quê e com quais fornecedores, e aponta casos estatisticamente fora do padrão.

**O que entra e o que sai.** Entrada: arquivos anuais `Ano-AAAA.csv.zip` da Câmara. Saídas: banco DuckDB com as camadas raw, staging e marts; painel HTML; documentação do dbt.

**Fora do escopo.**
- Não cobre outras verbas: salário, verba de gabinete, auxílio-moradia.
- Não cobre o Senado.
- Não julga se uma despesa é irregular. Os pontos de atenção são só um filtro para olhar com cuidado.

## 2. Como funciona

```mermaid
flowchart LR
    A[1. Baixar] --> B[2. Carregar no DuckDB]
    B --> C[3. dbt: staging]
    C --> D[4. dbt: marts e pontos de atenção]
    D --> E[5. dbt: testes]
    E --> F[6. Exportar painel e publicar]
```

1. `pipeline/baixar.py` baixa `https://www.camara.leg.br/cotas/Ano-{ano}.csv.zip` dos últimos 3 anos e extrai o CSV para `data/raw/`.
2. `pipeline/carregar.py` lê todos os CSVs com o DuckDB e cria `raw.despesas`. Tudo entra como texto, com as colunas extras `arquivo` e `linha`. Em seguida confere se as colunas obrigatórias existem.
3. O dbt cria `staging.stg_despesas`: converte tipos, renomeia para português, remove o ponto final das categorias, separa CNPJ de CPF e marca as lideranças.
4. O dbt cria o fato, as dimensões, os agregados por ano e os modelos de pontos de atenção, no schema `marts`.
5. O dbt roda os 38 testes. Se um teste de erro falhar, a execução para e o painel não é publicado.
6. `pipeline/exportar.py` consulta os marts, embute o JSON no modelo HTML e gera `site/index.html`. A documentação do dbt vai para `site/dbt/`. O GitHub Actions publica a pasta `site/` no GitHub Pages.

**Regras de negócio.**

1. Todo valor somado é o **valor líquido** (`vlrLiquido`): o que a Câmara reembolsou, já descontada a glosa.
2. **Lideranças partidárias** (linhas sem UF e sem CPF) ficam fora do fato e dos rankings.
3. **Partido no ranking anual:** é o da última despesa do deputado naquele ano. **Partido na dimensão:** é o da despesa mais recente de todas.
4. **Média por partido/UF** = total ÷ número de deputados com despesa no ano.
5. **Nota repetida:** mesmo deputado, mesmo CNPJ/CPF, mesmo número de nota e mesmo valor, mais de uma vez. Ignora parcelas, notas sem número e valores zerados.
6. **Valor atípico:** acima do quantil 99,9% **e** mais de 10 vezes a mediana da mesma categoria no mesmo ano. A categoria precisa ter pelo menos 30 lançamentos.
7. **Fornecedor exclusivo:** CNPJ que recebeu R$ 30 mil ou mais no ano, de um único deputado.
8. Os limites das regras 6 e 7 ficam em `vars` no `dbt/dbt_project.yml`.

## 3. Como usar

**Ver o painel**

1. Abra https://caioviol2.github.io/gastos-camara/.
2. Escolha o ano no canto superior direito.
3. Use a busca da tabela de deputados para achar um nome, partido ou UF.
4. Em "Pontos de atenção", clique em **nota** para abrir o documento original na Câmara.

**Rodar no computador**

1. Instale as dependências: `pip install -r requirements-dev.txt`.
2. Rode `python -m pipeline executar --amostra` para um teste rápido com dados fictícios.
3. Rode `python -m pipeline executar` para usar os dados reais.
4. Abra `site/index.html`.

**Formato de entrada.** CSV da Câmara: UTF-8 com BOM, separador `;`, decimal com ponto, datas em ISO. Colunas obrigatórias: `config.COLUNAS_OBRIGATORIAS`.

**Formato de saída** (principais tabelas em `marts`):

| Tabela | Grão | Colunas principais |
|---|---|---|
| `fct_despesas` | uma despesa | deputado_id, ano, mes, categoria, fornecedor_documento, valor_liquido |
| `dim_deputado` | um deputado | deputado_id, nome, partido_atual, uf |
| `mart_deputados_ano` | deputado × ano | total_reembolsado, documentos, posicao |
| `mart_pontos_atencao` | um ponto | tipo, nome, fornecedor, valor, detalhe, url_documento |

**Quanto tempo leva.** Amostra: cerca de 10 segundos. Dados reais de 3 anos: de 2 a 5 minutos, a maior parte no download.

## 4. Componentes

| Componente | Tipo | Onde fica | Função |
|---|---|---|---|
| Pacote `pipeline` | Python | `pipeline/` | Orquestra as etapas |
| Projeto dbt | SQL + YAML | `dbt/` | Modelos, testes e documentação |
| Data warehouse | DuckDB | `data/warehouse.duckdb` (não versionado) | Armazena raw, staging e marts |
| Amostra | CSV fictício | `amostra/` | Testes e desenvolvimento |
| `Pipeline` | GitHub Actions | `.github/workflows/pipeline.yml` | Execução semanal e publicação |
| `Testes` | GitHub Actions | `.github/workflows/testes.yml` | Lint + pytest (com dbt) a cada push |
| Painel | HTML | GitHub Pages | Visualização |
| Fonte | Arquivos públicos | camara.leg.br/cotas | Dados da CEAP |

## 5. Módulos e modelos

*Este projeto não usa n8n; esta seção descreve os módulos Python e os modelos dbt na ordem de execução.*

| # | Peça | Tipo | O que faz |
|---|---|---|---|
| 1 | `pipeline/__main__.py` | Python | Comandos `executar`, `baixar`, `carregar`, `transformar`, `exportar` |
| 2 | `pipeline/baixar.py` | Python | Download com 3 tentativas; um 404 desiste na hora |
| 3 | `pipeline/carregar.py` | Python | `read_csv` do DuckDB → `raw.despesas`, com validação de colunas |
| 4 | `stg_despesas` | dbt view | Tipagem e limpeza |
| 5 | `fct_despesas`, `dim_deputado`, `dim_fornecedor` | dbt table | Modelo dimensional |
| 6 | `mart_*` | dbt table | Agregados por ano |
| 7 | `pa_*`, `mart_pontos_atencao` | dbt table | Anomalias |
| 8 | `dbt/tests/*.sql` | dbt test | Regras de negócio |
| 9 | `pipeline/transformar.py` | Python | Roda `dbt build` e `dbt docs generate --static` pelo `dbtRunner` |
| 10 | `pipeline/exportar.py` + `modelo_painel.html` | Python/HTML | Gera o painel |

**Tratamento de erro.**
- Falha de download, layout inesperado ou teste do dbt com erro: o comando termina com código 1, a execução do Actions fica vermelha e o painel anterior continua no ar.
- O teste `assert_liquido_igual_documento_menos_glosa` é só aviso (`warn`), porque há exceções legítimas, como compensação de bilhetes.

## 6. Implantação

1. Crie o repositório público no GitHub e envie o código.
2. Em **Settings → Pages → Source**, escolha **GitHub Actions**.
3. Em **Actions → Pipeline → Run workflow**, rode a primeira vez.
4. Confira o painel na URL do Pages e a documentação em `/dbt/`.

| Variável | Valor em produção |
|---|---|
| Agendamento | `cron: "23 10 * * 1"` (UTC) = segunda às 07:23 em SP |
| Anos processados | os 3 últimos (`config.anos_padrao`) ou o campo `anos` no Run workflow |
| Limites dos pontos de atenção | `vars` em `dbt/dbt_project.yml` |

## 7. Manutenção

- **Alterações comuns:**
  - Mudar os anos padrão: `anos_padrao` em `pipeline/config.py`.
  - Mudar a sensibilidade dos pontos de atenção: `vars` no `dbt_project.yml`.
  - Novo agregado: criar `dbt/models/marts/mart_x.sql`, documentar em `_marts.yml`, adicionar a consulta em `exportar.py` e o gráfico no `modelo_painel.html`.
- **Rotina de verificação:** olhar a aba Actions uma vez por semana.
- **Antes de alterar:** `python -m pipeline executar --amostra` e `pytest`.
- **Depois de alterar:**
  - Se mudar o formato da amostra, rode `python amostra/gerar_amostra.py`.
  - Atualize esta documentação e o histórico de versões.

## 8. Solução de problemas

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| "Colunas ausentes no arquivo da Câmara" | A Câmara mudou o layout | Ver as colunas novas no CSV e ajustar `stg_despesas.sql` e `COLUNAS_OBRIGATORIAS` |
| "falha ao baixar" | Site da Câmara fora do ar ou ano não publicado | Rodar de novo mais tarde, ou passar `--anos` só com anos publicados |
| Teste do dbt falhou | Dado novo quebrou uma regra | Ver no log qual teste falhou e rodar o SQL dele em `dbt/target/compiled/` para ver as linhas |
| "Can't open a connection to same database file" | Banco aberto em outro programa (ex.: DBeaver) | Fechar o outro programa |
| Painel sem gráficos | Sem internet para carregar o Chart.js | Os números e tabelas aparecem; os gráficos voltam com internet |
| Ano atual parece menor | Notas de meses recentes ainda estão chegando | É esperado; o painel avisa com uma faixa azul |
| Actions não roda sozinho | O GitHub pausa agendamentos em repositórios sem commits há 60 dias | Fazer um commit ou rodar manualmente |

## 9. Segurança e limites

- **Acesso:** os dados e o painel são públicos. Não há credenciais no projeto.
- **Dados pessoais:**
  - O arquivo da Câmara traz CPF de deputados e de fornecedores pessoa física.
  - O CPF do deputado não é usado em nenhum modelo; serve só para identificar lideranças no staging.
  - CPF de fornecedor aparece **mascarado** no painel (`***.456.789-**`).
- **Painel:** todo texto vindo dos dados passa por escape de HTML antes de ir para a página. O JSON embutido tem `</` escapado.
- **Imparcialidade:** o painel mostra números oficiais, sem juízo de valor. Os pontos de atenção trazem o aviso de que não indicam irregularidade.
- **Limites:** 3 anos somam cerca de 600 mil linhas. O DuckDB processa em segundos e o Actions gratuito comporta folgado.
- **Riscos conhecidos:**
  - `id_despesa` (arquivo#linha) só é estável dentro de uma execução, porque o banco é recriado a cada vez. Não use esse id como referência externa.
  - Valor atípico e fornecedor exclusivo geram falsos positivos legítimos. Exemplos: aluguel de escritório com o mesmo locador o ano todo, ou fretamento de aeronave.

## 10. Referência técnica

**Fonte.** `https://www.camara.leg.br/cotas/Ano-{ano}.csv.zip` (Dados Abertos da Câmara, atualização diária).

**Campos usados.**

| Campo original | Vira | Significado |
|---|---|---|
| `nuDeputadoId` | `deputado_id` | Id do deputado na API da Câmara |
| `txNomeParlamentar` | `nome_parlamentar` | Nome parlamentar |
| `sgUF`, `sgPartido` | `uf`, `partido` | UF e partido na data da despesa |
| `txtDescricao` | `categoria` | Tipo de despesa (subcota) |
| `txtFornecedor`, `txtCNPJCPF` | `fornecedor_nome`, `fornecedor_documento` | Quem recebeu |
| `txtNumero` | `numero_documento` | Número da nota/recibo |
| `datEmissao` | `data_emissao` | Data do documento |
| `vlrDocumento`, `vlrGlosa`, `vlrLiquido` | `valor_documento`, `valor_glosa`, `valor_liquido` | Valor da nota, parte negada, valor reembolsado |
| `numAno`, `numMes` | `ano`, `mes` | Competência |
| `numParcela` | `parcela` | Parcela (0 = não parcelado) |
| `urlDocumento` | `url_documento` | Link para a imagem da nota |

**Constantes e parâmetros.**

| Nome | Valor | Onde | Efeito |
|---|---|---|---|
| `fornecedor_exclusivo_valor_minimo` | 30000 | `dbt_project.yml` | Mínimo no ano para "fornecedor exclusivo" |
| `valor_atipico_quantil` | 0.999 | `dbt_project.yml` | Quantil da categoria |
| `valor_atipico_multiplo_mediana` | 10 | `dbt_project.yml` | Múltiplo da mediana |
| `valor_atipico_minimo_lancamentos` | 30 | `dbt_project.yml` | Histórico mínimo da categoria |
| `LIMITE_PONTOS` | 300 | `exportar.py` | Pontos por ano no painel |
| `LIMITE_FORNECEDORES` | 25 | `exportar.py` | Fornecedores por ano no painel |

**Glossário.**

- **CEAP:** Cota para o Exercício da Atividade Parlamentar. É a verba que reembolsa despesas do mandato, como escritório, divulgação, passagens e combustível.
- **Glosa:** parte de uma despesa que a Câmara não reembolsou.
- **Liderança:** gabinete de liderança de partido; também usa a cota.
- **Data warehouse:** banco organizado para análise.
- **Fato / dimensão:** tabela de eventos (despesas) / tabela de cadastro (deputados, fornecedores).
- **dbt:** ferramenta que transforma dados com SQL versionado, testado e documentado.
- **Staging / marts:** camada de limpeza / camada pronta para consumo.

## Histórico de versões

| Versão | Data | Autor | O que mudou |
|---|---|---|---|
| 1.0 | 30/11/2026 | Caio | Versão inicial |
