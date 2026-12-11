#!/usr/bin/env python3
"""Confere se o CODEOWNERS do repositório bate com o dono no catálogo.

O dono é o spec.owner do Component no catalog-info.yaml. Os revisores
esperados são as pessoas desse dono, pelo catálogo do backstage:
  - dono User: a própria pessoa;
  - dono Group: os Users com o time no spec.memberOf e os do spec.members;
  - time sem ninguém: as pessoas do time pai (spec.parent), subindo até
    achar alguém.
O nome do User no catálogo é o login do GitHub (sem diferença de
maiúsculas). Times do GitHub não servem: os repositórios ficam numa conta
pessoal, e time só existe em organização.

Regra: o CODEOWNERS tem a linha "* @login ..." com exatamente essas
pessoas. Repositório sem CODEOWNERS passa com um aviso (os serviços
criados antes da regra não quebram).

Uso:
  codeowners.py --referencias ARQ [--codeowners ARQ] CATALOG_INFO...
Sai com 1 se houver erro.
"""

import argparse
import os
import sys
from pathlib import Path

import yaml

NO_ACTIONS = os.environ.get("GITHUB_ACTIONS") == "true"
LUGARES = [".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS"]


def nome_ref(valor):
    """'group:default/plataforma' -> ('group', 'plataforma')."""
    valor = str(valor).strip()
    tipo = None
    if ":" in valor:
        tipo, valor = valor.split(":", 1)
    if "/" in valor:
        valor = valor.split("/", 1)[1]
    return (tipo.lower() if tipo else None), valor


def entidades(arquivos):
    for arquivo in arquivos:
        texto = Path(arquivo).read_text(encoding="utf-8")
        for doc in yaml.safe_load_all(texto):
            if isinstance(doc, dict) and "kind" in doc:
                yield doc


def pessoas_do_dono(dono, catalogo):
    """Logins (minúsculos, ordenados) que revisam pelo dono."""
    tipo, nome = nome_ref(dono)
    usuarios = [e for e in catalogo if str(e["kind"]).lower() == "user"]
    grupos = {
        e["metadata"]["name"]: e
        for e in catalogo
        if str(e["kind"]).lower() == "group"
    }
    if tipo == "user":
        return [nome.lower()]

    vistos = set()
    while nome and nome not in vistos:
        vistos.add(nome)
        grupo = grupos.get(nome)
        if grupo is None:
            return []
        logins = {
            u["metadata"]["name"].lower()
            for u in usuarios
            if nome in [nome_ref(t)[1] for t in u.get("spec", {}).get("memberOf") or []]
        }
        logins |= {nome_ref(m)[1].lower() for m in grupo.get("spec", {}).get("members") or []}
        if logins:
            return sorted(logins)
        pai = grupo.get("spec", {}).get("parent")
        nome = nome_ref(pai)[1] if pai else None
    return []


def linha_geral(texto):
    """Donos da última linha "*" (a que vale no GitHub), ou None."""
    donos = None
    for linha in texto.splitlines():
        linha = linha.split("#", 1)[0].strip()
        partes = linha.split()
        if partes and partes[0] == "*":
            donos = sorted(p.lstrip("@").lower() for p in partes[1:])
    return donos


def erro(arquivo, texto):
    if NO_ACTIONS:
        print(f"::error file={arquivo}::{texto}")
    else:
        print(f"{arquivo}: {texto}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--referencias", action="append", default=[])
    parser.add_argument("--codeowners")
    parser.add_argument("arquivos", nargs="+")
    args = parser.parse_args()

    codeowners = args.codeowners or next((c for c in LUGARES if Path(c).is_file()), None)
    if not codeowners or not Path(codeowners).is_file():
        print("Sem CODEOWNERS: nada a conferir (serviço criado antes da regra).")
        return 0

    donos = {
        e.get("spec", {}).get("owner")
        for e in entidades(args.arquivos)
        if str(e["kind"]).lower() == "component" and e.get("spec", {}).get("owner")
    }
    if not donos:
        print("Nenhum Component com spec.owner: nada a conferir.")
        return 0
    if len(donos) > 1:
        erro(codeowners, f"Os Components têm donos diferentes ({', '.join(sorted(donos))}): o CODEOWNERS só segue um dono.")
        return 1
    dono = donos.pop()

    catalogo = list(entidades(args.referencias + args.arquivos))
    esperado = pessoas_do_dono(dono, catalogo)
    if not esperado:
        erro(codeowners, f"O dono {dono} não tem ninguém no catálogo, nem no time pai: ponha alguém no time antes.")
        return 1

    atual = linha_geral(Path(codeowners).read_text(encoding="utf-8"))
    linha = "* " + " ".join(f"@{l}" for l in esperado)
    if atual is None:
        erro(codeowners, f"Falta a linha geral do dono {dono}. Use: {linha}")
        return 1
    if atual != esperado:
        erro(codeowners, f"A linha \"*\" não bate com o dono {dono} no catálogo. Use: {linha}")
        return 1
    print(f"CODEOWNERS ok: {dono} -> {linha}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
