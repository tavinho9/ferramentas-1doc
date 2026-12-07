# Ferramentas 1Doc

Programa para Windows que consulta os processos do 1Doc da Prefeitura de
Montes Claros e gera planilhas do Excel com o resultado. Tudo fica numa
janela só, dividida em quatro abas:

| Aba | Para que serve | Planilha gerada |
|---|---|---|
| **Processos do dia** | Lista os processos emitidos num dia, com a etapa em que cada um está agora | `processos novos DD.MM.xlsx` |
| **Busca** | Procura processos por etapa, fase, datas, mudanças de etapa e emissão de novo processo | `Busca 1Doc ….xlsx` |
| **Faltantes na planilha** | Aponta os processos emitidos no período escolhido, ainda antes da Pesquisa de Mercado, que não estão na sua planilha de acompanhamento | `<sua planilha>_faltantes_….xlsx` |
| **Verificar planilha** | Aponta os processos da sua planilha de acompanhamento que já chegaram à Pesquisa de Mercado, seguindo o processo em que a demanda continuou, e avisa repetições e cancelamentos | `<sua planilha>_verificada_….xlsx` |

A sua planilha de acompanhamento nunca é alterada: o resultado sai sempre
num arquivo novo.

## Instalar

1. Baixe o arquivo `Ferramentas1Doc-Setup-<versão>.exe` na página
   **Releases** deste repositório.
2. Execute o arquivo. Não precisa ser administrador do computador. O
   programa ganha um atalho no menu Iniciar (e, se você marcar a opção, na
   Área de Trabalho).
3. Como o instalador não tem assinatura digital, o Windows pode mostrar o
   aviso "O Windows protegeu o computador". Clique em **Mais informações** e
   depois em **Executar assim mesmo**.

**Atualizar:** baixe a versão nova e instale por cima da anterior. A sessão
e as configurações continuam valendo.

**Remover:** Configurações do Windows → Aplicativos → Ferramentas 1Doc →
Desinstalar.

## Entrar no 1Doc

O programa **não pede nem guarda o seu usuário e a sua senha**. Quando
precisa acessar o 1Doc, ele abre o Chrome (ou o Edge) na página de login e
espera. Você entra do jeito de sempre, na janela do navegador. Assim que a
caixa de entrada do 1Doc aparece, o programa fecha o navegador e continua
sozinho.

O acesso fica guardado no seu usuário do Windows e é reaproveitado nas
próximas vezes, até o 1Doc pedir login de novo; aí o navegador volta a
abrir. O botão **Sair do 1Doc** apaga o acesso guardado.

> O programa lê o visual clássico do 1Doc. Se a sua conta estiver com o
> "novo visual da 1Doc" ligado, desligue a chave no topo da caixa de entrada.

## Usar

1. Abra **Ferramentas 1Doc** pelo menu Iniciar.
2. Clique em **Entrar no 1Doc** (ou direto em **Executar** numa das abas). O
   navegador abre; faça o login nele. Enquanto o programa espera, aparece uma
   faixa amarela na janela.
3. Escolha a aba, preencha os campos e clique em **Executar**. O andamento
   aparece no quadro *Mensagens*. **Cancelar** interrompe a consulta.
4. Ao terminar, a planilha é salva na pasta escolhida (de início, a Área de
   Trabalho) e abre no Excel. As duas coisas podem ser mudadas em
   **Configurações**.

### Datas

Ao lado de cada campo de data há um botão de calendário. Clique num dia para
preencher a data.

- Para mudar de mês ou de ano rapidamente, clique no título do calendário
  (*março de 2025 ▾*): aparecem os 12 meses. Clicando no título de novo
  (*2025 ▾*), aparecem os anos. Escolha o ano, depois o mês, e o calendário
  volta aos dias.
- No teclado: as setas mudam o dia, PageUp/PageDown mudam o mês,
  Shift+PageUp/PageDown mudam o ano e Enter confirma.
- Esc ou um clique fora fecham o calendário sem mudar nada. **Limpar**
  esvazia o campo.
- Onde uma data futura não faz sentido, os dias depois de hoje aparecem
  apagados.

Também dá para digitar a data. Valem, por exemplo:

| Digite | Significa |
|---|---|
| `05/11/2026` | 5 de novembro de 2026 |
| `hoje`, `ontem` | o dia de hoje, o dia de ontem |
| `-7` | 7 dias atrás (`-90` = 90 dias atrás) |

Nas abas *Processos do dia* e *Faltantes na planilha* também valem as formas
curtas `05/11/26` e `05/11` (do ano atual). Na *Busca*, escreva o ano
completo.

O dia informado entra na consulta: "até 31/10/2026" inclui o dia 31.

### Aba Processos do dia

Em **Dia de emissão**, informe o dia (ou use os botões **Hoje** e
**Ontem**; com o campo vazio, vale hoje) e clique em **Executar**. A
planilha traz todos os processos emitidos naquele dia e a etapa atual de
cada um.

### Aba Busca

Preencha só os filtros que interessam; os vazios não restringem nada.

**Campos de etapa.** Os campos *Etapa atual contém*, *Exceto a etapa*,
*Ainda não chegou a*, *Já chegou a*, *Já passou por*, *…para a etapa* e
*…saindo da etapa* têm uma lista para escolher a etapa sem digitar. A lista
traz as etapas da Abertura e as que as buscas anteriores já encontraram, por
isso cresce com o uso. Também dá para digitar só parte do nome. Para usar
mais de uma etapa no mesmo campo, digite `;` depois da primeira e escolha a
próxima.

**Emitiu novo processo.** Separa os processos que já deram origem a um novo
Proc. Administrativo (por exemplo, a Abertura emitida a partir da Fase
Preparatória):

- *Sim*: só os que já emitiram;
- *Não*: só os que ainda não emitiram nenhum.

Em **…emitido de / até** dá para exigir que o novo processo tenha sido
emitido num período. Memorandos, ofícios e outros documentos emitidos do
processo não contam.

Nem sempre o novo processo é emitido pelo caminho normal do 1Doc. Às vezes a
Abertura é criada à parte e só cita o número da Fase Preparatória, ou um
despacho avisa em que processo a demanda continuou. Por isso a busca
reconhece o novo processo de quatro formas, indicadas na coluna *Vínculo*:

| Vínculo | Como foi encontrado |
|---|---|
| *emissão* | o processo foi emitido pelo caminho normal ("emitir a partir deste documento") |
| *origem* | o novo processo indica este como origem |
| *citado neste* | este processo cita o novo, no texto de abertura ou num despacho |
| *cita este* | o novo processo cita este, no texto de abertura ou num despacho |

A coluna *Citação* mostra de onde veio a citação, da mais segura para a
menos segura: *menção do 1Doc* (o processo escolhido na lista ao escrever o
despacho), *link no texto* ou *número no texto* (o número digitado). **Vale
conferir primeiro as que vieram só do número digitado.**

Para evitar confusão, só conta como novo processo o que foi emitido depois
deste, não tem outra origem registrada e está numa fase seguinte da
licitação (Elaboração de Documentação Preparatória → Fase Preparatória →
Abertura). Pagamentos, contratos e processos antigos que apenas citam o
número ficam de fora. Números de pregão e de processo licitatório também não
são confundidos com números de processo do 1Doc.

Com esse filtro ligado, a busca também consulta os processos das outras
caixas do setor para descobrir quem cita quem. A primeira vez pode demorar
mais; nas seguintes, só é reaberto o que se movimentou.

**Não repetir processos que já aparecem como processo de origem.** Com
essa caixa marcada (no quadro *Etapa e posição*), sai do resultado o
processo que é o *Processo de origem* de outro processo. É a fase anterior
da licitação, que já deu origem ao processo seguinte (por exemplo, a Fase
Preparatória que já tem Abertura). Vale mesmo quando o processo seguinte não
entra na planilha por causa de outro filtro, como a Abertura que já passou
da etapa informada em *Ainda não chegou a*: conta todo processo que a busca
já abriu, agora ou em buscas anteriores. Os números omitidos aparecem na aba
*Parâmetros*, cada um com o processo seguinte. Um processo seguinte que foi
cancelado (veja abaixo) não conta: o de origem continua na lista. Na linha
de comando, a opção é `--sem-repetir-origem`.

**Processos cancelados.** A Busca usa a mesma regra da aba *Faltantes* (veja
*Processos cancelados* naquela aba): o último despacho do processo (ou, sem despacho, o texto de abertura) cita
cancelamento ("cancelar", "cancelado", "cancelamento"…), sem negação logo
antes ("não há cancelamento"). A coluna *Cancelamento citado (conferir)*
mostra onde e o trecho, para você confirmar. Os processos continuam na
planilha; para tirá-los, marque **Tirar os que citam cancelamento no último
despacho** (no quadro *Etapa e posição*, ou `--sem-cancelados`). O despacho
que o próprio 1Doc cancelou e o aviso desse cancelamento não contam como
último despacho.

**Outras opções.** Os filtros mais usados têm campo próprio. Os demais vão
no campo **Outras opções**; o botão **Ver todas as opções…** mostra a lista
completa, com a explicação de cada uma. Por exemplo, `--sem-mencoes` faz a
busca considerar só a emissão normal, sem procurar citações (fica mais
rápida).

**O que sai na planilha.** Além das colunas do processo, a planilha traz:

- *Objeto*: nos processos de Abertura, a *Descrição do objeto* do
  formulário, como nas abas *Processos do dia* e *Faltantes* (o título do
  processo costuma ser só um resumo). Nas outras fases, ou quando o campo
  não está preenchido, vale o título. Na primeira busca depois de atualizar
  o programa, os processos já guardados são relidos, por isso ela pode
  demorar mais;
- *Cancelamento citado (conferir)*: o despacho que cita cancelamento e o
  trecho (veja *Processos cancelados*, acima);
- *Secretaria*: o nome por extenso da secretaria que emitiu o processo
  (a do setor de origem), como na aba Faltantes;
- *Novo processo emitido em*: a data do novo processo mais recente (ou do
  mais recente dentro do período pedido);
- a aba *Novos processos*: cada novo processo encontrado, com o vínculo, a
  forma de citação, a data, quem emitiu, a etapa em que está e o link para
  abri-lo;
- *Processo de origem*, *Processos derivados* e *Novos processos (vínculo)*:
  clicar na célula abre o processo no 1Doc. Com vários números na célula, o
  link é o do primeiro da lista; os demais estão na aba *Novos processos*;
- a aba *Parâmetros*: os filtros usados e um resumo da consulta.

### Aba Faltantes na planilha

1. Em **Planilha**, escolha a sua planilha de acompanhamento (e, em
   **Aba**, a aba dela que tem os processos).
2. Em **Emitidos de** e **até**, informe o período de emissão dos processos
   que devem ser conferidos. Com os campos vazios, o período vai de 1º de
   janeiro do ano mais antigo da planilha até hoje. Ao lado dos campos
   aparece o período que será usado de fato.
3. Clique em **Executar**.

O programa lembra o que foi digitado para as próximas vezes (e `-90` continua
contando a partir do dia em que você executar). O botão **Padrão** limpa os
dois campos.

**Processos cancelados.** Fica de fora da lista o processo cujo último
despacho (ou, sem despacho, o texto de abertura) cita cancelamento
("cancelar", "cancelado", "cancelamento"…), a não ser que haja uma negação
logo antes ("não há cancelamento", "sem cancelamento"). O despacho que o
próprio 1Doc cancelou e o aviso desse cancelamento ("Proc. Administrativo
… cancelado por…") não contam como último despacho, porque falam do
despacho, não do processo. Os processos tirados por esse motivo vão para a
aba *Cancelados (conferir)* da planilha, com o trecho que cita o
cancelamento. Vale conferir: uma frase como "cancelar a requisição anterior
e seguir com esta" também tira o processo da lista.

Se não houver nenhum processo faltante nem cancelado, nenhuma planilha é
gerada; o quadro *Mensagens* avisa.

### Aba Verificar planilha

Em **Planilha**, escolha a sua planilha de acompanhamento (e, em **Aba**, a
aba dela que tem os processos) e clique em **Executar**. O
resultado traz só os processos que já chegaram à Pesquisa de Mercado (ou a
uma etapa posterior), com as colunas *Etapa atual*, *Processo pai*,
*Processo filho*, *Menções*, *Objeto (abertura)*, *Cancelamento citado
(conferir)*, *Repetição (conferir)* e *Observação*.

- **Elaboração e Fase Preparatória** são avaliadas pelo novo processo
  emitido a partir delas. Ele é achado pela origem registrada no 1Doc ou por
  uma citação, num sentido ou no outro: este processo cita o novo (*citado
  neste*) ou o novo cita este (*cita este*). A citação só vale para um
  processo emitido depois e mais adiante na licitação (a mesma regra da
  aba Busca). A *Observação* diz qual foi o vínculo.
- **Abertura que continuou em outra Abertura** (por exemplo, a que foi
  substituída por outra que cita o número dela): a linha passa a seguir a
  Abertura nova. Ela aparece em *Processo filho*, a etapa dela decide, e a
  *Observação* diz "Continuou em …" com a etapa da própria linha. A linha
  entra se ela ou a Abertura nova chegou à Pesquisa de Mercado.
- **Cancelamento citado (conferir)**: o último despacho cita cancelamento,
  na própria linha ou no processo que decide a linha. A regra é a mesma da
  aba *Faltantes* (veja *Processos cancelados* naquela aba). Quando é o
  processo que decide a linha, o número dele vem na frente.
- **Repetição (conferir)**: a mesma demanda aparece mais de uma vez na
  planilha. A coluna diz como:
  - *mesmo número na linha N*: o mesmo processo em outra linha;
  - *processo seguinte X na linha N*: o processo emitido a partir deste, o
    processo novo ou a Abertura em que esta continuou também está na
    planilha (por exemplo, a Fase Preparatória e a Abertura dela);
  - *processo anterior X na linha N*: o contrário, o processo de onde este
    veio também está na planilha;
  - *possível duplicidade: X também é Abertura de P*: outra Abertura, não
    cancelada, saiu da mesma Fase Preparatória.

  Os números de linha são os da planilha gerada.

Vale conferir as linhas cuja *Observação* diz *citado neste* ou *cita
este*: o vínculo veio de uma citação no despacho, e uma simples referência
a outro processo ("ver também o processo nº …") também conta.

Por padrão nenhuma linha que chegou é tirada. Duas caixas, desmarcadas,
tiram linhas:

- **Não repetir a mesma demanda**: tira a linha cujo processo seguinte (não
  cancelado) também está na planilha e as repetições do mesmo número (fica
  a 1ª). Na linha de comando, `--sem-repetir`.
- **Tirar os que citam cancelamento no último despacho**: tira a linha cujo
  processo que a decide cita cancelamento. Na linha de comando,
  `--sem-cancelados`.

As linhas tiradas aparecem nas *Mensagens* ("Tirados da planilha"), com a
linha da sua planilha e o motivo.

Para achar o processo novo e a continuação, a aba lê as caixas do setor
como a aba Busca e usa o mesmo cache. A primeira execução demora mais; nas
seguintes, só é reaberto o que se movimentou.

### Coluna Menções

As planilhas da *Busca*, do *Faltantes* e do *Verificar* têm a coluna
*Menções*, com todos os processos citados no texto de abertura e nos
despachos, mesmo quando não dá para saber qual é o processo de origem e qual
é o novo. As marcas ajudam a ler:

- *(pai)*: o processo de origem;
- *(filho)*: o novo processo encontrado (no *Verificar*, também a Abertura
  em que a linha continuou);
- *(número no texto)*: citado só pelo número digitado.

Clicar na célula abre o primeiro processo da lista. Um processo citado só
pelo número pode aparecer sem link, porque o 1Doc só abre um processo pelo
endereço dele, e esse endereço nem sempre é conhecido. Menções a pessoas (o
@ do despacho) não entram.

### Janela pequena

Se a janela estiver pequena (ou o Windows estiver com escala de 125–150%), o
formulário ganha barra de rolagem. O botão **Executar** e o quadro
*Mensagens* continuam sempre visíveis, e o divisor entre os dois pode ser
arrastado.

## Onde ficam os arquivos

| O quê | Onde |
|---|---|
| Planilhas geradas | Na pasta escolhida em **Configurações**. De início, a Área de Trabalho (inclusive se ela estiver no OneDrive) |
| Acesso guardado, configurações e registros | `%LOCALAPPDATA%\Ferramentas1Doc` (botão **Abrir pasta de dados** em **Configurações**) |

Cada execução grava um registro na subpasta `logs` dessa pasta. Se algo der
errado, envie o registro mais recente a quem dá suporte ao programa.

## Se algo não funcionar

- **O navegador não abre.** O programa usa o Chrome e, se não houver Chrome,
  o Edge (que já vem no Windows). Se o Chrome não abrir, escolha o Edge em
  **Configurações**. O quadro *Mensagens* mostra o motivo.
- **"Login não concluído: tempo esgotado".** O programa espera 10 minutos
  pelo login. Esse tempo pode ser aumentado em **Configurações**.
- **"Sessão recusada" no meio da consulta.** O 1Doc encerrou o acesso.
  Execute de novo: o navegador abre para você entrar.
- **"Interface não reconhecida" ou planilha vazia.** A conta está com o "novo
  visual da 1Doc" ligado. Desligue a chave no topo da caixa de entrada e
  execute de novo.
- **A Verificar mostra a etapa de outro processo.** A linha continuou em
  outro processo (o novo processo da Fase Preparatória, ou a Abertura que
  substituiu a da linha). A *Observação* diz qual, como ele foi achado e,
  em "etapa própria", a etapa do processo da linha.
- **O antivírus bloqueou o programa.** Pode ser um alarme falso. Peça ao
  suporte de informática para liberar a pasta
  `%LOCALAPPDATA%\Programs\Ferramentas 1Doc`.

As novidades de cada versão estão em [NOTAS_DA_VERSAO.md](NOTAS_DA_VERSAO.md).
Informações técnicas, para quem for alterar o programa, estão em
[DESENVOLVIMENTO.md](DESENVOLVIMENTO.md).
