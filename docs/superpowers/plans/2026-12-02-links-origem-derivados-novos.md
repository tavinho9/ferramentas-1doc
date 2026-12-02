# Links para o 1Doc nas colunas de origem, derivados e novos processos — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Na folha *Resultado* da Busca, as células "Processo de origem", "Processos derivados" e "Novos processos (vínculo)" ganham link para o 1Doc.

**Architecture:** `parse_detalhe` passa a guardar o hash do processo de origem (`pai_hash`). `consolidar` calcula um endereço por coluna (`pai_url`, `derivados_url`, `novos_url`) com `endereco_citado`, que já cai no número conhecido quando falta o hash. `escrever_xlsx` aplica o link nas três colunas, como já faz em "Nº Processo" e "Menções".

**Tech Stack:** Python 3, BeautifulSoup, openpyxl, pytest (fake do 1Doc em `tests/fake1doc.py`).

**Spec:** `docs/superpowers/specs/2026-12-02-links-origem-derivados-novos-design.md`

## Global Constraints

- Um link por célula: o do **primeiro** número da célula que tenha endereço conhecido; a ordem do texto não muda.
- Texto, ordem e largura das colunas não mudam; nenhuma coluna nova; o CSV não muda.
- Sem endereço conhecido, a célula fica sem link (nunca um link "chutado" pelo número sozinho).
- Estilo do link: `Font(color="0563C1", underline="single")`.
- `VERSAO` do cache **não** sobe: detalhe antigo, sem `pai_hash`, é coberto pelo fallback de `endereco_citado`.

## Review Focus

- Célula vazia (sem pai, sem derivados, sem novos): sem link. → teste na Task 2.
- Detalhe do cache antigo sem `pai_hash`: link pelo número, se o pai foi aberto na busca; senão, sem link e sem erro. → teste na Task 2.
- Derivado que não é Proc. Administrativo (ex.: memorando) e vem primeiro na coluna: o link é o dele, pois é o primeiro da célula. → coberto pelo teste existente `test_busca_novo_processo` estendido na Task 2.
- Processo novo achado só por menção, sem hash na emissão: usa `n["url"]` já resolvido. → teste na Task 2 (`test_busca_novo_processo_por_mencao`).
- Cabeçalho de origem sem `<a href>` (processo sem pai): `pai_hash` vazio. → teste na Task 1.

---

### Task 1: Guardar o hash do processo de origem no detalhe

**Files:**
- Modify: `ferramentas1doc/busca.py` (`parse_detalhe`, ~linha 923 e o dict de retorno ~linha 1012)
- Test: `tests/test_funcoes.py`

**Interfaces:**
- Produces: `parse_detalhe(html, agora)["pai_hash"] -> str` — hash em maiúsculas do link `.emission_infos_item_from a[href]` (parâmetro `hash` da query), ou `""`.

- [ ] **Step 1: Write the failing tests** em `tests/test_funcoes.py`, usando `fake1doc.detalhe(h)` para gerar a página:

```python
def test_parse_detalhe_guarda_hash_do_pai(monkeypatch):
    from ferramentas1doc import busca
    h = "AAAA1111BBBB2222CCCC"
    monkeypatch.setitem(fake1doc.PROCESSOS[h], "pai", ("28.133/2026", "ee83f4ff471135384c9d6f40"))
    det = busca.parse_detalhe(fake1doc.detalhe(h), datetime.now())
    assert det["pai"] == "28.133/2026"
    assert det["pai_hash"] == "EE83F4FF471135384C9D6F40"

def test_parse_detalhe_sem_pai_hash_vazio():
    from ferramentas1doc import busca
    det = busca.parse_detalhe(fake1doc.detalhe("AAAA1111BBBB2222CCCC"), datetime.now())
    assert det["pai"] == "" and det["pai_hash"] == ""
```

(Importar `fake1doc` como os outros testes o fazem; se `PROCESSOS[h]` já tiver `pai`, usar outro hash do fake sem pai no segundo teste.)

- [ ] **Step 2:** `python -m pytest tests/test_funcoes.py -k pai_hash -q` → FAIL (`KeyError: 'pai_hash'`).
- [ ] **Step 3:** Em `parse_detalhe`, ler `soup.select_one(".emission_infos_item_from a[href]")` e extrair o `hash` com `parse_qs(urlparse(href).query)`, como `_eventos` já faz; incluir `"pai_hash": ... .upper()` no dict de retorno ao lado de `"pai"`.
- [ ] **Step 4:** `python -m pytest -q` → tudo passa.
- [ ] **Step 5: Commit** — `git commit -am "Busca: guarda o hash do processo de origem"`

### Task 2: Endereços nas três colunas e links no xlsx

**Files:**
- Modify: `ferramentas1doc/busca.py` (`consolidar` ~linha 1360-1415; `escrever_xlsx` ~linha 1683-1693)
- Modify: `README.md` (seção "O que sai na planilha")
- Test: `tests/test_ferramentas.py`

**Interfaces:**
- Consumes: `det["pai_hash"]` (Task 1); `endereco_citado(numero, hash_, uni, base, itd) -> str` (existente); `det["emissoes"]` `[{numero, hash, …}]`; `novos[i]["url"]`, `novos[i]["hash"]`.
- Produces: em cada registro `r`, `r["pai_url"]`, `r["derivados_url"]`, `r["novos_url"] -> str` (`""` quando não há endereço).

Regras (em `consolidar`, depois de `base`/`itd` já calculados):
- `pai_url = endereco_citado(det.get("pai",""), det.get("pai_hash",""), uni, base, itd)` se houver `pai`, senão `""`.
- `derivados_url`: percorre `det.get("derivados")` na ordem; para cada número, o hash vem da emissão de mesmo número (`det.get("emissoes")`), se houver; o primeiro `endereco_citado(...)` não vazio vence.
- `novos_url`: percorre `novos` na ordem; `n.get("url") or endereco_citado(n["numero"], n.get("hash",""), uni, base, itd)`; o primeiro não vazio vence.
- Em `escrever_xlsx`, um mapa `{"pai": "pai_url", "derivados": "derivados_url", "novos_texto": "novos_url"}`: se a célula tem valor e `r.get(campo_url)`, aplica `hyperlink` e a fonte de link.

- [ ] **Step 1: Write the failing tests** em `tests/test_ferramentas.py`. Helper local para achar a coluna pelo cabeçalho (como no teste de Menções):

```python
def _link(ws, rotulo, linha):
    col = next(c.column_letter for c in ws[1] if c.value == rotulo)
    return ws[f"{col}{linha}"].hyperlink
```

Em `test_busca_novo_processo` (já tem derivados `40.001/2026` hash `9999AAAA0000BBBB1111` e `512/2026`), acrescentar:

```python
    ws = load_workbook(res["arquivo"])["Resultado"]
    assert "hash=9999AAAA0000BBBB1111" in _link(ws, "Processos derivados", 2).target
    assert "hash=9999AAAA0000BBBB1111" in _link(ws, "Novos processos (vínculo)", 2).target
    assert _link(ws, "Processo de origem", 2) is None        # sem pai, sem link
```

Em `test_busca_novo_processo_por_mencao`, acrescentar:

```python
    assert "hash=AB02AAAA0000000000BB" in _link(resultado, "Novos processos (vínculo)", 3).target
```

Novo teste `test_busca_link_do_processo_de_origem`: com `monkeypatch.setitem(fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"], "pai", ("28.133/2026", "EE83F4FF471135384C9D6F40"))`, rodar a busca como em `test_busca_novo_processo` (sem `--novo-processo`) e conferir:

```python
    assert "hash=EE83F4FF471135384C9D6F40" in _link(ws, "Processo de origem", 2).target
```

Novo teste `test_busca_origem_cache_antigo_sem_hash`: rodar uma vez online, apagar `pai_hash` do detalhe no arquivo de cache, rodar `--offline` com saída xlsx e conferir que a célula "Processo de origem" fica **sem** link (pai não aberto na busca) e que a execução não falha. (Se o pai também estiver no resultado, o link sai pelo número: acrescentar esse caso se o fake permitir colocar o pai na mesma caixa.)

- [ ] **Step 2:** `python -m pytest tests/test_ferramentas.py -k "busca" -q` → os novos asserts falham (hyperlink `None`).
- [ ] **Step 3:** Implementar as regras acima em `consolidar` e `escrever_xlsx`.
- [ ] **Step 4:** `python -m pytest -q` → tudo passa (136 + novos).
- [ ] **Step 5:** Em `README.md`, seção "O que sai na planilha" da Busca, acrescentar o item: "*Processo de origem*, *Processos derivados* e *Novos processos (vínculo)*: clicar na célula abre o processo no 1Doc (com vários números, o primeiro da lista; os demais estão na aba *Novos processos*)."
- [ ] **Step 6: Commit** — `git commit -am "Busca: links para o 1Doc nas colunas de origem, derivados e novos processos"`
