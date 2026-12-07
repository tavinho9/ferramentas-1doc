"""A janela de verdade, rodando uma ferramenta contra o 1Doc de mentira."""

import os
import sys
import time
from datetime import date, timedelta

import pytest

tk = pytest.importorskip("tkinter")
ttk = pytest.importorskip("tkinter.ttk")

import fake1doc  # noqa: E402


@pytest.fixture(scope="module")
def _janela_unica():
    """Uma janela só para todos os testes. No Windows, criar um segundo Tk no
    mesmo processo depois de fechar o primeiro às vezes quebra o Tcl
    ("invalid command name tcl_findLibrary"). O programa nunca faz isso: ele
    abre uma única janela por execução."""
    if os.name != "nt" and not os.environ.get("DISPLAY"):
        pytest.skip("sem tela para o Tk (no Linux, rode com xvfb-run)")
    from ferramentas1doc.gui import janela as mod
    from ferramentas1doc.gui.log import SaidaFila
    j = mod.Janela(SaidaFila())
    yield j
    j.destroy()


@pytest.fixture
def janela(_janela_unica, dados, cred, monkeypatch):
    from ferramentas1doc import processos_do_dia, sessao
    from ferramentas1doc.gui import janela as mod

    def obter_sessao(ao_esperar=None, **kw):
        ao_esperar(True)                    # como se o navegador tivesse aberto
        ao_esperar(False)
        sessao.salvar(cred)                 # como o obter_sessao real faz
        return cred
    monkeypatch.setattr(sessao, "obter_sessao", obter_sessao)
    monkeypatch.setattr(processos_do_dia, "PAUSA_REQ", 0)
    fake1doc.instalar(monkeypatch)
    avisos = []
    monkeypatch.setattr(mod.messagebox, "showwarning", lambda *a, **k: avisos.append(a))
    j = _janela_unica
    j.avisos = avisos
    j.ultimo_arquivo = None
    return j


def _esperar_fim(j, limite=30):
    fim = time.monotonic() + limite
    while j.executando is not None and time.monotonic() < fim:
        j.update()
        time.sleep(0.05)
    j.update()
    for _ in range(3):                      # deixa a fila de mensagens esvaziar
        time.sleep(0.12)
        j.update()


def test_executar_processos_do_dia_pela_janela(janela, dados, monkeypatch):
    # no programa, app.py faz isto; aqui, na fase de execução do teste (o
    # pytest reinstala a própria captura de saída entre a preparação e o teste)
    monkeypatch.setattr(sys, "stdout", janela.saida)
    aba = janela.abas[0]
    aba.dia.set("hoje")
    janela._executar(aba)
    assert str(aba.btn_executar["state"]) == "disabled"      # bloqueado enquanto roda
    _esperar_fim(janela)
    texto = janela.texto.get("1.0", "end")
    assert janela.lbl_estado.cget("text") == "Concluído.", texto
    assert "Processos exportados: 1" in texto
    assert janela.ultimo_arquivo == os.path.join(str(dados["saida"]),
                                                 f"processos novos {date.today():%d.%m}.xlsx")
    assert str(janela.btn_abrir["state"]) == "normal"
    assert str(aba.btn_executar["state"]) == "normal"
    assert "Conectado" in janela.lbl_sessao.cget("text")
    logs = os.listdir(os.path.join(str(dados["dados"]), "logs"))
    assert len(logs) == 1 and "Processos exportados: 1" in open(
        os.path.join(str(dados["dados"]), "logs", logs[0]), encoding="utf-8").read()


def test_data_invalida_avisa_sem_executar(janela):
    aba = janela.abas[0]
    aba.dia.set("31/02/2026")
    janela._executar(aba)
    assert janela.executando is None
    assert janela.avisos and "Data não reconhecida" in janela.avisos[0][1]


def test_busca_mostra_instrucao_de_datas(janela):
    from ferramentas1doc import busca_argv
    aba = janela.abas[1]
    assert aba.dica_datas.cget("text") == busca_argv.DICA_DATAS
    assert aba.dica_datas.winfo_manager() == "grid"
    assert aba.dica_datas.master.cget("text") == "Datas e mudanças de etapa"     # junto dos campos


def test_busca_campos_de_etapa_com_lista(janela, dados):
    import json
    from ferramentas1doc import busca_argv
    with open(dados["dados"] / "1doc_cache.json", "w", encoding="utf-8") as f:
        json.dump({"versao": "1.1", "det": {"3|1/2026": {"etapas_quadro": ["Elaboração do ETP", "Etapa Final"]}}},
                  f)
    aba = janela.abas[1]
    assert set(aba.combos_etapa) == set(busca_argv.CAMPOS_ETAPA)
    for chave, cb in aba.combos_etapa.items():
        assert isinstance(cb, ttk.Combobox) and str(cb["state"]) != "readonly"   # aceita digitar
        assert str(cb.cget("textvariable")) == str(aba.v[chave])

    def escolher(cb, nome):                 # como o Tk faz: abre a lista, troca o valor, avisa
        cb.tk.call(cb.cget("postcommand"))
        assert nome in cb["values"]
        cb.set(nome)
        cb.event_generate("<<ComboboxSelected>>")

    cb = aba.combos_etapa["etapa"]
    escolher(cb, "Pesquisa de Mercado")
    assert aba.v["etapa"].get() == "Pesquisa de Mercado"
    cb.set("Pesquisa de Mercado; ")
    escolher(cb, "Elaboração do ETP")        # etapa vinda do cache
    assert aba.v["etapa"].get() == "Pesquisa de Mercado; Elaboração do ETP"
    escolher(aba.combos_etapa["antes_de"], "Pesquisa de Mercado")
    form = aba.formulario()
    assert form["etapa"] == "Pesquisa de Mercado; Elaboração do ETP"
    assert form["antes_de"] == "Pesquisa de Mercado"
    for c in aba.combos_etapa.values():
        c.set("")


def test_busca_novo_processo_no_formulario(janela):
    from ferramentas1doc import busca_argv
    aba = janela.abas[1]
    assert [str(v) for v in aba.combo_novo["values"]] == ["", "Sim", "Não"]
    assert str(aba.combo_novo["state"]) == "readonly"
    assert aba.combo_novo.master.cget("text") == "Datas e mudanças de etapa"
    assert {"novo_processo_de", "novo_processo_ate"} <= set(aba.botoes_data)        # com calendário
    aba.caixas["entrada"].set(True)
    try:
        aba.v["novo_processo"].set("Sim")
        aba.v["novo_processo_de"].set("01/11/2026")
        argv = busca_argv.montar_argv(aba.formulario())
        assert "--novo-processo" in argv and argv[argv.index("--novo-processo-de") + 1] == "01/11/2026"
        aba.v["novo_processo"].set("Não")
        janela._executar(aba)
        assert janela.executando is None and "não combina" in janela.avisos[0][1]
    finally:
        for chave in ("novo_processo", "novo_processo_de"):
            aba.v[chave].set("")


def test_busca_sem_repetir_origem_no_formulario(janela):
    from ferramentas1doc import busca_argv
    aba = janela.abas[1]
    aba.caixas["entrada"].set(True)
    try:
        assert "--sem-repetir-origem" not in busca_argv.montar_argv(aba.formulario())
        aba.v["sem_repetir_origem"].set(True)
        argv = busca_argv.montar_argv(aba.formulario())
        assert "--sem-repetir-origem" in argv and busca_argv.validar(argv) is None
        aba.v["sem_cancelados"].set(True)
        assert "--sem-cancelados" in busca_argv.montar_argv(aba.formulario())
    finally:
        aba.v["sem_repetir_origem"].set(False)
        aba.v["sem_cancelados"].set(False)


def test_busca_com_formulario_invalido(janela):
    aba = janela.abas[1]
    for v in aba.caixas.values():
        v.set(False)
    janela._executar(aba)
    assert janela.executando is None and "caixa" in janela.avisos[0][1]


def test_faltantes_periodo_invalido_avisa_sem_executar(janela):
    aba = janela.abas[2]
    aba.de.set("31/02/2026")
    assert "não reconhecida" in aba.leitura.cget("text")          # aviso ao digitar
    janela._executar(aba)
    assert janela.executando is None
    assert janela.avisos and "Data inicial não reconhecida" in janela.avisos[0][1]


def test_faltantes_periodo_vai_para_a_execucao_e_fica_salvo(janela, dados, cred, monkeypatch):
    from openpyxl import Workbook
    from ferramentas1doc import config, faltantes
    planilha = str(dados["dados"] / "acomp.xlsx")
    Workbook().save(planilha)
    chamadas = []
    monkeypatch.setattr(faltantes, "executar", lambda *a, **k: chamadas.append((a, k)))
    aba = janela.abas[2]
    aba.planilha.set(planilha)
    aba.de.set("-30")
    aba.ate.set("ontem")
    hoje = date.today()
    assert aba.leitura.cget("text") == (f"→ de {hoje - timedelta(days=30):%d/%m/%Y} "
                                        f"até {hoje - timedelta(days=1):%d/%m/%Y}")
    _titulo, funcao, precisa_sessao = aba.tarefa()
    funcao(cred)
    assert precisa_sessao and chamadas[0][1] == {"de": hoje - timedelta(days=30), "ate": hoje - timedelta(days=1)}
    cfg = config.carregar()
    assert (cfg["faltantes_de"], cfg["faltantes_ate"]) == ("-30", "ontem")      # como digitado

    aba.de.set("")                                                  # vazio = padrão
    aba.ate.set("")
    assert aba.leitura.cget("text").startswith("→ de 1º/jan do ano mais antigo da planilha até hoje")
    aba.tarefa()[1](cred)
    assert chamadas[1][1] == {"de": None, "ate": None}


def _processar(j, vezes=6):
    for _ in range(vezes):
        j.update()
        time.sleep(0.05)


def _rodar_roda(widget, para_baixo=True):
    widget.event_generate("<MouseWheel>", delta=-120 if para_baixo else 120)


def test_area_rolavel_mostra_barras_so_quando_falta_espaco(janela):
    from ferramentas1doc.gui.rolagem import AreaRolavel
    t = tk.Toplevel(janela)
    try:
        area = AreaRolavel(t)
        area.pack(fill="both", expand=True)
        conteudo = tk.Frame(area.canvas, width=600, height=400)
        lista = ttk.Combobox(conteudo, values=("A", "B", "C"))
        lista.place(x=10, y=10)
        lista.set("A")
        area.colocar(conteudo)
        avisos = []
        area.bind("<<RolagemMudou>>", lambda _e: avisos.append(1))
        t.update_idletasks()
        area.medir()
        for geometria, vertical, horizontal in (("300x200", True, True), ("800x250", True, False),
                                                ("350x600", False, True), ("800x600", False, False)):
            t.geometry(geometria)
            _processar(janela, 8)
            assert (area.rolando(), area.rolando_h()) == (vertical, horizontal), geometria
        assert avisos                                        # a janela é avisada quando as barras mudam
        t.geometry("300x200")
        _processar(janela, 8)
        _rodar_roda(lista)
        _processar(janela)
        assert area.canvas.yview()[0] > 0                    # a roda rola a área...
        assert lista.get() == "A"                            # ...e não troca o valor da lista
    finally:
        t.destroy()
        _processar(janela)


def test_janela_pequena_rola_a_aba_e_mostra_o_executar(janela):
    """No tamanho mínimo, a aba Busca não cabia: as Mensagens sumiam e a aba
    era cortada embaixo, levando o Executar."""
    j = janela
    j.notebook.select(1)
    area, aba = j.areas[1], j.abas[1]
    try:
        j.geometry("960x700")
        _processar(j, 12)
        assert area.rolando()
        btn = aba.btn_executar
        assert btn.winfo_ismapped()
        assert btn.winfo_rooty() + btn.winfo_height() <= j.winfo_rooty() + j.winfo_height()
        assert j.texto.winfo_ismapped() and j.texto.winfo_height() > 40     # Mensagens continuam lá
        cb = aba.combos_etapa["etapa"]
        cb["values"] = ("Pesquisa de Mercado", "Etapa Final")
        cb.set("Pesquisa de Mercado")
        _rodar_roda(cb)
        _processar(j)
        assert area.canvas.yview()[0] > 0 and cb.get() == "Pesquisa de Mercado"
        cb.set("")
    finally:
        j.geometry("1100x920")
        _processar(j, 12)
        j.notebook.select(0)
        _processar(j)
    if j.painel.winfo_height() - j.winfo_pixels("1.2i") >= j.notebook.winfo_reqheight():   # coube de novo
        assert not area.rolando() and area.canvas.yview()[0] == 0
        assert j.painel.sashpos(0) == j.notebook.winfo_reqheight()


def test_calendario_semanas_e_leitura():
    from ferramentas1doc.gui import calendario as cal
    sem = cal.semanas(2026, 11)                        # novembro de 2026 começa num domingo
    assert len(sem) == 6 and all(len(s_) == 7 for s_ in sem)
    assert sem[0][0] == date(2026, 11, 1) and all(d.weekday() == 6 for d in (s_[0] for s_ in sem))
    assert date(2026, 11, 30) in sem[4]
    sem = cal.semanas(2026, 8)                         # agosto: começa no sábado, ocupa as 6 semanas
    assert sem[0][0] == date(2026, 7, 26) and sem[5][-1] == date(2026, 9, 5)
    hoje = date(2026, 11, 6)
    for txt, esperado in (("05/11/2026", date(2026, 11, 5)), ("5/11/26", date(2026, 11, 5)),
                          ("2026-11-05", date(2026, 11, 5)), ("hoje", hoje), ("ontem", date(2026, 11, 5)),
                          ("-7", date(2026, 10, 30)), ("", None), ("31/02/2026", None), ("xyz", None)):
        assert cal.ler_data_qualquer(txt, hoje) == esperado, txt
    assert cal.anos_da_decada(2025) == list(range(2019, 2031))     # a década, com um ano de cada vizinha
    assert cal.anos_da_decada(2030)[1] == 2030 and cal.MESES_CURTOS[2] == "mar"


def _abrir_calendario(j, botao):
    from ferramentas1doc.gui.calendario import Calendario
    botao.invoke()
    _processar(j, 8)
    c = Calendario.aberto
    assert c is not None and c.winfo_viewable()
    return c


def _celula(c, dia):
    return c.celulas[c.dias.index(dia)]


def test_calendario_escolhe_o_dia_no_campo(janela):
    from ferramentas1doc.gui.calendario import Calendario
    j = janela
    j.notebook.select(1)
    aba = j.abas[1]
    assert set(aba.botoes_data) == {"emissao_de", "emissao_ate", "mudanca_de", "mudanca_ate", "entrada_de",
                                    "entrada_ate", "novo_processo_de", "novo_processo_ate"}
    var = aba.v["emissao_de"]
    try:
        var.set("05/03/2025")
        c = _abrir_calendario(j, aba.botoes_data["emissao_de"])
        assert (c.ano, c.mes) == (2025, 3) and c.titulo.cget("text") == "março de 2025 ▾"
        assert j.grab_current() is c                    # clique fora dele cai nele (e o fecha)
        c.btn_seguinte.invoke()
        c.btn_seguinte.invoke()
        assert c.titulo.cget("text") == "maio de 2025 ▾"
        _celula(c, date(2025, 5, 20)).event_generate("<Button-1>")
        _processar(j)
        assert var.get() == "20/05/2025" and Calendario.aberto is None and j.grab_current() is None

        c = _abrir_calendario(j, aba.botoes_data["emissao_de"])
        assert c.escolhida == date(2025, 5, 20)
        c.event_generate("<Escape>")                    # Esc fecha sem mudar
        _processar(j)
        assert var.get() == "20/05/2025" and Calendario.aberto is None

        c = _abrir_calendario(j, aba.botoes_data["emissao_de"])
        c.event_generate("<ButtonPress-1>", x=-50, y=-50, rootx=c.winfo_rootx() - 50,
                         rooty=c.winfo_rooty() - 50)    # clique fora fecha sem mudar
        _processar(j)
        assert var.get() == "20/05/2025" and Calendario.aberto is None

        c = _abrir_calendario(j, aba.botoes_data["emissao_de"])
        c.btn_limpar.invoke()
        _processar(j)
        assert var.get() == "" and Calendario.aberto is None
    finally:
        Calendario.fechar_aberto()
        var.set("")
        j.notebook.select(0)
        _processar(j)
    assert _principal_livre(j)


def _casa(c, chave):
    """A casa da grade de meses ((ano, mês)) ou de anos (ano)."""
    return c.celulas_lista[c.itens.index(chave)]


def _clicar(j, widget):
    widget.event_generate("<Button-1>")
    _processar(j, 2)


def test_calendario_titulo_leva_aos_meses_e_aos_anos(janela):
    from ferramentas1doc.gui.calendario import Calendario
    j = janela
    j.notebook.select(1)
    aba = j.abas[1]
    var = aba.v["emissao_ate"]
    try:
        var.set("05/03/2025")
        c = _abrir_calendario(j, aba.botoes_data["emissao_ate"])
        tamanho = (c.winfo_width(), c.winfo_height())
        _clicar(j, c.titulo)                            # o título abre os meses do ano
        assert c.vista == "meses" and c.titulo.cget("text") == "2025 ▾"
        assert c.grade_lista.winfo_ismapped() and not c.grade_dias.winfo_ismapped()
        assert c.itens == [(2025, m) for m in range(1, 13)] and _casa(c, (2025, 1)).cget("text") == "jan"
        assert _casa(c, (2025, 3)).cget("background") == "#1f6fc5"       # o mês da data do campo
        _clicar(j, c.titulo)                            # e o dele, os anos da década
        assert c.vista == "anos" and c.titulo.cget("text") == "2020–2029" and c.itens[0] == 2019
        assert (c.winfo_width(), c.winfo_height()) == tamanho              # as grades têm o mesmo tamanho
        _clicar(j, c.titulo)                            # acima dos anos não há nada
        assert c.vista == "anos"
        c.btn_anterior.invoke()
        assert c.titulo.cget("text") == "2010–2019"
        _clicar(j, _casa(c, 2018))                      # o ano abre os meses dele
        assert c.vista == "meses" and c.ano == 2018 and Calendario.aberto is c
        c.btn_seguinte.invoke()                         # ◀ ▶ passam o ano
        c.btn_anterior.invoke()
        assert c.titulo.cget("text") == "2018 ▾"
        _clicar(j, _casa(c, (2018, 8)))                 # e o mês, os dias dele
        assert c.vista == "dias" and c.titulo.cget("text") == "agosto de 2018 ▾"
        assert c.grade_dias.winfo_ismapped() and not c.grade_lista.winfo_ismapped()
        assert c.foco == date(2018, 8, 5) and var.get() == "05/03/2025"   # só o dia escreve no campo
        assert (c.winfo_width(), c.winfo_height()) == tamanho
        _clicar(j, _celula(c, date(2018, 8, 20)))
        assert var.get() == "20/08/2018" and Calendario.aberto is None
    finally:
        Calendario.fechar_aberto()
        var.set("")
        j.notebook.select(0)
        _processar(j)
    assert _principal_livre(j)


def test_calendario_teclado_nos_meses_e_anos(janela):
    from ferramentas1doc.gui.calendario import Calendario
    j = janela
    aba = j.abas[1]
    var = aba.v["entrada_de"]
    try:
        var.set("31/01/2024")
        c = _abrir_calendario(j, aba.botoes_data["entrada_de"])
        c.event_generate("<Shift-Next>")                # Shift+PageDown: um ano à frente
        assert c.foco == date(2025, 1, 31) and (c.ano, c.mes) == (2025, 1)
        c.event_generate("<Next>")                      # PageDown: o mês (31/jan → 28/fev)
        assert c.foco == date(2025, 2, 28)
        c.event_generate("<Shift-Prior>")
        assert c.foco == date(2024, 2, 28)
        _clicar(j, c.titulo)
        c.event_generate("<Right>")                     # nos meses, as setas andam de mês
        c.event_generate("<Down>")                      # e de linha (4 meses)
        assert c.foco == date(2024, 7, 28) and c.vista == "meses"
        c.event_generate("<Next>")                      # PageDown: o ano
        assert c.foco == date(2025, 7, 28) and c.titulo.cget("text") == "2025 ▾"
        _clicar(j, c.titulo)
        c.event_generate("<Left>")                      # nos anos, de ano
        assert c.foco == date(2024, 7, 28) and c.vista == "anos"
        c.event_generate("<Return>")                    # Enter abre o ano...
        assert c.vista == "meses" and c.ano == 2024
        c.event_generate("<Return>")                    # ...e o mês
        assert c.vista == "dias" and (c.ano, c.mes) == (2024, 7)
        c.event_generate("<Return>")                    # e escolhe o dia
        _processar(j)
        assert var.get() == "28/07/2024" and Calendario.aberto is None

        c = _abrir_calendario(j, aba.botoes_data["entrada_de"])
        _clicar(j, c.titulo)
        c.event_generate("<Escape>")                    # Esc fecha de qualquer grade, sem mudar
        _processar(j)
        assert var.get() == "28/07/2024" and Calendario.aberto is None
    finally:
        Calendario.fechar_aberto()
        var.set("")
        _processar(j)
    assert _principal_livre(j)


def test_calendario_meses_e_anos_respeitam_o_maximo(janela):
    from ferramentas1doc.gui.calendario import Calendario
    j = janela
    aba = j.abas[0]                                     # Processos do dia: até hoje
    hoje = date.today()
    try:
        aba.dia.set("")
        c = _abrir_calendario(j, aba.btn_calendario)
        _clicar(j, c.titulo)
        assert c.btn_seguinte.instate(["disabled"]) and not c.btn_anterior.instate(["disabled"])
        if hoje.month < 12:                             # o mês que vem não se abre
            _clicar(j, _casa(c, (hoje.year, hoje.month + 1)))
            assert c.vista == "meses" and _casa(c, (hoje.year, 12)).cget("cursor") == "arrow"
        _clicar(j, c.titulo)
        assert c.btn_seguinte.instate(["disabled"])     # a década que vem, toda no futuro
        _clicar(j, _casa(c, hoje.year + 1))             # nem o ano que vem
        assert c.vista == "anos" and _casa(c, hoje.year + 1).cget("cursor") == "arrow"
        c.event_generate("<Shift-Next>")                # nem pelo teclado
        assert c.foco <= hoje
        _clicar(j, _casa(c, hoje.year))
        _clicar(j, _casa(c, (hoje.year, hoje.month)))
        assert c.vista == "dias" and (c.ano, c.mes) == (hoje.year, hoje.month) and c.foco <= hoje
        c.event_generate("<Return>")
        _processar(j)
        assert aba.dia.get() == f"{c.foco:%d/%m/%Y}" and Calendario.aberto is None
    finally:
        Calendario.fechar_aberto()
        aba.dia.set(f"{hoje:%d/%m/%Y}")
        _processar(j)
    assert _principal_livre(j)


def test_calendario_nao_deixa_escolher_o_futuro_onde_ele_nao_vale(janela):
    from ferramentas1doc.gui.calendario import Calendario
    j = janela
    aba = j.abas[0]                                     # Processos do dia
    hoje = date.today()
    try:
        aba.dia.set("")
        c = _abrir_calendario(j, aba.btn_calendario)
        assert (c.ano, c.mes) == (hoje.year, hoje.month)
        _celula(c, hoje + timedelta(days=1)).event_generate("<Button-1>")
        _processar(j)
        assert aba.dia.get() == "" and Calendario.aberto is c       # amanhã não se escolhe
        assert c.btn_seguinte.instate(["disabled"])
        c.btn_hoje.invoke()
        _processar(j)
        assert aba.dia.get() == f"{hoje:%d/%m/%Y}" and Calendario.aberto is None
        c = _abrir_calendario(j, j.abas[2].btn_cal_ate)  # Faltantes, "até": o futuro vale (vira hoje)
        assert not c.btn_seguinte.instate(["disabled"])
    finally:
        Calendario.fechar_aberto()
        aba.dia.set(f"{hoje:%d/%m/%Y}")
        _processar(j)
    assert _principal_livre(j)


def _dialogo_configuracoes(j):
    from ferramentas1doc.gui import janela as mod
    abertos = [w for w in j.winfo_children() if isinstance(w, mod.DialogoConfiguracoes)]
    assert len(abertos) == 1, abertos
    return abertos[0]


def _principal_livre(j):
    """Nem grab do Tk nem janela desabilitada: os dois fazem o Windows ignorar
    minimizar e restaurar a principal (ver gui/secundaria.py)."""
    return j.grab_current() is None and not (os.name == "nt" and int(j.attributes("-disabled")))


def test_configuracoes_uma_so_presa_a_principal(janela):
    j = janela
    j._configuracoes()
    _processar(j)
    d = _dialogo_configuracoes(j)
    j._configuracoes()                      # clicar de novo traz a mesma, não abre outra
    _processar(j)
    assert _dialogo_configuracoes(j) is d and j.dialogo_configuracoes is d
    assert d.winfo_viewable()
    assert str(d.transient()) == str(j)     # presa à principal: minimiza e volta junto
    assert _principal_livre(j)
    d.destroy()                             # Cancelar, Salvar, Esc e o X
    _processar(j)
    j._configuracoes()                      # fechada, abre de novo
    _processar(j)
    d2 = _dialogo_configuracoes(j)
    assert d2 is not d and d2.winfo_viewable()
    d2.destroy()
    _processar(j)


def test_opcoes_da_busca_uma_so_presa_a_principal(janela):
    aba = janela.abas[1]
    aba._ajuda()
    _processar(janela)
    o = aba.janela_ajuda
    aba._ajuda()
    _processar(janela)
    assert aba.janela_ajuda is o
    assert [w for w in aba.winfo_children() if isinstance(w, tk.Toplevel)] == [o]
    assert str(o.transient()) == str(janela)
    assert _principal_livre(janela)
    o.destroy()
    _processar(janela)
    aba._ajuda()
    _processar(janela)
    assert aba.janela_ajuda is not o and aba.janela_ajuda.winfo_exists()
    aba.janela_ajuda.destroy()
    _processar(janela)


@pytest.mark.skipif(os.name != "nt", reason="minimizar e restaurar como o Windows faz (só no Windows)")
@pytest.mark.parametrize("qual", ["Configurações", "Opções da busca"])
def test_com_janela_secundaria_aberta_o_programa_minimiza_e_volta(janela, qual, capfd):
    """Com a janela de Configurações aberta, o programa minimizado tem de voltar
    pelo botão da barra de tarefas. Com um grab do Tk (e também com a principal
    desabilitada), o Windows ignora os comandos de sistema da janela principal
    (WM_SYSCOMMAND), inclusive o "restaurar": minimizada pelo Win+D, ela não
    voltava mais.

    Minimizar e restaurar vão por mensagens assíncronas (ShowWindowAsync,
    PostMessageW), como chegam as do usuário: o Tk as trata no próprio laço de
    eventos, dentro do update(). Uma chamada síncrona (ShowWindow,
    SendMessageW) roda o procedimento da janela dentro da chamada do ctypes,
    que soltou o GIL; um evento ligado a uma função Python disparado ali pode
    derrubar o processo (o CI morreu assim, sem mensagem, neste teste, quando a
    janela passou a ter funções Python ligadas a <Configure> e <Unmap>)."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL("user32")
    user32.PostMessageW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    user32.PostMessageW.restype = wintypes.BOOL
    user32.ShowWindowAsync.argtypes = (wintypes.HWND, ctypes.c_int)
    user32.IsIconic.argtypes = user32.IsWindowVisible.argtypes = (wintypes.HWND,)
    user32.GetWindow.argtypes = (wintypes.HWND, wintypes.UINT)
    user32.GetWindow.restype = wintypes.HWND
    WM_SYSCOMMAND, SC_MINIMIZE, SC_RESTORE = 0x0112, 0xF020, 0xF120
    SW_MINIMIZE, SW_RESTORE, GW_OWNER = 6, 9, 4

    j = janela
    principal = int(j.wm_frame(), 16)
    if qual == "Configurações":
        j._configuracoes()
        _processar(j)
        d = _dialogo_configuracoes(j)
    else:
        j.abas[1]._ajuda()
        _processar(j)
        d = j.abas[1].janela_ajuda

    def moldura():
        # o Tk recria a moldura (wrapper) da secundária quando a principal volta
        return int(d.wm_frame(), 16)

    def visivel_na_frente_da_principal():
        return (d.winfo_viewable() and user32.IsWindowVisible(moldura())
                and user32.GetWindow(moldura(), GW_OWNER) == principal)

    # sem a captura do pytest, uma queda do Tk ou do Python aqui deixa a mensagem no log
    with capfd.disabled():
        try:
            assert visivel_na_frente_da_principal()
            # "Mostrar área de trabalho" (Win+D): minimiza sem passar por WM_SYSCOMMAND
            user32.ShowWindowAsync(principal, SW_MINIMIZE)
            _processar(j)
            assert user32.IsIconic(principal)
            assert not user32.IsWindowVisible(moldura())        # some junto com a principal
            # clique no botão do programa na barra de tarefas
            user32.PostMessageW(principal, WM_SYSCOMMAND, SC_RESTORE, 0)
            _processar(j)
            assert not user32.IsIconic(principal), "o programa ficou preso minimizado"
            assert j.state() == "normal"
            assert visivel_na_frente_da_principal(), "a janela secundária não voltou"

            # minimizar pela barra de tarefas e restaurar de novo
            user32.PostMessageW(principal, WM_SYSCOMMAND, SC_MINIMIZE, 0)
            _processar(j)
            assert user32.IsIconic(principal), "o comando de minimizar foi ignorado"
            assert not user32.IsWindowVisible(moldura())
            user32.PostMessageW(principal, WM_SYSCOMMAND, SC_RESTORE, 0)
            _processar(j)
            assert not user32.IsIconic(principal), "o programa ficou preso minimizado"
            assert visivel_na_frente_da_principal(), "a janela secundária não voltou"
        finally:
            user32.ShowWindowAsync(principal, SW_RESTORE)
            _processar(j)
            d.destroy()
            _processar(j)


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

