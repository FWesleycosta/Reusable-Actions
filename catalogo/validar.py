#!/usr/bin/env python3
"""Confere as entidades do catálogo contra o padrão de nomenclatura.

Regras de formato: schema.json, ao lado deste arquivo.
Regras de referência, que dependem de outras entidades:
  - o dono (spec.owner) é um Group de time (spec.type: team);
  - o sistema (spec.system) é um System que existe;
  - a área (spec.domain) é um Domain que existe;
  - a descrição não repete o título.

As entidades de referência vêm dos próprios arquivos conferidos e dos
arquivos passados em --referencias (o catalog/entities.yaml do backstage).

Uso:
  validar.py [--referencias ARQ]... ARQUIVO...
Sai com 1 se houver algum erro.
"""

import argparse
import json
import os
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

SCHEMA = Path(__file__).with_name("schema.json")
NO_ACTIONS = os.environ.get("GITHUB_ACTIONS") == "true"
SCHEMA_DEFS = {}


def ler_entidades(arquivo):
    """Devolve (linha, entidade) de cada documento YAML do arquivo."""
    texto = Path(arquivo).read_text(encoding="utf-8")
    entidades = []
    for no in yaml.compose_all(texto, Loader=yaml.SafeLoader):
        if no is None:
            continue
        doc = yaml.safe_load(yaml.serialize(no))
        if isinstance(doc, dict) and "kind" in doc:
            entidades.append((no.start_mark.line + 1, doc))
    return entidades


def nome_ref(valor):
    """'group:default/plataforma' -> 'plataforma'."""
    valor = str(valor)
    if ":" in valor:
        valor = valor.split(":", 1)[1]
    if "/" in valor:
        valor = valor.split("/", 1)[1]
    return valor


def caminho(erro):
    partes = [str(p) for p in erro.absolute_path]
    return ".".join(partes) if partes else "(raiz)"


def mensagem(erro):
    desc = erro.schema.get("description") if isinstance(erro.schema, dict) else None
    if desc:
        texto = desc
    elif erro.validator == "required":
        campo = erro.message.split("'")[1]
        return f"{caminho(erro)}.{campo}: campo obrigatório faltando"
    elif erro.validator == "enum":
        texto = f"'{erro.instance}' não está na lista: {', '.join(erro.validator_value)}"
    elif erro.validator == "anyOf":
        refs = [s.get("$ref", "").split("/")[-1] for s in erro.validator_value]
        opcoes = [v for r in refs for v in SCHEMA_DEFS.get(r, {}).get("enum", [])]
        texto = f"'{erro.instance}' não está na lista: {', '.join(opcoes)}"
    else:
        texto = erro.message
    return f"{caminho(erro)}: {texto}"


def reportar(arquivo, linha, entidade, texto):
    nome = f"{entidade.get('kind')} {entidade.get('metadata', {}).get('name')}"
    if NO_ACTIONS:
        print(f"::error file={arquivo},line={linha}::{nome}: {texto}")
    else:
        print(f"{arquivo}:{linha}: {nome}: {texto}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--referencias", action="append", default=[])
    parser.add_argument("arquivos", nargs="+")
    args = parser.parse_args()

    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    SCHEMA_DEFS.update(schema["$defs"])
    validador = Draft202012Validator(schema)

    conferir = []
    for arquivo in args.arquivos:
        for linha, entidade in ler_entidades(arquivo):
            conferir.append((arquivo, linha, entidade))

    times, sistemas, areas = set(), set(), set()
    referencias = [e for _, _, e in conferir]
    for arquivo in args.referencias:
        referencias += [e for _, e in ler_entidades(arquivo)]
    for e in referencias:
        nome = e.get("metadata", {}).get("name")
        tipo = (e.get("spec") or {}).get("type")
        if e["kind"] == "Group" and tipo == "team":
            times.add(nome)
        elif e["kind"] == "System":
            sistemas.add(nome)
        elif e["kind"] == "Domain":
            areas.add(nome)

    erros = 0
    for arquivo, linha, entidade in conferir:
        problemas = [mensagem(e) for e in validador.iter_errors(entidade)]

        spec = entidade.get("spec") or {}
        meta = entidade.get("metadata") or {}
        if "owner" in spec and nome_ref(spec["owner"]) not in times:
            problemas.append(f"spec.owner: '{spec['owner']}' não é um time (Group com type: team)")
        if "system" in spec and nome_ref(spec["system"]) not in sistemas:
            problemas.append(f"spec.system: '{spec['system']}' não existe no catálogo")
        if entidade["kind"] == "System" and "domain" in spec and nome_ref(spec["domain"]) not in areas:
            problemas.append(f"spec.domain: '{spec['domain']}' não existe no catálogo")
        titulo, descricao = meta.get("title"), meta.get("description")
        if titulo and descricao and str(titulo).strip().lower() == str(descricao).strip().rstrip(".").lower():
            problemas.append("metadata.description: repete o título")

        for texto in problemas:
            reportar(arquivo, linha, entidade, texto)
        erros += len(problemas)

    print(f"{len(conferir)} entidades conferidas, {erros} erros.")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
