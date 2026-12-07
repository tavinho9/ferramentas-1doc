# Ferramentas 1Doc — desenvolvimento

Informações para quem for alterar o programa. As instruções de uso estão no
[README](README.md).

## Estrutura

```
app.py                         ponto de entrada (janela) e --autoteste
ferramentas1doc/
  sessao.py                    login com espera, sessão guardada, cancelamento
  processos_do_dia.py          aba Processos do dia
  busca.py                     aba Busca
  faltantes.py                 aba Faltantes na planilha
  verificar_planilha.py        aba Verificar planilha
  busca_argv.py                formulário da aba Busca → argumentos do busca.py
  caminhos.py, config.py       pastas e configurações
  gui/                         janela, abas, mensagens
build/                         PyInstaller (.spec) e Inno Setup (.iss)
tests/                         pytest (inclui um 1Doc de mentira em fake1doc.py)
```

Sessão, caches (`hash_cache_1doc.json`, `1doc_cache.json`), configurações e
logs ficam em `%LOCALAPPDATA%\Ferramentas1Doc`. O `1doc_cache.json` é da
Busca e também é usado pela Verificar planilha, que monta com ele o índice
das caixas (só grava os detalhes em `det`).

## Rodar sem instalar

Python 3.10+:

```bash
pip install -r requirements.txt
```

```bash
python app.py
```

Cada ferramenta também roda pela linha de comando, por exemplo
`python -m ferramentas1doc.busca --help`,
`python -m ferramentas1doc.processos_do_dia ontem` ou
`python -m ferramentas1doc.faltantes planilha.xlsx --de 01/01/2025 --ate 30/06/2025`.

## Testes

```bash
pip install -r requirements-build.txt
```

```bash
python -m pytest -q tests
```

## Gerar o instalador

O GitHub Actions (`.github/workflows/build-windows.yml`) compila a cada push
na `main`. Ele roda os testes no Windows, inclusive o login com Chrome real e
a janela. Depois empacota, faz o autoteste do `.exe`, gera o instalador,
instala, testa o programa instalado e desinstala. O Setup.exe fica como
artefato da execução.

Para publicar uma versão:

1. Mude `VERSAO` em `ferramentas1doc/__init__.py` e descreva a versão em
   `NOTAS_DA_VERSAO.md`.
2. No GitHub, abra **Releases → Draft a new release** e crie a tag `vX.Y.Z`
   (a mesma versão) a partir da `main`.
3. Publique. Em poucos minutos o workflow compila, testa e anexa
   `Ferramentas1Doc-Setup-X.Y.Z.exe` à Release.

Enviar a tag pelo git também funciona: a execução da tag cria a Release.

Num PC Windows com Python, `build.bat` faz o mesmo localmente e gera
`dist\Ferramentas1Doc-Setup-<versão>.exe`.
