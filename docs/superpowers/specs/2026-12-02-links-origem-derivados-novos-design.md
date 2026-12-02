# Links para o 1Doc nas colunas de processos relacionados (Busca → Resultado)

## Intenção

Na planilha da aba **Busca**, folha *Resultado*, os números das colunas
**Processo de origem**, **Processos derivados** e **Novos processos (vínculo)**
passam a ser clicáveis e abrem o processo no 1Doc. O usuário usa esses links
para duas coisas: seguir a cadeia (elaboração → fase preparatória → abertura)
e abrir o processo seguinte para ver em que etapa ele está.

## Metas, não-metas e anti-metas

- **Meta:** um clique na célula abre no 1Doc o processo citado nela.
- **Não-meta:** tornar clicável cada número de uma célula com vários números
  (o Excel aceita um link por célula). A folha *Novos processos* já traz um
  processo por linha, cada um com seu link e sua etapa.
- **Anti-meta:** mudar o texto, a ordem ou a largura das colunas, ou criar
  colunas novas. Filtros e ordenação da planilha continuam como estão.
- **Anti-meta:** link apontando para o processo errado. Sem endereço
  conhecido, a célula fica sem link.

## Abordagens consideradas

- **A. Link para o primeiro número da célula com endereço conhecido**, como já
  acontece na coluna *Menções*. **Escolhida.** É simples, coerente com a
  planilha atual e atende o caso comum, em que a célula tem um número só.
- B. Um número leva ao 1Doc; vários levam à folha *Novos processos*.
  Descartada: a mesma coluna teria dois comportamentos.
- C. Uma coluna por número. Descartada: alarga a planilha e quebra os filtros.

## Como fica

- **Processo de origem:** link para o processo de origem. O endereço sai do
  link do cabeçalho "Emitido a partir de" (`.emission_infos_item_from a[href]`,
  o mesmo que `verificar_planilha.ler_origem` já lê) e é guardado no detalhe
  como hash do pai.
- **Processos derivados:** link para o primeiro derivado com hash conhecido. O
  hash já vem nas emissões lidas da linha do tempo.
- **Novos processos (vínculo):** link para o primeiro processo novo da lista
  (a mesma ordem de hoje, por data) que tenha endereço conhecido.
- **Fallback de endereço (escolha minha):** sem hash, o endereço é buscado pelo
  número entre os processos já conhecidos nesta busca (`endereco_citado`). Isso
  cobre o detalhe gravado no cache por versão anterior, que não tem o hash do
  pai. Se nada for achado, a célula fica sem link.
- Estilo do link igual ao das outras colunas (azul `0563C1`, sublinhado).
- A saída em CSV não muda.

## Fica para quem implementar

- O nome do campo novo no detalhe (ex.: `pai_hash`) e se a versão do cache
  precisa subir. Preferência: não invalidar o cache; o fallback cobre o
  detalhe antigo.
- Os testes: o `tests/fake1doc.py` já gera o cabeçalho de origem com link e
  serve para conferir os três links na planilha gerada.
