# Verificar planilha: repetição, continuidade e cancelamento

## Intenção

A aba **Verificar planilha** conta a mesma demanda duas vezes quando a
planilha tem o processo e o seguinte dele, e perde a demanda quando ela
continuou em outro processo fora do caminho normal do 1Doc. O objetivo é que
o resultado reflita o andamento real de cada demanda, com o motivo à vista
para conferência.

## Metas, não-metas e anti-metas

- **(a)** Avisar quando o mesmo número, o processo de origem ou o processo
  seguinte também estão na planilha; opção para tirar a linha repetida.
- **(b)** Achar o processo seguinte também quando só ele cita este
  (vínculo *cita este*).
- **(c)** Seguir a continuidade a partir de uma Abertura: Abertura A que
  continuou numa Abertura B passa a ser decidida por B (opção 1, escolhida
  pelo usuário). Duas Aberturas da mesma Fase Preparatória são marcadas como
  possível duplicidade.
- **(d)** Coluna de cancelamento, com opção para tirar os cancelados.
- **(e)** Citação só vale para processo emitido depois, sem outra origem e
  adiante na família da licitação; a origem confirmada no 1Doc vale mais que
  a citação.
- **Não-meta:** achar duplicidade entre processos que não têm vínculo nenhum
  (comparar objetos).
- **Não-meta:** mudar as abas Faltantes e Busca.
- **Anti-meta:** tirar linha da planilha sem o usuário pedir. Por padrão
  tudo é aviso; as duas remoções são opcionais, desmarcadas de início.

## Abordagens consideradas

- **A. Reaproveitar as peças da Busca** (regra de aceite das citações, índice
  das caixas com o cache de detalhes `1doc_cache.json`, leitura de
  cancelamento) dentro do motor atual da Verificar. **Escolhida** (escolha
  minha, informada ao usuário): mesmas regras nas duas abas e cache
  compartilhado.
- B. Ampliar o índice próprio da Verificar. Descartada: duas regras e dois
  caches que podem divergir.
- C. Refazer a Verificar sobre o motor da Busca. Descartada: reescrita grande,
  perde a cadeia de vários níveis e a leitura do "É base de".

## Como fica

- **Índice das caixas** (substitui o índice só de origem da Verificar): em toda
  execução, lista as caixas do setor (Em aberto, Saída, Arquivados, Favoritos)
  desde 1º/jan do ano mais antigo da planilha e abre os processos da família
  da licitação que não estão no cache da Busca ou que se movimentaram, como o
  passo 1 de `busca.completar_mencoes`. Com ele monta um `busca.Universo`:
  quem tem este como origem e quem cita este. A 1ª execução demora mais.
- **Elaboração / Fase Preparatória (b, e):** os candidatos de hoje ("É base
  de", eventos, menções, links e números nos despachos) ganham os do índice:
  origem registrada e *cita este*. Citação, num sentido ou no outro, só vale
  se `busca.aceita_mencao` aceitar. Rótulos do vínculo: *origem no 1Doc*,
  *citado neste*, *cita este*. Ordem dos candidatos: não cancelado antes de
  cancelado, origem antes de citação, depois o mais adiantado.
- **Continuidade a partir de Abertura (c):** Abertura B é continuação de A
  quando é Proc. Administrativo de Abertura, foi emitida depois de A, não tem
  outra origem (nenhuma, A, ou a mesma Fase Preparatória de A) e há vínculo:
  origem = A, A cita B ou B cita A. A linha passa a seguir B (e a continuação
  de B, até 3 níveis): B em *Processo filho*, etapa de B decide, a
  *Observação* explica. Vale para a linha que é Abertura e para a Abertura
  achada no fim da cadeia de uma Elaboração.
- **Possível duplicidade (c):** outra Abertura com a mesma Fase Preparatória
  de origem, que não é continuação, vai para a coluna de repetição.
- **Cancelamento (d):** `busca.cancelamento_citado` na página da linha e no
  processo que decide a linha. Coluna *Cancelamento citado (conferir)*.
  Caixa **Tirar os que citam cancelamento no último despacho**: tira a linha
  quando o processo que a decide cita cancelamento. CLI `--sem-cancelados`.
- **Repetição (a):** coluna *Repetição (conferir)*: "mesmo número na linha
  N", "processo seguinte X na linha N", "processo anterior X na linha N"
  (origem ou Abertura que continuou nesta),
  "possível duplicidade: …". Caixa **Não repetir a mesma demanda**: tira a
  linha cujo processo seguinte (não cancelado) também está na planilha e as
  repetições do mesmo número (fica a 1ª). Os omitidos saem no resumo. CLI
  `--sem-repetir`.
- **Colunas novas, nesta ordem:** Etapa atual (1Doc) | Processo pai |
  Processo filho | Menções | Objeto (abertura) | Cancelamento citado
  (conferir) | Repetição (conferir) | Observação.

## Fica para quem implementar

- Nome das funções novas e onde ficam (preferência: em
  `verificar_planilha.py`, usando o que já existe em `busca.py`).
- Remover o índice antigo da Verificar (`montar_indice` e auxiliares) se
  nada mais usar.
- Testes no `tests/fake1doc.py`, que já gera origem, despachos, data de
  emissão, caixa e assunto.
- README, NOTAS_DA_VERSAO e o texto da aba na janela.
