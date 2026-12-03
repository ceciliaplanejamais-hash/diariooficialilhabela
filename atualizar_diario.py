#!/usr/bin/env python3
"""Lê o Diário Oficial de Ilhabela e grava diario.json (só biblioteca padrão)."""
import json, re, sys, urllib.request, html
from datetime import datetime, timezone

SITE = "https://www.ilhabela.sp.gov.br"
LISTA = SITE + "/portal/diario-oficial"
ANO = datetime.now().year
DADOS = f"{SITE}/portal/dados-abertos/diario-oficial/{ANO}"
SAIDA = "diario.json"
QTD = 15

def baixar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "planeja-ilhabela/1.0 (pesquisa; contato do projeto)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

# 1) Fonte principal: dados abertos oficiais (JSON)
edicoes = {}
for e in json.loads(baixar(DADOS))["dados"]:
    n = int(e["edicao"])
    edicoes[n] = {"n": n, "data": e["data"], "extra": e.get("edicaoExtra"),
                  "pg": None, "tam": None, "url": LISTA}

# 2) Complemento: página de listagem (link "ler online", páginas, tamanho)
try:
    pagina = baixar(LISTA)
    for href, bloco in re.findall(r'<a[^>]+href="([^"]*/diario-oficial/ver/\d+)"[^>]*>(.*?)</a>', pagina, re.S):
        txt = html.unescape(re.sub(r"<[^>]+>", " ", bloco))
        txt = re.sub(r"\s+", " ", txt)
        m = re.search(r"Edi[çc][ãa]o n[ºo°]\s*(\d+)", txt)
        if not m or int(m.group(1)) not in edicoes:
            continue
        ed = edicoes[int(m.group(1))]
        ed["url"] = href if href.startswith("http") else SITE + href
        p = re.search(r"Tamanho:\s*([\d.,]+\s*[KMG]B)\s*\|\s*(\d+)\s*p", txt)
        if p:
            ed["tam"], ed["pg"] = p.group(1), int(p.group(2))
except Exception as erro:
    print("Aviso: listagem não lida, seguindo só com os dados abertos:", erro, file=sys.stderr)

lista = sorted(edicoes.values(), key=lambda x: x["n"], reverse=True)[:QTD]
novo = {"fonte": DADOS, "edicoes": lista}

# 3) Só grava se algo mudou (evita atualizações vazias)
try:
    antigo = json.load(open(SAIDA, encoding="utf-8"))
    antigo.pop("atualizado_em", None)
except Exception:
    antigo = None
if antigo != novo:
    novo["atualizado_em"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json.dump(novo, open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("diario.json atualizado. Última edição:", lista[0]["n"])
else:
    print("Sem novidades.")
