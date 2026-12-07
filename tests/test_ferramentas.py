"""As quatro ferramentas de ponta a ponta contra o 1Doc de mentira (fake1doc).

Confere a ligação nova (sessão por cookies, executar(), pasta de saída,
cache na pasta de dados) e que as regras de antes continuam dando o mesmo
resultado nos dois processos de exemplo.
"""

import json
import os
from datetime import date, datetime, time, timedelta

import pytest
import requests
from openpyxl import Workbook, load_workbook

import fake1doc


def _planilha(caminho, numeros):
    wb = Workbook()
    ws = wb.active
    ws.title = "Acompanhamento"
    ws.append(["Nº Processo", "Prioridade", "Objeto", "Etapa", "Secretaria"])
    for n in numeros:
        ws.append([n, "Alta", "objeto", "etapa", "Secretaria de Saúde"])
    wb.save(caminho)
    return str(caminho)


def _valores(caminho, aba=None):
    wb = load_workbook(caminho)
    ws = wb[aba] if aba else wb.active
    return [[c.value for c in linha] for linha in ws.iter_rows()]


def _link(ws, rotulo, linha):
    col = next(c.column_letter for c in ws[1] if c.value == rotulo)
    return ws[f"{col}{linha}"].hyperlink


def test_processos_do_dia(dados, cred, monkeypatch):
    from ferramentas1doc import processos_do_dia
    monkeypatch.setattr(processos_do_dia, "PAUSA_REQ", 0)
    fake = fake1doc.instalar(monkeypatch)
    caminho = processos_do_dia.executar(date.today(), cred)
    assert caminho == os.path.join(str(dados["saida"]), f"processos novos {date.today():%d.%m}.xlsx")
    linhas = _valores(caminho)
    assert linhas[0] == ["Nº Processo", "Prioridade", "Objeto", "Etapa", "Secretaria"]
    # hoje: só entra quem está na etapa atual há menos de 24h (P1, "Esta aqui 2 horas")
    assert [l[0] for l in linhas[1:]] == ["31.632/2026"]
    assert linhas[1][2] == "Aquisição de medicamentos para a rede municipal de saúde"   # campo da abertura
    assert linhas[1][3] == "Pesquisa de Mercado — Abertura"
    assert linhas[1][4] == "Secretaria de Saúde"
    js = json.load(open(os.path.join(str(dados["saida"]), "processos_do_dia.json"), encoding="utf-8"))
    assert js["total"] == 2 and js["dia"] == f"{date.today():%d/%m/%Y}"
    p2 = [i for i in js["itens"] if i["numero"] == "31.700/2026"][0]
    assert p2["incluir"] is False and p2["motivo"] == "etapa atual há 1 dia ou mais"
    assert ("GET", "caixa") in fake.pedidos


def test_processos_do_dia_rejeita_futuro(dados, cred):
    from ferramentas1doc import processos_do_dia
    with pytest.raises(SystemExit, match="ainda não chegou"):
        processos_do_dia.executar(date.today() + timedelta(days=1), cred)


def test_processos_do_dia_sessao_caida_apaga_a_salva(dados, cred, monkeypatch):
    from ferramentas1doc import processos_do_dia, sessao
    sessao.salvar(cred)
    fake1doc.instalar(monkeypatch, logado=False)
    assert processos_do_dia.executar(date.today(), cred) is None
    assert sessao.carregar_salva() is None


def test_cancelar_interrompe(dados, cred, monkeypatch):
    from ferramentas1doc import processos_do_dia, sessao
    fake1doc.instalar(monkeypatch)
    sessao.CANCELAR.set()
    with pytest.raises(sessao.Cancelado):
        processos_do_dia.executar(date.today(), cred)


def test_busca(dados, cred, monkeypatch):
    from ferramentas1doc import busca, busca_argv
    fake1doc.instalar(monkeypatch)
    argv = busca_argv.montar_argv({"caixas": ["entrada"], "etapa": "Pesquisa de Mercado", "csv": True},
                                  pasta_saida=str(dados["saida"]))
    argv += ["--pausa", "0"]
    res = busca.main(argv, cred=cred)
    assert [r["numero"] for r in res["regs"]] == ["31.632/2026"]
    assert os.path.dirname(res["arquivo"]) == str(dados["saida"])
    assert [l[0] for l in _valores(res["arquivo"], "Resultado")] == ["Nº Processo", "31.632/2026"]
    linhas = _valores(res["arquivo"], "Resultado")
    assert linhas[1][linhas[0].index("Secretaria")] == "Secretaria de Saúde"
    assert any(f.endswith(".csv") for f in os.listdir(str(dados["saida"])))
    assert os.path.isfile(os.path.join(str(dados["dados"]), "1doc_cache.json"))     # cache na pasta de dados

    # a mesma consulta sem acessar o 1Doc, só com o cache
    fake1doc.instalar(monkeypatch, logado=False)
    res2 = busca.main(["--offline", "--antes-de", "Pesquisa de Mercado", "--sem-xlsx"])
    assert [r["numero"] for r in res2["regs"]] == ["31.700/2026"]


def test_busca_novo_processo(dados, cred, monkeypatch):
    from ferramentas1doc import busca, busca_argv
    tres_dias = datetime.combine(date.today() - timedelta(days=3), time(14, 30))
    monkeypatch.setitem(fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"], "emissoes", [
        ("Proc. Administrativo", "40.001/2026", "9999AAAA0000BBBB1111", tres_dias),
        ("Memorando", "512/2026", "8888CCCC9999DDDD0000", datetime.combine(date.today(), time(8, 0)))])
    fake = fake1doc.instalar(monkeypatch)
    argv = busca_argv.montar_argv({"caixas": ["entrada"], "novo_processo": "Sim"}, pasta_saida=str(dados["saida"]))
    res = busca.main(argv + ["--pausa", "0"], cred=cred)
    assert [r["numero"] for r in res["regs"]] == ["31.632/2026"]
    assert res["regs"][0]["novo_processo_em"] == tres_dias
    assert res["regs"][0]["derivados"] == "40.001/2026, 512/2026"   # a coluna de antes segue com tudo
    linhas = _valores(res["arquivo"], "Resultado")
    assert linhas[1][linhas[0].index("Novo processo emitido em")] == tres_dias
    # só o processo: o memorando emitido a partir dele fica de fora
    assert _valores(res["arquivo"], "Novos processos") == [
        ["Nº Processo", "Objeto", "Novo processo", "Vínculo", "Citação", "Emitido em", "Autor", "Setor",
         "Etapa atual do processo", "Etapa do novo processo"],
        ["31.632/2026", "Aquisição de medicamentos para a rede municipal de saúde", "40.001/2026", "emissão", None, tres_dias, "Maria da Silva",
         "SS-DAF", "Pesquisa de Mercado", None]]
    assert linhas[1][linhas[0].index("Novos processos (vínculo)")] == "40.001/2026 (emissão)"
    link = load_workbook(res["arquivo"])["Novos processos"]["C2"].hyperlink.target
    assert "hash=9999AAAA0000BBBB1111" in link
    ws = load_workbook(res["arquivo"])["Resultado"]
    assert "hash=9999AAAA0000BBBB1111" in _link(ws, "Processos derivados", 2).target
    assert "hash=9999AAAA0000BBBB1111" in _link(ws, "Novos processos (vínculo)", 2).target
    assert _link(ws, "Processo de origem", 2) is None        # sem pai, sem link
    assert "emitiu novo processo a partir dele" in dict(res["params"])["Filtros"]

    fake1doc.instalar(monkeypatch, logado=False)

    def offline(*opcoes):
        return busca.main(["--offline", "--sem-xlsx", *opcoes])

    assert [r["numero"] for r in offline("--novo-processo-de", "-5", "--novo-processo-ate", "ontem")["regs"]] \
        == ["31.632/2026"]
    assert offline("--novo-processo-de", "hoje")["regs"] == []       # o de hoje é memorando, não processo
    assert [r["numero"] for r in offline("--sem-novo-processo")["regs"]] == ["31.700/2026"]
    # com período, a aba Novos processos diz quais caíram nele
    saida = os.path.join(str(dados["saida"]), "periodo.xlsx")
    busca.main(["--offline", "--saida", saida, "--novo-processo-de", "-5"])
    assert [l[6] for l in _valores(saida, "Novos processos")] == ["No período filtrado?", "sim"]

    # Cache gravado antes de a busca ler as emissões (só com os números em "derivados")
    arq = os.path.join(str(dados["dados"]), "1doc_cache.json")
    with open(arq, encoding="utf-8") as f:
        cache = json.load(f)
    for det in cache["det"].values():
        del det["emissoes"]
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(cache, f)
    # sem acessar o 1Doc, o período não tem como ser conferido: lacuna declarada, não chute
    res = offline("--novo-processo-de", "-5")
    assert res["regs"] == []
    assert [(f["numero"], f["motivo"]) for f in res["falhas"]] == [
        ("31.632/2026", "cache sem a data do novo processo (modo offline)")]
    assert [r["numero"] for r in offline("--novo-processo")["regs"]] == ["31.632/2026"]
    # com acesso, só o processo que tem derivado é reaberto; o outro vem do cache
    fake = fake1doc.instalar(monkeypatch)
    res = busca.main(["--novo-processo-de", "-5", "--sem-xlsx", "--pausa", "0"], cred=cred)
    assert [r["numero"] for r in res["regs"]] == ["31.632/2026"] and not res["falhas"]
    assert fake.pedidos.count(("GET", "doc/ver")) == 1


FASE_PREP = "Fase Preparatória de Procedimento Licitatório"
# Como o 1Doc mostra, abaixo do despacho, o documento mencionado nele (marcação real, outro hash)
MENCAO_PRE_VISUALIZAR = """<a class=" pre_visualizar" data-mention="2"
  href="./?pg=doc/ver&amp;hash=AB02AAAA0000000000BB&amp;itd=3&amp;origem=emissao_anexada">
  <i class="icon-folder-open"></i> Proc. Administrativo 39.144/2026 - Abertura de Procedimento Licitatório </a>"""
ETAPAS_FASE = [("Elaboração de Documentos", "Ficou aqui 2 dias", False), ("Etapa Final", "Esta aqui 5 dias", True)]


def _mencoes(monkeypatch):
    """Fases preparatórias na caixa Em aberto e as aberturas que saíram delas sem a emissão normal
    ('a partir deste documento'): a abertura cita a fase, ou a fase cita a abertura."""
    from ferramentas1doc import busca
    hoje = datetime.combine(busca.agora_br().date(), time(9, 15))   # o "-1" da busca conta do dia em Brasília
    proc = {
        # a Abertura 41.000 (Arquivados) cita esta: "cita este"
        "FP01AAAA0000000000AA": {"numero": "30.500/2026", "objeto": "Fase de medicamentos", "assunto": FASE_PREP,
                                 "etapas": ETAPAS_FASE, "prioridade": "Alta", "emissao_dt": hoje - timedelta(days=10),
                                 "despacho": "Concluída a fase preparatória."},
        # esta menciona a Abertura 39.144, que não está em caixa nenhuma do setor: "citado neste". A
        # menção do 1Doc só aparece na lista de documentos mencionados, fora do texto do despacho.
        "FP02AAAA0000000000BB": {"numero": "30.600/2026", "objeto": "Fase de merenda", "assunto": FASE_PREP,
                                 "etapas": ETAPAS_FASE, "prioridade": "Alta", "emissao_dt": hoje - timedelta(days=10),
                                 "despacho": "A demanda segue para a abertura.", "anexos": MENCAO_PRE_VISUALIZAR},
        # citada só por quem não conta: abertura com outra origem e processo de pagamento
        "FP03AAAA0000000000CC": {"numero": "30.700/2026", "objeto": "Fase de obras", "assunto": FASE_PREP,
                                 "etapas": ETAPAS_FASE, "prioridade": "Alta", "emissao_dt": hoje - timedelta(days=10),
                                 "despacho": "Aguardando os ajustes da secretaria."},
        "AB01AAAA0000000000AA": {"numero": "41.000/2026", "objeto": "Medicamentos", "caixa": "arquivo",
                                 "etapas": fake1doc.PROCESSOS["DDDD3333EEEE4444FFFF"]["etapas"], "prioridade": "Alta",
                                 "emissao_dt": hoje - timedelta(days=2),
                                 "despacho": "Abertura referente à Fase Preparatória nº 30.500/2026."},
        "AB02AAAA0000000000BB": {"numero": "39.144/2026", "objeto": "Merenda", "caixa": None,
                                 "etapas": fake1doc.PROCESSOS["DDDD3333EEEE4444FFFF"]["etapas"], "prioridade": "Alta",
                                 "emissao_dt": hoje - timedelta(days=1), "despacho": "Para validação."},
        "AB03AAAA0000000000CC": {"numero": "41.100/2026", "objeto": "Obras", "caixa": "arquivo",
                                 "etapas": fake1doc.PROCESSOS["DDDD3333EEEE4444FFFF"]["etapas"], "prioridade": "Alta",
                                 "emissao_dt": hoje - timedelta(days=1), "pai": ("28.000/2026", "ZZZZ0000ZZZZ0000ZZZZ"),
                                 "despacho": "Ver também o processo 30.700/2026."},
        "PG01AAAA0000000000CC": {"numero": "41.200/2026", "objeto": "Pagamento", "caixa": "saida",
                                 "assunto": "Pagamento de Fornecedor", "etapas": ETAPAS_FASE, "prioridade": "Baixa",
                                 "emissao_dt": hoje, "despacho": "Pagamento do processo nº 30.700/2026."},
    }
    for h, p in proc.items():
        monkeypatch.setitem(fake1doc.PROCESSOS, h, p)
        monkeypatch.setitem(fake1doc.POR_NUMERO, p["numero"].replace(".", ""), h)
    return hoje


def test_busca_novo_processo_por_mencao(dados, cred, monkeypatch):
    from ferramentas1doc import busca
    hoje = _mencoes(monkeypatch)
    fake = fake1doc.instalar(monkeypatch)

    def buscar(*opcoes, offline=False):
        base = ["--offline"] if offline else ["--pausa", "0"]
        return busca.main([*base, "--fase", "Elaboração", "--sem-xlsx", *opcoes], cred=None if offline else cred)

    saida = os.path.join(str(dados["saida"]), "mencoes.xlsx")
    res = busca.main(["--pausa", "0", "--fase", "Elaboração", "--novo-processo", "--saida", saida], cred=cred)
    assert [r["numero"] for r in res["regs"]] == ["30.500/2026", "30.600/2026"]
    assert [r["novos_texto"] for r in res["regs"]] == ["41.000/2026 (cita este)", "39.144/2026 (citado neste)"]
    assert [r["mencoes"] for r in res["regs"]] == ["", "39.144/2026 (filho)"]       # coluna Menções
    # a data é a de emissão do processo novo
    assert [r["novo_processo_em"].date() for r in res["regs"]] == [(hoje - timedelta(days=2)).date(),
                                                                  (hoje - timedelta(days=1)).date()]
    aba = _valores(saida, "Novos processos")
    assert [(l[0], l[2], l[3], l[4], l[9]) for l in aba[1:]] == [
        ("30.500/2026", "41.000/2026", "cita este", "número no texto", "Validação de Requisição"),
        ("30.600/2026", "39.144/2026", "citado neste", "menção do 1Doc", "Validação de Requisição")]
    assert "hash=AB02AAAA0000000000BB" in load_workbook(saida)["Novos processos"]["C3"].hyperlink.target
    # a célula Menções leva ao processo citado (antes ficava sem link na Busca)
    resultado = load_workbook(saida)["Resultado"]
    col = next(c.column_letter for c in resultado[1] if c.value == "Menções")
    assert resultado[f"{col}3"].value == "39.144/2026 (filho)"
    assert "hash=AB02AAAA0000000000BB" in resultado[f"{col}3"].hyperlink.target
    assert resultado[f"{col}2"].hyperlink is None                        # sem menção, sem link
    assert "hash=AB02AAAA0000000000BB" in _link(resultado, "Novos processos (vínculo)", 3).target
    params = dict(res["params"])
    assert "(emissão normal ou menção)" in params["Filtros"]
    # 5 da família em Em aberto (já abertos pela busca) e 2 aberturas nos Arquivados; o pagamento fica de fora
    assert "índice das caixas: 7 processo(s) da família da licitação" in params["Menções"]
    assert "(2 aberto(s) agora); citados nos despachos abertos agora: 1" in params["Menções"]
    # o índice leu as quatro caixas; a abertura fora delas foi aberta pelo link do despacho
    assert len([q for q in fake.intervalos if q]) == 4
    assert ("GET", "doc/ver") in fake.pedidos

    assert [r["numero"] for r in buscar("--sem-novo-processo")["regs"]] == ["30.700/2026"]
    assert [r["numero"] for r in buscar("--novo-processo-de", "-1")["regs"]] == ["30.600/2026"]
    # a coluna Menções mostra a menção mesmo quando ela não decide pai nem filho
    sem = buscar("--sem-mencoes", "--sem-novo-processo")
    assert [(r["numero"], r["mencoes"]) for r in sem["regs"]] == [
        ("30.500/2026", ""), ("30.600/2026", "39.144/2026"), ("30.700/2026", "")]
    # só a emissão normal: nenhuma das três tem o evento, e o índice não é montado
    fake.pedidos.clear()
    assert buscar("--sem-mencoes", "--novo-processo")["regs"] == []
    assert fake.pedidos.count(("GET", "caixa")) == 1                 # só a caixa Em aberto
    assert "--sem-mencoes" in dict(buscar("--sem-mencoes", "--novo-processo")["params"])["Menções"]

    # de novo, com o cache: nada é reaberto (a última movimentação não mudou)
    fake.pedidos.clear()
    assert [r["numero"] for r in buscar("--novo-processo")["regs"]] == ["30.500/2026", "30.600/2026"]
    assert ("GET", "doc/ver") not in fake.pedidos
    # sem acessar o 1Doc, com o que ficou no cache
    fake1doc.instalar(monkeypatch, logado=False)
    assert [r["numero"] for r in buscar("--novo-processo", offline=True)["regs"]] == ["30.500/2026", "30.600/2026"]
    assert [r["numero"] for r in buscar("--sem-novo-processo", offline=True)["regs"]] == ["30.700/2026"]

    # Cache gravado antes de a busca ler as menções: no --offline, lacuna declarada
    arq = os.path.join(str(dados["dados"]), "1doc_cache.json")
    with open(arq, encoding="utf-8") as f:
        cache = json.load(f)
    for det in cache["det"].values():
        del det["citados"]
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(cache, f)
    res = buscar("--sem-novo-processo", offline=True)
    assert res["regs"] == [] and {f["motivo"] for f in res["falhas"]} == {
        "cache sem as menções a outros processos (modo offline)"}
    # sem o filtro de novo processo, o cache antigo serve como antes, com a lacuna anotada
    antigo = buscar(offline=True)["regs"]
    assert len(antigo) == 3 and all("menções não lidas" in "; ".join(r["_obs"]) for r in antigo)
    # com acesso, reabre o que não tem as menções (mesmo sem o filtro) e volta ao mesmo resultado
    fake = fake1doc.instalar(monkeypatch)
    assert len(buscar()["regs"]) == 3 and fake.pedidos.count(("GET", "doc/ver")) == 5
    assert [r["numero"] for r in buscar("--sem-novo-processo")["regs"]] == ["30.700/2026"]


def _preparar_faltantes(dados, monkeypatch):
    from ferramentas1doc import faltantes
    monkeypatch.setattr(faltantes, "PAUSA_REQ", 0)
    monkeypatch.setattr(faltantes, "ARQ_CACHE", os.path.join(str(dados["dados"]), "hash_cache_1doc.json"))
    return faltantes, fake1doc.instalar(monkeypatch)


# Despacho com três menções que não são nem pai nem filho conferidos (a do 1Doc fica fora do texto)
DESPACHO_COM_MENCOES = "Origem: Proc. Administrativo 28.000/2026. Ver também o processo nº 30.161/2026."
ANEXO_COM_MENCAO = ('<a class=" pre_visualizar" data-mention="2" href="./?pg=doc/ver&amp;hash='
                    '5476D715A594730A44C82DCD&amp;itd=3&amp;origem=emissao_anexada"><i class="icon-folder-open">'
                    '</i> Proc. Administrativo 26.831/2026 - Abertura de Procedimento Licitatório</a>')


def _com_mencoes(monkeypatch, h):
    monkeypatch.setitem(fake1doc.PROCESSOS[h], "despacho", DESPACHO_COM_MENCOES)
    monkeypatch.setitem(fake1doc.PROCESSOS[h], "anexos", ANEXO_COM_MENCAO)
    monkeypatch.setitem(fake1doc.PROCESSOS[h], "pai", ("28.000/2026", "ZZZZ0000ZZZZ0000ZZZZ"))


def test_faltantes(dados, cred, monkeypatch):
    _com_mencoes(monkeypatch, "DDDD3333EEEE4444FFFF")
    faltantes, fake = _preparar_faltantes(dados, monkeypatch)
    planilha = _planilha(dados["dados"] / "acomp.xlsx", ["31.632/2026"])
    destino = faltantes.executar(planilha, None, cred)
    assert destino and os.path.dirname(destino) == str(dados["saida"])
    linhas = _valores(destino, "Faltantes")
    # P2 está antes da Pesquisa de Mercado e fora da planilha; P1 está na planilha
    assert [l[0] for l in linhas[1:]] == ["31.700/2026"]
    assert linhas[1][2] == "Reforma da Escola Municipal Exemplo"
    # menções do despacho, mesmo sem saber se são pai ou filho; a origem do cabeçalho sai marcada
    assert linhas[0][8:] == ["Menções", "Observação"]
    assert linhas[1][8] == ("26.831/2026, 28.000/2026 (pai; número no texto), "
                            "30.161/2026 (número no texto)")
    assert "hash=5476D715A594730A44C82DCD" in load_workbook(destino)["Faltantes"]["I2"].hyperlink.target
    assert os.path.isfile(faltantes.ARQ_CACHE)
    # período padrão: de 1º/jan do ano mais antigo da planilha até hoje
    assert set(fake.intervalos) == {f"01/01/2026 - {date.today():%d/%m/%Y}"}


def test_faltantes_mencao_so_por_numero(dados, cred, monkeypatch):
    """Número digitado no despacho, sem link nenhum: a célula Menções leva ao primeiro processo
    da lista pelo hash que já se conhece (aqui, o do pai, no cabeçalho). O número sem hash
    conhecido fica no fim."""
    h = "DDDD3333EEEE4444FFFF"
    monkeypatch.setitem(fake1doc.PROCESSOS[h], "despacho",
                        "Ver o processo nº 30.161/2026. Origem: Proc. Administrativo 28.000/2026.")
    monkeypatch.setitem(fake1doc.PROCESSOS[h], "pai", ("28.000/2026", "2800AAAA0000000000EE"))
    faltantes, _fake = _preparar_faltantes(dados, monkeypatch)
    destino = faltantes.executar(_planilha(dados["dados"] / "acomp.xlsx", ["31.632/2026"]), None, cred)
    ws = load_workbook(destino)["Faltantes"]
    assert ws["I2"].value == "28.000/2026 (pai; número no texto), 30.161/2026 (número no texto)"
    assert "hash=2800AAAA0000000000EE" in ws["I2"].hyperlink.target


def test_faltantes_periodo_escolhido(dados, cred, monkeypatch):
    faltantes, fake = _preparar_faltantes(dados, monkeypatch)
    planilha = _planilha(dados["dados"] / "acomp.xlsx", ["31.632/2026"])
    hoje = date.today()
    destino = faltantes.executar(planilha, None, cred, de=hoje - timedelta(days=10),
                                 ate=hoje + timedelta(days=5))       # fim no futuro vira hoje
    assert [l[0] for l in _valores(destino, "Faltantes")[1:]] == ["31.700/2026"]
    assert set(fake.intervalos) == {f"{hoje - timedelta(days=10):%d/%m/%Y} - {hoje:%d/%m/%Y}"}


def test_faltantes_periodo_sem_processos(dados, cred, monkeypatch, capsys):
    """Os dois processos foram emitidos hoje. Com o período terminando ontem
    nenhum entra, mesmo com o servidor (de mentira) ignorando o intervalo: a
    data de emissão lida na listagem confere de novo. Não é erro."""
    faltantes, fake = _preparar_faltantes(dados, monkeypatch)
    planilha = _planilha(dados["dados"] / "acomp.xlsx", ["31.632/2026"])
    ontem = date.today() - timedelta(days=1)
    assert faltantes.executar(planilha, None, cred, de=ontem - timedelta(days=30), ate=ontem) is None
    assert set(fake.intervalos) == {f"{ontem - timedelta(days=30):%d/%m/%Y} - {ontem:%d/%m/%Y}"}
    assert ("GET", "doc/ver") not in fake.pedidos               # nenhum processo aberto
    assert "Nenhum Proc. Administrativo emitido de" in capsys.readouterr().out
    assert os.listdir(str(dados["saida"])) == []


def test_faltantes_todos_ja_na_planilha(dados, cred, monkeypatch, capsys):
    faltantes, _fake = _preparar_faltantes(dados, monkeypatch)
    planilha = _planilha(dados["dados"] / "acomp.xlsx", ["31.632/2026", "31.700/2026"])
    assert faltantes.executar(planilha, None, cred) is None
    assert "já estão na planilha" in capsys.readouterr().out


def test_faltantes_periodo_vazio(dados, cred, monkeypatch):
    """Só a data final, antes do início padrão (1º/jan de 2026, pela planilha)."""
    faltantes, _fake = _preparar_faltantes(dados, monkeypatch)
    planilha = _planilha(dados["dados"] / "acomp.xlsx", ["31.632/2026"])
    with pytest.raises(SystemExit, match="Período vazio"):
        faltantes.executar(planilha, None, cred, ate=date(2025, 12, 31))


def test_verificar_planilha(dados, cred, monkeypatch):
    from ferramentas1doc import verificar_planilha
    _com_mencoes(monkeypatch, "AAAA1111BBBB2222CCCC")
    monkeypatch.setattr(verificar_planilha, "PAUSA_REQ", 0)
    monkeypatch.setattr(verificar_planilha, "ARQ_CACHE",
                        os.path.join(str(dados["dados"]), "hash_cache_1doc.json"))
    fake1doc.instalar(monkeypatch)
    planilha = _planilha(dados["dados"] / "acomp.xlsx", ["31.632/2026", "31.700/2026"])
    destino = verificar_planilha.executar(planilha, "Acompanhamento", cred)
    linhas = _valores(destino)
    # só P1 chegou à Pesquisa de Mercado; colunas novas no fim
    assert [l[0] for l in linhas[1:]] == ["31.632/2026"]
    assert linhas[0][5:] == ["Etapa atual (1Doc)", "Processo pai", "Processo filho", "Menções",
                             "Objeto (abertura)", "Cancelamento citado (conferir)",
                             "Repetição (conferir)", "Observação"]
    assert linhas[1][5] == "Pesquisa de Mercado"
    assert linhas[1][6] == "28.000/2026"
    # menções do despacho, mesmo sem saber se são pai ou filho; a origem do cabeçalho sai marcada
    assert linhas[1][8] == ("26.831/2026, 28.000/2026 (pai; número no texto), "
                            "30.161/2026 (número no texto)")
    assert "hash=5476D715A594730A44C82DCD" in load_workbook(destino).active["I2"].hyperlink.target
    assert linhas[1][9] == "Aquisição de medicamentos para a rede municipal de saúde"
    cache = json.load(open(verificar_planilha.ARQ_CACHE, encoding="utf-8"))
    assert cache["31.632/2026"] == "AAAA1111BBBB2222CCCC"       # localizado por HTTP e guardado


def test_verificar_planilha_mencao_antes_do_link(dados, cred, monkeypatch):
    """O número digitado vem antes do link na página: antes, a célula mostrava o número primeiro
    e abria o processo do link. Agora o link da célula é sempre o do primeiro da lista."""
    from ferramentas1doc import verificar_planilha
    h = "AAAA1111BBBB2222CCCC"
    monkeypatch.setitem(fake1doc.PROCESSOS[h], "despacho",
                        'Ver o processo nº 30.161/2026.</div><div class="texto_original">Segue '
                        '<a href="./?pg=doc/ver&amp;hash=5476D715A594730A44C82DCD">neste link</a>.')
    monkeypatch.setattr(verificar_planilha, "PAUSA_REQ", 0)
    monkeypatch.setattr(verificar_planilha, "ARQ_CACHE",
                        os.path.join(str(dados["dados"]), "hash_cache_1doc.json"))
    fake1doc.instalar(monkeypatch)
    planilha = _planilha(dados["dados"] / "acomp.xlsx", ["31.632/2026"])
    ws = load_workbook(verificar_planilha.executar(planilha, "Acompanhamento", cred)).active
    assert ws["I2"].value == "link 5476D715A5…, 30.161/2026 (número no texto)"
    assert "hash=5476D715A594730A44C82DCD" in ws["I2"].hyperlink.target


# ---- Verificar: processo novo pelo índice das caixas, continuação, repetição e cancelamento ----
FP = "Fase Preparatória de Procedimento Licitatório"
ETAPAS_FP = [("Elaboração de ETP", "Esta aqui 1 dia", True), ("Etapa Final", "", False)]
ETAPAS_PESQUISA = fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"]["etapas"]
ETAPAS_ANTES = fake1doc.PROCESSOS["DDDD3333EEEE4444FFFF"]["etapas"]
ONTEM = datetime.combine(date.today() - timedelta(days=1), time(9))
HOJE_10 = datetime.combine(date.today(), time(10))


def _processo(monkeypatch, h, numero, **k):
    """Processo a mais no fake, achável também pelo número (Localizar)."""
    base = {"numero": numero, "objeto": f"objeto {numero}", "prioridade": "Alta", "etapas": ETAPAS_PESQUISA}
    monkeypatch.setitem(fake1doc.PROCESSOS, h, {**base, **k})
    monkeypatch.setitem(fake1doc.POR_NUMERO, numero.replace(".", ""), h)


def _preparar_verificar(dados, monkeypatch):
    from ferramentas1doc import verificar_planilha
    monkeypatch.setattr(verificar_planilha, "PAUSA_REQ", 0)
    monkeypatch.setattr(verificar_planilha, "ARQ_CACHE",
                        os.path.join(str(dados["dados"]), "hash_cache_1doc.json"))
    return verificar_planilha, fake1doc.instalar(monkeypatch)


def _coluna(ws, titulo, numero):
    col = next(c.column for c in ws[1] if c.value == titulo)
    return ws.cell(_linha_de(ws, numero), col).value


def test_verificar_novo_processo_que_cita_este(dados, cred, monkeypatch):
    """A Abertura criada à parte só cita a Fase Preparatória (sem origem no cabeçalho)."""
    _processo(monkeypatch, "FF00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000BBBB", "39.144/2026", emissao_dt=HOJE_10,
              despacho="Abertura referente ao processo nº 28.133/2026.")
    vp, _ = _preparar_verificar(dados, monkeypatch)
    ws = load_workbook(vp.executar(_planilha(dados["dados"] / "a.xlsx", ["28.133/2026"]), None, cred)).active
    assert _coluna(ws, "Processo filho", "28.133/2026") == "39.144/2026"
    assert "(cita este)" in _coluna(ws, "Observação", "28.133/2026")
    assert os.path.isfile(os.path.join(str(dados["dados"]), "1doc_cache.json"))   # cache da Busca


def test_verificar_citacao_de_processo_antigo_nao_vale(dados, cred, monkeypatch):
    """A Fase Preparatória cita uma Abertura emitida antes dela: é referência, não o novo processo."""
    _processo(monkeypatch, "FF00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=HOJE_10,
              despacho="Usar como modelo o processo nº 31.632/2026.")
    vp, _ = _preparar_verificar(dados, monkeypatch)
    assert vp.executar(_planilha(dados["dados"] / "a.xlsx", ["28.133/2026"]), None, cred) is None


def test_verificar_origem_vale_mais_que_citacao(dados, cred, monkeypatch):
    _processo(monkeypatch, "FF00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM,
              despacho="Segue o processo nº 39.500/2026.")
    _processo(monkeypatch, "AB00000000000000BBBB", "39.144/2026", etapas=ETAPAS_ANTES, emissao_dt=HOJE_10,
              pai=("28.133/2026", "FF00000000000000AAAA"))
    _processo(monkeypatch, "AB00000000000000CCCC", "39.500/2026", emissao_dt=HOJE_10, caixa=None)
    vp, _ = _preparar_verificar(dados, monkeypatch)
    ws = load_workbook(vp.executar(_planilha(dados["dados"] / "a.xlsx", ["28.133/2026"]), None, cred)).active
    assert _coluna(ws, "Processo filho", "28.133/2026") == "39.144/2026"
    assert _coluna(ws, "Etapa atual (1Doc)", "28.133/2026") == "Validação de Requisição"


def test_verificar_indice_falha_continua(dados, cred, monkeypatch, capsys):
    vp, _ = _preparar_verificar(dados, monkeypatch)
    from ferramentas1doc import busca

    def caiu(*a, **k):
        raise requests.ConnectionError("caiu")
    monkeypatch.setattr(busca, "listar", caiu)
    destino = vp.executar(_planilha(dados["dados"] / "a.xlsx", ["31.632/2026"]), None, cred)
    assert destino and "⚠ índice das caixas incompleto" in capsys.readouterr().out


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
    _processo(monkeypatch, "FF00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    _processo(monkeypatch, "FF00000000000000EEEE", "27.000/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000AAAA", "31.800/2026", etapas=ETAPAS_ANTES, emissao_dt=ONTEM,
              pai=("28.133/2026", "FF00000000000000AAAA"),
              despacho="Origem: processo nº 28.133/2026. Ver o processo nº 41.000/2026.")
    _processo(monkeypatch, "AB00000000000000DDDD", "41.000/2026", emissao_dt=HOJE_10,
              pai=("27.000/2026", "FF00000000000000EEEE"))
    vp, _ = _preparar_verificar(dados, monkeypatch)
    assert vp.executar(_planilha(dados["dados"] / "a.xlsx", ["31.800/2026"]), None, cred) is None


def test_verificar_novo_processo_que_continuou_em_outra_abertura(dados, cred, monkeypatch):
    """A Abertura emitida da Fase Preparatória foi substituída por outra: a linha da Fase
    Preparatória segue a última."""
    _processo(monkeypatch, "FF00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000BBBB", "39.144/2026", etapas=ETAPAS_ANTES, emissao_dt=ONTEM,
              pai=("28.133/2026", "FF00000000000000AAAA"))
    _processo(monkeypatch, "AB00000000000000DDDD", "41.000/2026", emissao_dt=HOJE_10,
              despacho="Substitui o processo nº 39.144/2026.")
    vp, _ = _preparar_verificar(dados, monkeypatch)
    ws = load_workbook(vp.executar(_planilha(dados["dados"] / "a.xlsx", ["28.133/2026"]), None, cred)).active
    assert _coluna(ws, "Processo filho", "28.133/2026") == "39.144/2026 → 41.000/2026"
    assert _coluna(ws, "Etapa atual (1Doc)", "28.133/2026") == "Pesquisa de Mercado"
    assert "41.000/2026 continua 39.144/2026 (cita este)" in _coluna(ws, "Observação", "28.133/2026")


def test_verificar_possivel_duplicidade(dados, cred, monkeypatch):
    _processo(monkeypatch, "FF00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    for h, n in (("AB00000000000000AAAA", "31.800/2026"), ("AB00000000000000DDDD", "41.000/2026")):
        _processo(monkeypatch, h, n, emissao_dt=HOJE_10, pai=("28.133/2026", "FF00000000000000AAAA"))
    vp, _ = _preparar_verificar(dados, monkeypatch)
    ws = load_workbook(vp.executar(_planilha(dados["dados"] / "a.xlsx", ["31.800/2026"]), None, cred)).active
    assert _coluna(ws, "Repetição (conferir)", "31.800/2026") == \
        "possível duplicidade: 41.000/2026 também é Abertura de 28.133/2026"


def test_verificar_repeticao_e_sem_repetir(dados, cred, monkeypatch, capsys):
    _processo(monkeypatch, "FF00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000BBBB", "39.144/2026", emissao_dt=HOJE_10,
              pai=("28.133/2026", "FF00000000000000AAAA"))
    vp, _ = _preparar_verificar(dados, monkeypatch)
    planilha = _planilha(dados["dados"] / "a.xlsx", ["28.133/2026", "39.144/2026", "39.144/2026"])
    linhas = _valores(vp.executar(planilha, None, cred))
    rep = {(l[0], i): l[11] for i, l in enumerate(linhas[1:], 2)}
    assert rep[("28.133/2026", 2)] == "processo seguinte 39.144/2026 na linha 3, 4"
    assert rep[("39.144/2026", 3)] == "mesmo número na linha 4; processo anterior 28.133/2026 na linha 2"
    capsys.readouterr()
    linhas = _valores(vp.executar(planilha, None, cred, sem_repetir=True))
    assert [l[0] for l in linhas[1:]] == ["39.144/2026"]
    saida = capsys.readouterr().out
    assert "Tirados da planilha" in saida and "28.133/2026 (linha 2)" in saida and "39.144/2026 (linha 4)" in saida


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


def test_verificar_sem_repetir_nao_tira_quando_o_seguinte_fica_fora(dados, cred, monkeypatch):
    """A Fase Preparatória entra pelo processo novo (ainda antes da Pesquisa de Mercado); a linha
    do processo novo não entra. Não repetir não pode tirar as duas: a demanda sumiria."""
    _processo(monkeypatch, "FF00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000BBBB", "39.144/2026", etapas=ETAPAS_ANTES, emissao_dt=HOJE_10,
              pai=("28.133/2026", "FF00000000000000AAAA"))
    vp, _ = _preparar_verificar(dados, monkeypatch)
    planilha = _planilha(dados["dados"] / "a.xlsx", ["28.133/2026", "39.144/2026"])
    linhas = _valores(vp.executar(planilha, None, cred, sem_repetir=True))
    assert [l[0] for l in linhas[1:]] == ["28.133/2026"]
    assert linhas[1][11] is None


def test_verificar_repeticao_cita_as_linhas_da_planilha_gerada(dados, cred, monkeypatch):
    """A linha que não chegou sai da planilha gerada: as linhas citadas são as da planilha gerada."""
    _processo(monkeypatch, "FF00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000BBBB", "39.144/2026", emissao_dt=HOJE_10,
              pai=("28.133/2026", "FF00000000000000AAAA"))
    vp, _ = _preparar_verificar(dados, monkeypatch)
    planilha = _planilha(dados["dados"] / "a.xlsx", ["31.700/2026", "28.133/2026", "39.144/2026"])
    linhas = _valores(vp.executar(planilha, None, cred))
    assert [(l[0], l[11]) for l in linhas[1:]] == [
        ("28.133/2026", "processo seguinte 39.144/2026 na linha 3"),
        ("39.144/2026", "processo anterior 28.133/2026 na linha 2")]


def test_verificar_continuacao_antes_da_pesquisa_nao_entra(dados, cred, monkeypatch):
    """Abertura antes da Pesquisa de Mercado que continuou em outra também antes: fica fora,
    como ficaria sem a continuação."""
    _processo(monkeypatch, "AB00000000000000AAAA", "31.800/2026", etapas=ETAPAS_ANTES, emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000DDDD", "41.000/2026", etapas=ETAPAS_ANTES, emissao_dt=HOJE_10,
              despacho="Substitui o processo nº 31.800/2026.")
    vp, _ = _preparar_verificar(dados, monkeypatch)
    assert vp.executar(_planilha(dados["dados"] / "a.xlsx", ["31.800/2026"]), None, cred) is None


def test_verificar_abertura_que_chegou_e_continuou_antes_fica_na_planilha(dados, cred, monkeypatch):
    """A Abertura que já chegou à Pesquisa de Mercado e continuou numa ainda antes: a linha não some,
    a etapa é a da continuação e a Observação traz a própria."""
    _processo(monkeypatch, "AB00000000000000AAAA", "31.800/2026", emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000DDDD", "41.000/2026", etapas=ETAPAS_ANTES, emissao_dt=HOJE_10,
              despacho="Substitui o processo nº 31.800/2026.")
    vp, _ = _preparar_verificar(dados, monkeypatch)
    ws = load_workbook(vp.executar(_planilha(dados["dados"] / "a.xlsx", ["31.800/2026"]), None, cred)).active
    assert _coluna(ws, "Etapa atual (1Doc)", "31.800/2026") == "Validação de Requisição"
    assert "etapa própria: Pesquisa de Mercado" in _coluna(ws, "Observação", "31.800/2026")


def test_verificar_continuacao_nao_abre_memorando_nem_a_origem(dados, cred, monkeypatch):
    """Na procura da continuação, a menção a memorando (ou ofício, parecer…) e a menção à própria
    origem não são candidatas: a página delas não é baixada."""
    memorando = "ABCDEF0123456789ABCD"
    _processo(monkeypatch, "FF00000000000000AAAA", "28.133/2026", assunto=FP, etapas=ETAPAS_FP, emissao_dt=ONTEM)
    _processo(monkeypatch, "AB00000000000000AAAA", "31.800/2026", emissao_dt=ONTEM,
              pai=("28.133/2026", "FF00000000000000AAAA"),
              despacho='Ver <a class="mention label mention_2" data-mention="2" '
                       'href="./?pg=doc/ver&amp;hash=FF00000000000000AAAA&amp;origem=mention">'
                       'Proc. Administrativo 28.133/2026 - Fase</a> e <a class="mention label mention_2" '
                       f'data-mention="2" href="./?pg=doc/ver&amp;hash={memorando}&amp;origem=mention">'
                       'Memorando 12/2026 - Pedido</a>.')
    vp, _ = _preparar_verificar(dados, monkeypatch)
    from ferramentas1doc import busca
    def sem_rede(*a, **k):
        raise requests.ConnectionError("sem rede")
    monkeypatch.setattr(busca, "listar", sem_rede)          # índice vazio: nada é pré-conferido
    baixados, baixar = [], vp.baixar
    def contar(sessao, url, *a, **k):
        baixados.append(url)
        return baixar(sessao, url, *a, **k)
    monkeypatch.setattr(vp, "baixar", contar)
    assert vp.executar(_planilha(dados["dados"] / "a.xlsx", ["31.800/2026"]), None, cred)
    assert not [u for u in baixados if memorando in u or "FF00000000000000AAAA" in u]


def test_planilha_inexistente(dados, cred):
    from ferramentas1doc import faltantes
    with pytest.raises(SystemExit, match="não encontrado"):
        faltantes.executar(os.path.join(str(dados["dados"]), "nao_existe.xlsx"), None, cred)


def _linha_de(ws, numero):
    return next(c.row for c in ws["A"] if c.value == numero)


def test_busca_link_do_processo_de_origem(dados, cred, monkeypatch):
    from ferramentas1doc import busca, busca_argv
    monkeypatch.setitem(fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"], "pai",
                        ("28.133/2026", "EE83F4FF471135384C9D6F40"))
    fake1doc.instalar(monkeypatch)
    argv = busca_argv.montar_argv({"caixas": ["entrada"]}, pasta_saida=str(dados["saida"]))
    res = busca.main(argv + ["--pausa", "0"], cred=cred)
    ws = load_workbook(res["arquivo"])["Resultado"]
    lin = _linha_de(ws, "31.632/2026")
    assert "hash=EE83F4FF471135384C9D6F40" in _link(ws, "Processo de origem", lin).target
    assert _link(ws, "Processo de origem", _linha_de(ws, "31.700/2026")) is None


def test_busca_origem_cache_antigo_sem_hash(dados, cred, monkeypatch):
    """Detalhe gravado antes do pai_hash: link pelo número só se o pai foi aberto na busca."""
    from ferramentas1doc import busca, busca_argv
    # 31.632 tem como pai o 31.700, que está na mesma caixa; 31.700 tem um pai fora da busca
    monkeypatch.setitem(fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"], "pai", ("31.700/2026", "DDDD3333EEEE4444FFFF"))
    monkeypatch.setitem(fake1doc.PROCESSOS["DDDD3333EEEE4444FFFF"], "pai", ("28.133/2026", "EE83F4FF471135384C9D6F40"))
    # o 31.700 confirma: emitiu o 31.632 a partir dele
    monkeypatch.setitem(fake1doc.PROCESSOS["DDDD3333EEEE4444FFFF"], "emissoes", [
        ("Proc. Administrativo", "31.632/2026", "AAAA1111BBBB2222CCCC", datetime.now() - timedelta(days=2))])
    fake1doc.instalar(monkeypatch)
    argv = busca_argv.montar_argv({"caixas": ["entrada"]}, pasta_saida=str(dados["saida"]))
    busca.main(argv + ["--pausa", "0"], cred=cred)
    arq = os.path.join(str(dados["dados"]), "1doc_cache.json")
    with open(arq, encoding="utf-8") as f:
        cache = json.load(f)
    for det in cache["det"].values():
        det.pop("pai_hash", None)
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(cache, f)
    fake1doc.instalar(monkeypatch, logado=False)
    saida = os.path.join(str(dados["saida"]), "cache_antigo.xlsx")
    res = busca.main(["--offline", "--saida", saida])
    assert res["falhas"] == []
    ws = load_workbook(saida)["Resultado"]
    assert "hash=DDDD3333EEEE4444FFFF" in _link(ws, "Processo de origem", _linha_de(ws, "31.632/2026")).target
    assert _link(ws, "Processo de origem", _linha_de(ws, "31.700/2026")) is None


def test_busca_cache_antigo_numero_sem_confirmacao_sem_link(dados, cred, monkeypatch):
    """Sem hash, o número sozinho pode ser de outro documento (memorando e processo têm numeração
    própria): só vale o processo com aquele número que confirma o vínculo do outro lado."""
    from ferramentas1doc import busca, busca_argv
    # 31.632 diz vir do 31.700 e ter emitido um "31.700" sem link; o processo 31.700 não confirma nada
    monkeypatch.setitem(fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"], "pai", ("31.700/2026", "DDDD3333EEEE4444FFFF"))
    monkeypatch.setitem(fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"], "emissoes", [
        ("Memorando", "31.700/2026", "", datetime.now() - timedelta(days=2))])
    fake1doc.instalar(monkeypatch)
    argv = busca_argv.montar_argv({"caixas": ["entrada"]}, pasta_saida=str(dados["saida"]))
    busca.main(argv + ["--pausa", "0"], cred=cred)
    arq = os.path.join(str(dados["dados"]), "1doc_cache.json")
    with open(arq, encoding="utf-8") as f:
        cache = json.load(f)
    for det in cache["det"].values():
        det.pop("pai_hash", None)
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(cache, f)
    fake1doc.instalar(monkeypatch, logado=False)
    saida = os.path.join(str(dados["saida"]), "sem_confirmacao.xlsx")
    busca.main(["--offline", "--saida", saida])
    ws = load_workbook(saida)["Resultado"]
    lin = _linha_de(ws, "31.632/2026")
    assert ws.cell(row=lin, column=next(c.column for c in ws[1] if c.value == "Processos derivados")).value \
        == "31.700/2026"
    assert _link(ws, "Processo de origem", lin) is None
    assert _link(ws, "Processos derivados", lin) is None


def test_busca_sem_repetir_origem(dados, cred, monkeypatch):
    """O processo que aparece como 'Processo de origem' de outra linha (a fase anterior) sai do resultado."""
    from ferramentas1doc import busca, busca_argv
    # 31.632 tem como pai o 31.700, que está na mesma caixa; o pai do 31.700 não está na busca
    monkeypatch.setitem(fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"], "pai", ("31.700/2026", "DDDD3333EEEE4444FFFF"))
    monkeypatch.setitem(fake1doc.PROCESSOS["DDDD3333EEEE4444FFFF"], "pai", ("28.133/2026", "EE83F4FF471135384C9D6F40"))
    fake1doc.instalar(monkeypatch)
    argv = busca_argv.montar_argv({"caixas": ["entrada"]}, pasta_saida=str(dados["saida"]))
    todos = busca.main(argv + ["--pausa", "0", "--sem-xlsx"], cred=cred)
    assert {"31.632/2026", "31.700/2026"} <= {r["numero"] for r in todos["regs"]}
    assert dict(todos["params"])["Sem repetir origem"] == "(desligado)"

    argv = busca_argv.montar_argv({"caixas": ["entrada"], "sem_repetir_origem": True},
                                  pasta_saida=str(dados["saida"]))
    assert "--sem-repetir-origem" in argv
    res = busca.main(argv + ["--pausa", "0"], cred=cred)
    numeros = [r["numero"] for r in res["regs"]]
    assert "31.632/2026" in numeros and "31.700/2026" not in numeros
    assert len(numeros) == len(todos["regs"]) - 1
    params = dict(res["params"])
    assert "31.700/2026 (origem de 31.632/2026)" in params["Sem repetir origem"]
    assert "omitidos por já serem origem 1" in params["Contagens"]


def test_busca_sem_repetir_origem_filho_fora_do_resultado(dados, cred, monkeypatch):
    """O processo seguinte já passou da etapa de 'Ainda não chegou a' e fica fora do resultado:
    o de origem sai mesmo assim (ele já saiu da fase anterior)."""
    from ferramentas1doc import busca
    # 31.632 (em Pesquisa de Mercado) veio do 31.700 (em Validação de Requisição)
    monkeypatch.setitem(fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"], "pai", ("31.700/2026", "DDDD3333EEEE4444FFFF"))
    fake1doc.instalar(monkeypatch)
    base = ["--caixas", "entrada", "--antes-de", "Pesquisa de Mercado", "--pausa", "0", "--sem-xlsx"]
    sem_opcao = busca.main(base, cred=cred)
    assert [r["numero"] for r in sem_opcao["regs"]] == ["31.700/2026"]
    res = busca.main(base + ["--sem-repetir-origem"], cred=cred)
    assert res["regs"] == []
    assert "31.700/2026 (origem de 31.632/2026)" in dict(res["params"])["Sem repetir origem"]
    # no --offline, o processo seguinte vem do cache
    fake1doc.instalar(monkeypatch, logado=False)
    assert busca.main(["--offline", "--antes-de", "Pesquisa de Mercado", "--sem-xlsx",
                       "--sem-repetir-origem"])["regs"] == []


def test_sem_repetir_origem_em_cadeia():
    from ferramentas1doc import busca
    regs = [{"numero": "100/2026", "pai": ""}, {"numero": "200/2026", "pai": "100/2026"},
            {"numero": "300/2026", "pai": "200/2026"}, {"numero": "400/2026", "pai": "9.999/2025"}]
    ficam, omitidos = busca.sem_repetir_origem(regs)
    assert [r["numero"] for r in ficam] == ["300/2026", "400/2026"]
    assert omitidos == ["100/2026 (origem de 200/2026)", "200/2026 (origem de 300/2026)"]


def test_sem_repetir_origem_usa_os_processos_fora_do_resultado():
    from ferramentas1doc import busca
    uni = busca.Universo([
        {"numero": "100/2026", "pai": "", "tipo_doc": "Proc. Administrativo"},
        {"numero": "200/2026", "pai": "100/2026", "tipo_doc": "Proc. Administrativo"},   # fora do resultado
        {"numero": "5/2026", "pai": "300/2026", "tipo_doc": "Memorando"},                # não é processo
    ])
    regs = [{"numero": "100/2026", "pai": ""}, {"numero": "300/2026", "pai": ""}]
    ficam, omitidos = busca.sem_repetir_origem(regs, uni)
    assert [r["numero"] for r in ficam] == ["300/2026"]
    assert omitidos == ["100/2026 (origem de 200/2026)"]


def test_busca_cancelamento(dados, cred, monkeypatch):
    """Último despacho cita cancelamento: coluna para conferir; --sem-cancelados tira o processo;
    o processo seguinte cancelado não faz o de origem sair em --sem-repetir-origem."""
    from ferramentas1doc import busca, busca_argv
    monkeypatch.setitem(fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"], "pai", ("31.700/2026", "DDDD3333EEEE4444FFFF"))
    monkeypatch.setitem(fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"], "despacho",
                        "A demanda foi cancelada pela secretaria.")
    fake1doc.instalar(monkeypatch)
    argv = busca_argv.montar_argv({"caixas": ["entrada"]}, pasta_saida=str(dados["saida"]))
    res = busca.main(argv + ["--pausa", "0"], cred=cred)
    ws = load_workbook(res["arquivo"])["Resultado"]
    col = next(c.column_letter for c in ws[1] if c.value == "Cancelamento citado (conferir)")
    assert "cancelada" in ws[f"{col}{_linha_de(ws, '31.632/2026')}"].value
    assert ws[f"{col}{_linha_de(ws, '31.700/2026')}"].value in (None, "")

    form = {"caixas": ["entrada"], "sem_cancelados": True, "sem_repetir_origem": True}
    argv = busca_argv.montar_argv(form, pasta_saida=str(dados["saida"]))
    assert "--sem-cancelados" in argv and busca_argv.validar(argv) is None
    res = busca.main(argv + ["--pausa", "0", "--sem-xlsx"], cred=cred)
    # 31.632 sai por estar cancelado; 31.700 fica: o processo seguinte dele foi cancelado
    assert [r["numero"] for r in res["regs"]] == ["31.700/2026"]
    assert "nenhum" in dict(res["params"])["Sem repetir origem"]


def test_busca_cache_sem_leitura_do_cancelamento(dados, cred, monkeypatch):
    """Detalhe gravado antes da leitura do cancelamento: online é reaberto; no --offline, com
    --sem-cancelados, vira lacuna declarada."""
    from ferramentas1doc import busca
    monkeypatch.setitem(fake1doc.PROCESSOS["AAAA1111BBBB2222CCCC"], "despacho", "Processo cancelado.")
    fake1doc.instalar(monkeypatch)
    base = ["--caixas", "entrada", "--pausa", "0", "--sem-xlsx"]
    busca.main(base, cred=cred)
    arq = os.path.join(str(dados["dados"]), "1doc_cache.json")
    with open(arq, encoding="utf-8") as f:
        cache = json.load(f)
    for det in cache["det"].values():
        det.pop("cancelamento", None)
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(cache, f)
    fake1doc.instalar(monkeypatch, logado=False)
    res = busca.main(["--offline", "--sem-xlsx", "--sem-cancelados"])
    assert res["regs"] == [] and {f["motivo"] for f in res["falhas"]} == {
        "cache sem a leitura do cancelamento (modo offline)"}
    velho = busca.main(["--offline", "--sem-xlsx"])["regs"]
    assert len(velho) == 2 and all("cancelamento não conferido" in "; ".join(r["_obs"]) for r in velho)
    fake1doc.instalar(monkeypatch)
    res = busca.main(base + ["--sem-cancelados"], cred=cred)
    assert [r["numero"] for r in res["regs"]] == ["31.700/2026"]
