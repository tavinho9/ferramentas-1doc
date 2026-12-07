# Verificar planilha: repetição, continuidade e cancelamento — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A aba Verificar planilha passa a avisar (e, se pedido, tirar) a mesma demanda repetida na planilha, achar o processo seguinte também pelo *cita este*, seguir a continuidade a partir de uma Abertura, mostrar o cancelamento e só aceitar citação de processo emitido depois.

**Architecture:** Tudo em `ferramentas1doc/verificar_planilha.py`, usando peças que já existem em `busca.py`: `parse_detalhe` (data de emissão, origem, citações, cancelamento), `aceita_mencao`, `familia_det`, `Universo`, `listar`/`detalhar` e o cache de detalhes `1doc_cache.json`. O índice próprio da Verificar (`montar_indice` e auxiliares) sai; no lugar, um `busca.Universo` montado uma vez por execução. As regras novas são funções puras testadas à parte; o export ganha duas colunas e duas opções.

**Tech Stack:** Python 3.10+, requests, BeautifulSoup, openpyxl, tkinter, pytest (1Doc de mentira em `tests/fake1doc.py`).

**Spec:** `docs/superpowers/specs/2026-12-07-verificar-repeticao-continuidade-design.md`

## Global Constraints

- Por padrão nada sai da planilha por causa das regras novas: as remoções só com `sem_repetir=True` / `sem_cancelados=True` (caixas desmarcadas de início; CLI `--sem-repetir`, `--sem-cancelados`).
- Colunas novas, nesta ordem: `Etapa atual (1Doc)`, `Processo pai`, `Processo filho`, `Menções`, `Objeto (abertura)`, `Cancelamento citado (conferir)`, `Repetição (conferir)`, `Observação`.
- Rótulos de vínculo: `origem no 1Doc`, `citado neste`, `cita este` (os mesmos termos da Busca).
- Continuação: até `PROFUNDIDADE_MAX` (3) níveis; a linha segue o processo que a decide (*opção 1*).
- O cache da Busca fica em `caminhos.arquivo_dados("1doc_cache.json")`, resolvido na execução (não na importação), lido e gravado com `busca.carregar_cache` / `busca.salvar_cache`. A Verificar só grava nele `cache["det"]`, nunca `cache["lista"]`.
- Nenhuma mudança de comportamento em `busca.py` e `faltantes.py`.
- Número citado que não está no índice nem no cache é procurado só pelo Localizar por HTTP na busca de continuação (o navegador invisível não é aberto para isso).

## Review Focus

- Abertura da planilha que cita processos que não são a continuação dela (o pai, números de referência): nada muda na linha. → `test_verificar_abertura_que_cita_o_pai_nao_muda` (Task 3).
- Abertura citada que é de outra demanda (tem outra Fase Preparatória como origem): não vira continuação. → `test_aceita_continuacao` (Task 1).
- Processo citado emitido antes do processo da linha (referência a processo antigo): não decide a linha. → `test_verificar_citacao_de_processo_antigo_nao_vale` (Task 2).
- Duas linhas que se apontam como seguintes uma da outra: nenhuma das duas some com `sem_repetir`. → caso em `test_marcar_repeticoes` (Task 1).
- Índice das caixas falha (rede) no meio: a verificação continua com o que há no cache, com aviso. → `test_verificar_indice_falha_continua` (Task 2).

---

### Task 1: Regras puras (continuação, ordem, cadeia, cancelamento, repetição)

**Files:**
- Modify: `ferramentas1doc/verificar_planilha.py` (seção NOVO PROCESSO e nova seção REPETIÇÃO NA PLANILHA antes de EXPORTAÇÃO; `cadeia_ate` dá lugar a `cadeia`)
- Test: `tests/test_funcoes.py`

**Interfaces:**
- Produces:
  - `aceita_continuacao(det: dict, outro: dict) -> bool` — dicts no formato de `busca.parse_detalhe`. Verdadeiro quando `outro` é Proc. Administrativo (`busca.eh_processo`), de número diferente, com `busca.familia_det(outro) == 2`, não emitido antes de `det` (só compara se as duas datas existem) e com `pai` vazio, igual ao número de `det` ou igual ao `pai` de `det`.
  - `decisivo(a: dict) -> dict` — `efetivo(a)` e, a partir dele, segue `continua` até o fim.
  - `cadeia(a: dict) -> str` — números de `a` até `decisivo(a)`, pelo caminho `via` até `efetivo(a)` e depois `continua`, unidos por `" → "`.
  - `chave_candidato(a: dict) -> tuple` — `(cancelado, vínculo não é "origem no 1Doc", _ORDEM[veredito])`, cancelado e veredito do `decisivo(a)`.
  - `texto_cancelamento(r: dict) -> str` e `cancelada(r: dict) -> bool` — `r` é o resultado de uma linha (`cancelamento`, `novo`).
  - `marcar_repeticoes(resultados: list[dict]) -> None` — preenche `r["repeticao"]: list[str]` e `r["repetida"]: str` (motivo para tirar com `sem_repetir`, ou `""`).
  - `aplicar_opcoes(resultados: list[dict], sem_repetir: bool, sem_cancelados: bool) -> list[str]` — marca `r["omitido"]` e devolve `["31.632/2026 (linha 5): repete a linha 4", …]`.
- Campos de um processo novo (dict de `montar_novo`, Task 2), usados aqui: `numero, veredito, vinculo, via, continua, cancelamento ({} ou {"onde","trecho"})`.
- Campos do resultado de uma linha usados aqui: `numero, linha, pai ({"numero"} ou None), filhos ([{"numero"}]), novos ([str]), cadeia (str), novo (dict ou None), cancelamento (dict), duplicidade ([str])`.

- [ ] **Step 1: Write the failing tests** em `tests/test_funcoes.py`:

```python
from ferramentas1doc import verificar_planilha as vp

A = {"numero": "31.700/2026", "tipo_doc": "Proc. Administrativo", "pai": "28.133/2026",
     "emissao": "2026-11-05T09:15:00", "quadro": "Abertura de Procedimento Licitatório", "tipo": ""}

def _ab(**k):
    return {**A, "numero": "41.000/2026", "pai": "", "emissao": "2026-11-20T10:00:00", **k}

def test_aceita_continuacao():
    assert vp.aceita_continuacao(A, _ab())
    assert vp.aceita_continuacao(A, _ab(pai="31.700/2026"))          # emitida de A
    assert vp.aceita_continuacao(A, _ab(pai="28.133/2026"))          # mesma Fase Preparatória
    assert not vp.aceita_continuacao(A, _ab(pai="27.000/2026"))      # outra demanda
    assert not vp.aceita_continuacao(A, _ab(emissao="2026-11-01T08:00:00"))
    assert not vp.aceita_continuacao(A, _ab(quadro="Fase Preparatória de Procedimento Licitatório"))
    assert not vp.aceita_continuacao(A, _ab(tipo_doc="Memorando"))
    assert not vp.aceita_continuacao(A, _ab(numero="31.700/2026"))
    assert vp.aceita_continuacao(A, _ab(emissao=""))                 # sem data: não barra

def _n(numero, veredito, vinculo="origem no 1Doc", cancelamento=None, via=None, continua=None):
    return {"numero": numero, "veredito": veredito, "vinculo": vinculo, "via": via,
            "continua": continua, "cancelamento": cancelamento or {}}

def test_chave_candidato_origem_antes_de_citacao_e_cancelado_por_ultimo():
    cit = _n("39.000/2026", vp.SIM, "citado neste")
    ori = _n("39.144/2026", vp.NAO)
    can = _n("39.200/2026", vp.SIM, cancelamento={"onde": "Despacho 2", "trecho": "cancelado"})
    assert [a["numero"] for a in sorted([can, cit, ori], key=vp.chave_candidato)] == \
        ["39.144/2026", "39.000/2026", "39.200/2026"]

def test_decisivo_e_cadeia_seguem_continuacao():
    c = _n("41.000/2026", vp.SIM, "cita este")
    b = _n("39.144/2026", vp.NAO, continua=c)
    fp = _n("37.923/2026", vp.NAO, via=b)
    assert vp.decisivo(fp) is c
    assert vp.cadeia(fp) == "37.923/2026 → 39.144/2026 → 41.000/2026"
    assert vp.cadeia(b) == "39.144/2026 → 41.000/2026"

def test_texto_cancelamento_e_cancelada():
    canc = {"onde": "Despacho 3", "trecho": "solicito o cancelamento"}
    r = {"cancelamento": canc, "novo": None}
    assert vp.texto_cancelamento(r) == "Despacho 3: solicito o cancelamento" and vp.cancelada(r)
    r = {"cancelamento": canc, "novo": _n("41.000/2026", vp.SIM)}       # continuou: decide o novo
    assert not vp.cancelada(r)
    r = {"cancelamento": {}, "novo": _n("41.000/2026", vp.SIM, cancelamento=canc)}
    assert vp.texto_cancelamento(r) == "41.000/2026 — Despacho 3: solicito o cancelamento"
    assert vp.cancelada(r)

def _linha(numero, linha, pai=None, novos=(), cancelamento=None):
    return {"numero": numero, "linha": linha, "pai": {"numero": pai} if pai else None, "filhos": [],
            "novos": list(novos), "cadeia": "", "novo": None, "cancelamento": cancelamento or {},
            "duplicidade": []}

def test_marcar_repeticoes():
    fp = _linha("28.133/2026", 2, novos=["39.144/2026"])
    ab = _linha("39.144/2026", 3, pai="28.133/2026")
    r1, r2 = _linha("31.632/2026", 4), _linha("31.632/2026", 5)
    vp.marcar_repeticoes([fp, ab, r1, r2])
    assert fp["repeticao"] == ["processo seguinte 39.144/2026 na linha 3"]
    assert ab["repeticao"] == ["processo anterior 28.133/2026 na linha 2"]
    assert r1["repeticao"] == ["mesmo número na linha 5"] and r2["repeticao"] == ["mesmo número na linha 4"]
    assert (fp["repetida"], ab["repetida"], r1["repetida"], r2["repetida"]) == \
        ("processo seguinte 39.144/2026 na linha 3", "", "", "repete a linha 4")

def test_marcar_repeticoes_seguinte_cancelado_nao_tira():
    fp = _linha("28.133/2026", 2, novos=["39.144/2026"])
    ab = _linha("39.144/2026", 3, pai="28.133/2026", cancelamento={"onde": "D1", "trecho": "cancelado"})
    vp.marcar_repeticoes([fp, ab])
    assert fp["repeticao"] == ["processo seguinte 39.144/2026 na linha 3"] and fp["repetida"] == ""

def test_marcar_repeticoes_apontando_um_para_o_outro_nao_tira_nenhum():
    a = _linha("31.000/2026", 2, novos=["32.000/2026"])
    b = _linha("32.000/2026", 3, novos=["31.000/2026"])
    vp.marcar_repeticoes([a, b])
    assert a["repetida"] == "" and b["repetida"] == ""

def test_aplicar_opcoes():
    fp = _linha("28.133/2026", 2, novos=["39.144/2026"])
    ab = _linha("39.144/2026", 3, pai="28.133/2026",
                cancelamento={"onde": "D1", "trecho": "cancelado"})
    vp.marcar_repeticoes([fp, ab])
    assert vp.aplicar_opcoes([fp, ab], sem_repetir=True, sem_cancelados=False) == []  # seguinte cancelado
    assert vp.aplicar_opcoes([fp, ab], sem_repetir=False, sem_cancelados=True) == [
        "39.144/2026 (linha 3): cita cancelamento (D1)"]
    assert ab["omitido"] and not fp.get("omitido")
```

- [ ] **Step 2: Run** `python -m pytest -q tests/test_funcoes.py -k "continuacao or chave_candidato or decisivo or cancelamento or repeticoes or aplicar_opcoes"` — Expected: FAIL (`AttributeError: module ... has no attribute 'aceita_continuacao'`).

- [ ] **Step 3: Implement** as funções acima em `verificar_planilha.py`.
  - `marcar_repeticoes`: seguintes de uma linha = números de `filhos`, `novos` e de `cadeia` (separada por `→`), menos o próprio; a relação também vale ao contrário pelo `pai` (linha cujo `pai` é X é seguinte de X). Anotações, nesta ordem: `mesmo número na linha N` (uma por outra linha), `processo seguinte X na linha N[, M]`, `processo anterior X na linha N[, M]`, depois `duplicidade`. `repetida`: a 1ª linha de um número fica; as outras recebem `repete a linha N`; senão, o 1º seguinte presente na planilha cuja 1ª linha não está `cancelada` e que não tem esta linha entre os seus seguintes dá `processo seguinte X na linha N`.
  - `aplicar_opcoes`: `sem_repetir` usa `repetida`; `sem_cancelados` usa `cancelada(r)` e o motivo `cita cancelamento (<onde>)` do processo que decide a linha.
  - `cadeia_ate` sai; `aplicar_novo_processo` passa a usar `cadeia(principal)` (Task 2 ajusta o resto).

- [ ] **Step 4: Run** o mesmo comando — Expected: PASS. Depois `python -m pytest -q tests` — Expected: tudo passa (153 + novos).

- [ ] **Step 5: Commit** `git add ferramentas1doc/verificar_planilha.py tests/test_funcoes.py && git commit -m "Verificar: regras de continuação, repetição e cancelamento"`

---

### Task 2: Índice da Busca e processo novo por "cita este" (b, e)

**Files:**
- Modify: `ferramentas1doc/verificar_planilha.py` (`Ctx`, `buscar_novos`, `aplicar_novo_processo`, `processar`, `executar`; remove `montar_indice`, `listar_caixa`, `linhas_listagem`, `_html_listagem`, `_RE_TOTAL_PAG`, `CAIXAS_INDICE`, `_RE_ETIQ_INDICE`)
- Test: `tests/test_ferramentas.py`, `tests/test_funcoes.py` (`test_processo_novo_do_cache_precisa_continuar_citado`)

**Interfaces:**
- Consumes: Task 1 (`chave_candidato`, `decisivo`, `cadeia`).
- Produces:
  - `detalhe_de(html: str) -> dict | None` — `busca.parse_detalhe(html, busca.agora_br())`; qualquer exceção → `None`.
  - `montar_novo(h: str, pagina: str, det: dict | None, vinculo: str) -> dict` — o dict de processo novo de hoje (`numero, ano, hash, url, veredito, etapa, obs, vinculo, via, abertura, objeto`) mais `continua=None`, `cancelamento` (de `det`, `{}` sem det), `pai` e `emissao` (de `det`).
  - `montar_universo(ctx, cred) -> busca.Universo` — lista as caixas (`busca.listar(cli, list(busca.CAIXAS), {ID_DOCUMENTO}, datetime(ctx.ano_min, 1, 1), None, MAX_PAGINAS_INDICE)`), abre (`busca.detalhar`, `WORKERS`) os da família (`busca.familia(it["tipo"]) is not None`) sem detalhe reaproveitável no cache da Busca (reaproveitável = `busca.citados_atuais(c)`, `"cancelamento" in c`, `it["ult_mov"]` e `c["_ult_mov_lista"] == it["ult_mov"]`), grava o cache e devolve `busca.Universo(cache["det"].values())`. `busca.SessaoExpirada` → `SessaoExpirada`; `requests.RequestException` → aviso no terminal e segue com o cache. Com `USAR_INDICE_ORIGEM = False`, devolve `busca.Universo([])` sem acessar nada.
  - `Ctx(sessao, cache, driver, ano_min=None)` ganha `uni` (começa `busca.Universo([])`); saem `lock_indice`, `indice`, `indice_info`.
  - `abrir(ctx, item, link=None, navegador=True)` — `navegador=False` pula o Localizar no navegador.
  - `buscar_novos(ctx, elab, html, nivel=1)` — mesma assinatura; `ctx.uni` lido com `getattr(ctx, "uni", None)`. Devolve achados ordenados por `chave_candidato`.

- [ ] **Step 1: Write the failing tests** em `tests/test_ferramentas.py`. Helper novo (processos acrescentados ao fake também entram em `POR_NUMERO`):

```python
FP = "Fase Preparatória de Procedimento Licitatório"
ETAPAS_FP = [("Elaboração de ETP", "Esta aqui 1 dia", True), ("Etapa Final", "", False)]
ETAPAS_PESQUISA = fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"]["etapas"]
ETAPAS_ANTES = fake1doc.PROCESSOS["DDDD3333EEEE4444FFFF"]["etapas"]

def _processo(monkeypatch, h, numero, **k):
    base = {"numero": numero, "objeto": f"objeto {numero}", "prioridade": "Alta", "etapas": ETAPAS_PESQUISA}
    monkeypatch.setitem(fake1doc.PROCESSOS, h, {**base, **k})
    monkeypatch.setitem(fake1doc.POR_NUMERO, numero.replace(".", ""), h)

def _preparar_verificar(dados, monkeypatch):
    from ferramentas1doc import verificar_planilha
    monkeypatch.setattr(verificar_planilha, "PAUSA_REQ", 0)
    monkeypatch.setattr(verificar_planilha, "ARQ_CACHE", os.path.join(str(dados["dados"]), "hash_cache_1doc.json"))
    return verificar_planilha, fake1doc.instalar(monkeypatch)

def _coluna(ws, titulo, numero):
    col = next(c.column for c in ws[1] if c.value == titulo)
    return ws.cell(_linha_de(ws, numero), col).value
```

  Testes (datas: `ONTEM = datetime.combine(date.today() - timedelta(days=1), time(9))`, `HOJE_10 = datetime.combine(date.today(), time(10))`):

```python
def test_verificar_novo_processo_que_cita_este(dados, cred, monkeypatch):
    """A Abertura criada à parte só cita a Fase Preparatória (sem origem no cabeçalho)."""
    _processo(monkeypatch, "FP00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000BBBB", "39.144/2026", emissao_dt=HOJE_10,
              despacho="Abertura referente ao processo nº 28.133/2026.")
    vp, _ = _preparar_verificar(dados, monkeypatch)
    ws = load_workbook(vp.executar(_planilha(dados["dados"] / "a.xlsx", ["28.133/2026"]), None, cred)).active
    assert _coluna(ws, "Processo filho", "28.133/2026") == "39.144/2026"
    assert "(cita este)" in _coluna(ws, "Observação", "28.133/2026")
    assert os.path.isfile(os.path.join(str(dados["dados"]), "1doc_cache.json"))   # cache da Busca

def test_verificar_citacao_de_processo_antigo_nao_vale(dados, cred, monkeypatch):
    """A Fase Preparatória cita uma Abertura emitida antes dela: é referência, não o novo processo."""
    _processo(monkeypatch, "FP00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=HOJE_10,
              despacho="Usar como modelo o processo nº 31.632/2026.")
    vp, _ = _preparar_verificar(dados, monkeypatch)
    assert vp.executar(_planilha(dados["dados"] / "a.xlsx", ["28.133/2026"]), None, cred) is None

def test_verificar_origem_vale_mais_que_citacao(dados, cred, monkeypatch):
    _processo(monkeypatch, "FP00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM,
              despacho="Segue o processo nº 39.500/2026.")
    _processo(monkeypatch, "AB00000000000000BBBB", "39.144/2026", etapas=ETAPAS_ANTES, emissao_dt=HOJE_10,
              pai=("28.133/2026", "FP00000000000000AAAA"))
    _processo(monkeypatch, "AB00000000000000CCCC", "39.500/2026", emissao_dt=HOJE_10, caixa=None)
    vp, _ = _preparar_verificar(dados, monkeypatch)
    ws = load_workbook(vp.executar(_planilha(dados["dados"] / "a.xlsx", ["28.133/2026"]), None, cred)).active
    assert _coluna(ws, "Processo filho", "28.133/2026") == "39.144/2026"
    assert _coluna(ws, "Etapa atual (1Doc)", "28.133/2026") == "Validação de Requisição"

def test_verificar_indice_falha_continua(dados, cred, monkeypatch, capsys):
    vp, fake = _preparar_verificar(dados, monkeypatch)
    from ferramentas1doc import busca
    monkeypatch.setattr(busca, "listar", lambda *a, **k: (_ for _ in ()).throw(requests.ConnectionError("caiu")))
    destino = vp.executar(_planilha(dados["dados"] / "a.xlsx", ["31.632/2026"]), None, cred)
    assert destino and "índice" in capsys.readouterr().out
```

  E em `tests/test_funcoes.py`, `test_processo_novo_do_cache_precisa_continuar_citado` passa a esperar o rótulo por módulo: `"citado em despacho"` no Faltantes e `"citado neste"` na Verificar; o `lambda` de `abrir` ganha `**kw`.

- [ ] **Step 2: Run** `python -m pytest -q tests/test_ferramentas.py -k "verificar" tests/test_funcoes.py -k "cache_precisa"` — Expected: FAIL (cita este não achado; antigo aceito; rótulo antigo).

- [ ] **Step 3: Implement** `detalhe_de`, `montar_novo`, `montar_universo`, `abrir(..., navegador=True)` e o novo `buscar_novos`:
  - `det_elab = detalhe_de(html) or {}`, com `numero` e `hash` do `elab` quando faltarem.
  - Candidatos, em ordem: cache `novo:<número>`; `ler_filhos(html)`; menções e links (`citacoes`); números citados (`citacoes`); `uni.filhos[número]`; quem cita este (`uni.citam` pelo número e pelo hash). Os do `uni` são pré-conferidos com `busca.aceita_mencao(det_elab, d)` antes de baixar.
  - Vínculo de cada candidato, pela página dele (`det_c = detalhe_de(pagina)`): origem no cabeçalho igual a este → `origem no 1Doc`; senão, só com `busca.aceita_mencao(det_elab, det_c)`: citado nesta página → `citado neste`; `det_c["citados"]` com o número ou o hash deste → `cita este`; senão descarta. Sai a regra "citação só vale para Abertura" (a família da Busca cobre).
  - `executar` chama `ctx.uni = montar_universo(ctx, cred)` depois de `Ctx(...)` e antes do `ThreadPoolExecutor`; captura `busca.SessaoExpirada` junto de `SessaoExpirada`.
  - `aplicar_novo_processo`: `alvo = decisivo(principal)`, `res["cadeia"] = cadeia(principal)`, `res["achados"] = novos`; `hashes_novos` percorre `via` e `continua`.
  - `processar`: `det = detalhe_de(html)`; `res["cancelamento"] = (det or {}).get("cancelamento") or {}`.

- [ ] **Step 4: Run** o mesmo comando e depois `python -m pytest -q tests` — Expected: PASS.

- [ ] **Step 5: Commit** `git commit -am "Verificar: índice da Busca, vínculo 'cita este' e citação só de processo posterior"`

---

### Task 3: Continuidade a partir de Abertura e possível duplicidade (c)

**Files:**
- Modify: `ferramentas1doc/verificar_planilha.py` (`buscar_continuacao`, `aplicar_continuacao`, `possivel_duplicidade`, chamadas em `processar` e em `buscar_novos`)
- Test: `tests/test_ferramentas.py`

**Interfaces:**
- Consumes: `aceita_continuacao`, `chave_candidato`, `decisivo`, `cadeia` (Task 1); `detalhe_de`, `montar_novo`, `ctx.uni`, `abrir(..., navegador=False)` (Task 2).
- Produces:
  - `buscar_continuacao(ctx, a: dict, pagina: str, det: dict | None, nivel: int = 1, vistos: set | None = None) -> list[dict]` — `a` tem `numero` e `hash`. Candidatos: `ler_filhos(pagina)`, `uni.filhos[número]`, citações da página (`citacoes`; número fora do `uni` e do cache → `abrir(..., navegador=False)`), quem cita `a` (`uni.citam`). Pré-confere com `aceita_continuacao(det, d_uni)` quando o `uni` tem o detalhe. Aceita pela página do candidato com `aceita_continuacao(det, det_c)` e vínculo `origem no 1Doc` (origem = `a`) / `citado neste` / `cita este`. Recursivo até `PROFUNDIDADE_MAX` (`novo["continua"]` = 1º da lista do nível seguinte). Ordem: `chave_candidato`.
  - `aplicar_continuacao(res: dict, conts: list[dict]) -> None` — `res["novo"] = decisivo(conts[0])`, `res["cadeia"] = cadeia(conts[0])`, `res["novos"]` com os números, `res["achados"] = conts`, `veredito`/`etapa` do decisivo, `obs = f"Continuou em {cadeia} ({vínculo}): {obs do decisivo}; etapa própria: {etapa da linha}"` (mais `; também: X, Y` se houver outros).
  - `possivel_duplicidade(ctx, res: dict) -> list[str]` — Abertura que decide a linha (a própria linha, se não continuou) e o processo anterior a ela (`pai` dela; na Elaboração, o nó anterior na cadeia). Outras Aberturas (`busca.familia_det(d) == 2`, sem cancelamento no `uni`) com o mesmo processo anterior em `uni.filhos`, mais as outras Aberturas não canceladas de `res["achados"]` quando o anterior é a própria linha, menos as da cadeia. Texto: `possível duplicidade: X também é Abertura de P`.
- `processar`: linha com a etapa de corte → `conts = buscar_continuacao(ctx, res, html, det)`; com resultado, `aplicar_continuacao`. Em `buscar_novos`, cada achado com `abertura=True` recebe `continua` de `buscar_continuacao`. No fim, `res["duplicidade"] = possivel_duplicidade(ctx, res)`.

- [ ] **Step 1: Write the failing tests** em `tests/test_ferramentas.py`:

```python
def test_verificar_abertura_que_continuou_em_outra(dados, cred, monkeypatch):
    _processo(monkeypatch, "AB00000000000000AAAA", "31.800/2026", etapas=ETAPAS_ANTES, emissao_dt=ONTEM,
              despacho="A demanda continuou no processo nº 41.000/2026.")
    _processo(monkeypatch, "AB00000000000000DDDD", "41.000/2026", emissao_dt=HOJE_10)
    vp, _ = _preparar_verificar(dados, monkeypatch)
    ws = load_workbook(vp.executar(_planilha(dados["dados"] / "a.xlsx", ["31.800/2026"]), None, cred)).active
    assert _coluna(ws, "Processo filho", "31.800/2026") == "41.000/2026"
    assert _coluna(ws, "Etapa atual (1Doc)", "31.800/2026") == "Pesquisa de Mercado"
    obs = _coluna(ws, "Observação", "31.800/2026")
    assert obs.startswith("Continuou em 41.000/2026 (citado neste)") and "etapa própria: Validação" in obs

def test_verificar_continuacao_pela_citacao_do_novo(dados, cred, monkeypatch):
    _processo(monkeypatch, "AB00000000000000AAAA", "31.800/2026", etapas=ETAPAS_ANTES, emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000DDDD", "41.000/2026", emissao_dt=HOJE_10,
              despacho="Substitui o processo nº 31.800/2026.")
    vp, _ = _preparar_verificar(dados, monkeypatch)
    ws = load_workbook(vp.executar(_planilha(dados["dados"] / "a.xlsx", ["31.800/2026"]), None, cred)).active
    assert "(cita este)" in _coluna(ws, "Observação", "31.800/2026")

def test_verificar_abertura_que_cita_o_pai_nao_muda(dados, cred, monkeypatch):
    """Cita a própria Fase Preparatória e uma Abertura de outra demanda: nenhuma é continuação."""
    _processo(monkeypatch, "FP00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    _processo(monkeypatch, "FP00000000000000EEEE", "27.000/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000AAAA", "31.800/2026", etapas=ETAPAS_ANTES, emissao_dt=ONTEM,
              pai=("28.133/2026", "FP00000000000000AAAA"),
              despacho="Origem: processo nº 28.133/2026. Ver o processo nº 41.000/2026.")
    _processo(monkeypatch, "AB00000000000000DDDD", "41.000/2026", emissao_dt=HOJE_10,
              pai=("27.000/2026", "FP00000000000000EEEE"))
    vp, _ = _preparar_verificar(dados, monkeypatch)
    assert vp.executar(_planilha(dados["dados"] / "a.xlsx", ["31.800/2026"]), None, cred) is None

def test_verificar_possivel_duplicidade(dados, cred, monkeypatch):
    _processo(monkeypatch, "FP00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    for h, n in (("AB00000000000000AAAA", "31.800/2026"), ("AB00000000000000DDDD", "41.000/2026")):
        _processo(monkeypatch, h, n, emissao_dt=HOJE_10, pai=("28.133/2026", "FP00000000000000AAAA"))
    vp, _ = _preparar_verificar(dados, monkeypatch)
    ws = load_workbook(vp.executar(_planilha(dados["dados"] / "a.xlsx", ["31.800/2026"]), None, cred)).active
    assert _coluna(ws, "Repetição (conferir)", "31.800/2026") == \
        "possível duplicidade: 41.000/2026 também é Abertura de 28.133/2026"
```

  (O último depende da coluna da Task 4; até lá, conferir `possivel_duplicidade` pelo resultado de `vp.processar`. Ele é reconferido na Task 4.)

- [ ] **Step 2: Run** `python -m pytest -q tests/test_ferramentas.py -k "continu or cita_o_pai or duplicidade"` — Expected: FAIL.
- [ ] **Step 3: Implement** as três funções e as chamadas.
- [ ] **Step 4: Run** o mesmo comando e `python -m pytest -q tests` — Expected: PASS (exceto o de duplicidade, se a coluna ainda não existir).
- [ ] **Step 5: Commit** `git commit -am "Verificar: continuidade a partir de Abertura e possível duplicidade"`

---

### Task 4: Colunas novas e opções de tirar linhas (a, d)

**Files:**
- Modify: `ferramentas1doc/verificar_planilha.py` (`COLUNAS_NOVAS`, `COLUNAS_GERADAS`, `entra`, `exportar`, `executar`, `main`, docstring do módulo)
- Test: `tests/test_ferramentas.py` (ajusta `test_verificar_planilha` e novos)

**Interfaces:**
- Consumes: `marcar_repeticoes`, `aplicar_opcoes`, `texto_cancelamento` (Task 1).
- Produces: `executar(caminho, aba, cred, pasta_saida=None, abrir=None, pasta_html=None, sem_repetir=False, sem_cancelados=False)`; CLI `--sem-repetir`, `--sem-cancelados`. `entra(r)` é falso com `r.get("omitido")`. O resumo do terminal lista `Tirados da planilha: …` com o que `aplicar_opcoes` devolveu.

- [ ] **Step 1: Write the failing tests:**
  - Em `test_verificar_planilha`, o cabeçalho passa a ser `["Etapa atual (1Doc)", "Processo pai", "Processo filho", "Menções", "Objeto (abertura)", "Cancelamento citado (conferir)", "Repetição (conferir)", "Observação"]`.

```python
def test_verificar_repeticao_e_sem_repetir(dados, cred, monkeypatch):
    _processo(monkeypatch, "FP00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000BBBB", "39.144/2026", emissao_dt=HOJE_10,
              pai=("28.133/2026", "FP00000000000000AAAA"))
    vp, _ = _preparar_verificar(dados, monkeypatch)
    planilha = _planilha(dados["dados"] / "a.xlsx", ["28.133/2026", "39.144/2026", "39.144/2026"])
    linhas = _valores(vp.executar(planilha, None, cred))
    rep = {(l[0], i): l[11] for i, l in enumerate(linhas[1:], 2)}
    assert rep[("28.133/2026", 2)] == "processo seguinte 39.144/2026 na linha 3, 4"
    assert rep[("39.144/2026", 3)] == "mesmo número na linha 4; processo anterior 28.133/2026 na linha 2"
    linhas = _valores(vp.executar(planilha, None, cred, sem_repetir=True))
    assert [l[0] for l in linhas[1:]] == ["39.144/2026"]

def test_verificar_cancelamento_e_sem_cancelados(dados, cred, monkeypatch):
    monkeypatch.setitem(fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"], "despacho",
                        "Solicito o cancelamento deste processo.")
    vp, _ = _preparar_verificar(dados, monkeypatch)
    planilha = _planilha(dados["dados"] / "a.xlsx", ["31.632/2026"])
    ws = load_workbook(vp.executar(planilha, None, cred)).active
    assert _coluna(ws, "Cancelamento citado (conferir)", "31.632/2026").startswith("Despacho 1: ")
    assert vp.executar(planilha, None, cred, sem_cancelados=True) is None

def test_verificar_saida_anterior_refaz_colunas(dados, cred, monkeypatch):
    """Planilha de entrada = saída anterior: as colunas geradas (inclusive as novas) saem e voltam uma vez."""
    vp, _ = _preparar_verificar(dados, monkeypatch)
    primeira = vp.executar(_planilha(dados["dados"] / "a.xlsx", ["31.632/2026"]), None, cred)
    cab = _valores(vp.executar(primeira, None, cred))[0]
    assert cab.count("Repetição (conferir)") == 1 and cab.count("Cancelamento citado (conferir)") == 1
```

- [ ] **Step 2: Run** `python -m pytest -q tests/test_ferramentas.py -k verificar` — Expected: FAIL.
- [ ] **Step 3: Implement**: `executar` chama `marcar_repeticoes(resultados)` e `aplicar_opcoes(...)` antes de `exportar`; `exportar` escreve `texto_cancelamento(r)` e `"; ".join(r["repeticao"])`; `main` ganha as duas opções; a docstring do módulo descreve índice, vínculos, continuação, colunas e opções.
- [ ] **Step 4: Run** `python -m pytest -q tests` — Expected: PASS (inclui `test_verificar_possivel_duplicidade`).
- [ ] **Step 5: Commit** `git commit -am "Verificar: colunas de cancelamento e repetição, opções para tirar linhas"`

---

### Task 5: Janela e documentação

**Files:**
- Modify: `ferramentas1doc/gui/abas.py` (`AbaVerificar`), `README.md` (seção *Aba Verificar planilha*), `NOTAS_DA_VERSAO.md` (seção nova no topo, "Próxima versão"), `DESENVOLVIMENTO.md` (cache `1doc_cache.json` também usado pela Verificar)
- Test: `tests/test_janela.py`

**Interfaces:**
- Consumes: `executar(..., sem_repetir=, sem_cancelados=)` (Task 4).
- Produces: `AbaVerificar.sem_repetir`, `AbaVerificar.sem_cancelados` (`tk.BooleanVar`, desmarcadas), com os textos **"Não repetir a mesma demanda (tira a linha cujo processo seguinte também está na planilha e os números repetidos)"** e **"Tirar os que citam cancelamento no último despacho"**.

- [ ] **Step 1: Write the failing test** em `tests/test_janela.py`, no molde de `test_faltantes_periodo_vai_para_a_execucao_e_fica_salvo`:

```python
def test_verificar_opcoes_vao_para_a_execucao(janela, dados, cred, monkeypatch):
    from openpyxl import Workbook
    from ferramentas1doc import verificar_planilha
    planilha = str(dados["dados"] / "acomp.xlsx")
    Workbook().save(planilha)
    chamadas = []
    monkeypatch.setattr(verificar_planilha, "executar", lambda *a, **k: chamadas.append(k))
    aba = janela.abas[3]
    aba.planilha.set(planilha)
    aba.tarefa()[1](cred)
    aba.sem_repetir.set(True)
    aba.sem_cancelados.set(True)
    aba.tarefa()[1](cred)
    assert [(c["sem_repetir"], c["sem_cancelados"]) for c in chamadas] == [(False, False), (True, True)]
```

- [ ] **Step 2: Run** `xvfb-run -a python -m pytest -q tests/test_janela.py -k verificar_opcoes` (onde houver Tk) — Expected: FAIL (`AttributeError: sem_repetir`). Sem Tk no ambiente, o teste fica para o CI do Windows; dizer isso no relatório final.
- [ ] **Step 3: Implement** as duas caixas em `self.extra` (cada uma numa linha, antes da de diagnóstico) e o texto de apresentação da aba citando as colunas novas; README, NOTAS_DA_VERSAO e DESENVOLVIMENTO.
- [ ] **Step 4: Run** `python -m pytest -q tests` (e o de janela onde houver Tk) — Expected: PASS.
- [ ] **Step 5: Commit** `git commit -am "Verificar: opções na janela e documentação"` e `git push -u origin claude/kind-clarke-jpceo5`.
