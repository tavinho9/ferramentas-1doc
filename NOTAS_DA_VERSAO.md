## Próxima versão

### Verificar planilha

**Mesma demanda repetida.** A nova coluna *Repetição (conferir)* avisa
quando a mesma demanda está mais de uma vez na planilha: o mesmo número em
duas linhas, ou o processo e o seguinte dele (a Fase Preparatória e a
Abertura emitida dela). Também avisa a *possível duplicidade*: outra
Abertura com a mesma Fase Preparatória. Marque **Não repetir a mesma
demanda** para tirar a linha cujo processo seguinte também está na
planilha e as repetições do mesmo número.

**Processo novo também pela citação.** O processo novo da Elaboração ou da
Fase Preparatória passa a ser achado também quando ele cita este processo
(*cita este*), além da origem registrada no 1Doc e de este processo citar
o novo. A citação só vale para um processo emitido depois e mais adiante
na licitação, e a origem registrada vale mais que a citação.

**Abertura que continuou em outra.** Se a Abertura da planilha continuou
em outra Abertura (substituída por outra que cita o número dela, por
exemplo), a linha segue a nova: ela aparece em *Processo filho*, a etapa
dela decide, e a *Observação* explica.

**Cancelamento.** A nova coluna *Cancelamento citado (conferir)* mostra o
despacho e o trecho quando o último despacho cita cancelamento. Marque
**Tirar os que citam cancelamento no último despacho** para tirá-los.

Por padrão nenhuma linha é tirada: as duas caixas vêm desmarcadas. A
primeira execução demora mais, porque a aba passa a ler as caixas do setor
como a Busca.

## Ferramentas 1Doc 1.2.0

Esta versão reúne as melhorias publicadas desde a 1.1.0. A maior parte é na
aba **Busca**.

### Busca

**Novo processo achado também pelas citações.** O filtro *Emitiu novo
processo* passa a reconhecer o processo seguinte da licitação mesmo quando
ele não foi emitido pelo caminho normal do 1Doc: por exemplo, a Abertura
criada à parte que só cita o número da Fase Preparatória, ou o despacho que
avisa em que processo a demanda continuou. A coluna *Vínculo* diz como o
novo processo foi encontrado, e a coluna *Citação* diz de onde veio a
citação. Confira primeiro as que vieram só do número digitado.

**Novos campos e colunas.**

- *Emitiu novo processo* (Sim/Não), com o período de emissão do novo
  processo.
- **Não repetir processos que já aparecem como processo de origem**: tira do
  resultado a fase anterior da licitação que já deu origem ao processo
  seguinte, mesmo quando esse processo seguinte ficou de fora por outro
  filtro. Os números omitidos aparecem na aba *Parâmetros*.
- **Processos que citam cancelamento**: a coluna *Cancelamento citado
  (conferir)* mostra o despacho e o trecho. Marque **Tirar os que citam
  cancelamento no último despacho** para tirá-los da planilha.
- Coluna *Secretaria*, com o nome por extenso da secretaria que emitiu o
  processo.
- Coluna *Objeto*: na Abertura, passa a trazer a *Descrição do objeto* do
  formulário, e não só o título do processo.
- Aba *Novos processos*, com cada novo processo encontrado e o link para
  abri-lo.
- Clicar nas células *Processo de origem*, *Processos derivados*, *Novos
  processos (vínculo)* e *Menções* abre o processo no 1Doc.

### Busca, Faltantes e Verificar planilha

- Nova coluna *Menções*, com todos os processos citados no texto de abertura
  e nos despachos. Clicar na célula abre o primeiro da lista.
- A menção a uma pessoa (o @ do despacho) não é mais confundida com a
  citação de um processo.
- O número de processo que o editor do 1Doc partia com a formatação passa a
  ser lido inteiro.
- Números de pregão, edital e processo licitatório não são mais confundidos
  com números de processo do 1Doc.
- Despachos com formatação diferente no 1Doc deixavam de ser lidos e agora
  entram na procura por citações.

### Faltantes na planilha

- O aviso que o 1Doc publica quando um despacho é cancelado ("… cancelado
  por…") não faz mais o processo parecer cancelado.

### Primeira execução

Na primeira busca depois de atualizar, os processos já guardados são relidos
para trazer as informações novas. Ela pode demorar mais que o normal; as
seguintes voltam ao tempo de sempre.

**Instalação:** baixe o `Ferramentas1Doc-Setup-1.2.0.exe` abaixo e execute
por cima da versão anterior. Não precisa ser administrador. Se o Windows
avisar "O Windows protegeu o computador", clique em *Mais informações →
Executar assim mesmo*.
