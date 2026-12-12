"""Compara os arquivos gerenciados de um serviço com o modelo criar-servico.

Arquivos gerenciados: os workflows e o template de PR de base/.github, mais o
.github/dependabot.yml da linguagem do serviço. O resto (código, Dockerfile,
deploy/, docs/, catalog-info.yaml) é do serviço e fica de fora.

Renderiza cada arquivo como o Nunjucks do Backstage faz com o skeleton: tira
os comentários {# ... #} e as marcas {% raw %} e {% endraw %}. Arquivo que
ainda usa variável do template (${{ values.x }} ou {% ... %} fora do raw) não
dá para renderizar aqui e fica de fora, com aviso.

Com --catalogo (o catalog/entities.yaml do backstage), o .github/CODEOWNERS
também é gerenciado: a linha "*" tem de listar as pessoas do dono do
Component (mesma regra do catalogo/codeowners.py). Quando ele muda, o time
mudou, e o arquivo revisores.txt na --saida diz quantas pessoas há agora:
com 2 ou mais, a revisão do dono vira obrigatória na proteção das branches.

Um caminho listado em .github/modelo-ignorar (um por linha, # comenta) fica
de fora: é a saída para o serviço que mudou um arquivo de propósito.

Saída, na pasta de --saida:
  modelo-em-dia.diff     diff unificado, para a issue
  revisores.txt          quantas pessoas revisam pelo dono (só se o
                         CODEOWNERS mudou)
  arquivos/<caminho>     os arquivos novos, na estrutura do repositório
  e uma linha por arquivo diferente no stdout.

Uso:
  python comparar.py --modelo <skeleton> --repo <serviço> --saida <pasta>
                     [--catalogo <entities.yaml>]
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'catalogo'))

LINGUAGENS = {
    'go': lambda r: (r / 'go.mod').is_file(),
    'node': lambda r: (r / 'package.json').is_file(),
    'dotnet': lambda r: any(r.glob('src/**/*.csproj')),
}

COMENTARIO = re.compile(r'\{#.*?#\}', re.S)
VARIAVEL = re.compile(r'\$\{\{\s*values\.|\{\{\s*values\.|\{%')


def renderizar(texto: str) -> str | None:
    texto = COMENTARIO.sub('', texto)
    # Só o conteúdo fora do raw pode ter variável.
    fora = re.sub(r'\{% raw %\}.*?\{% endraw %\}', '', texto, flags=re.S)
    if VARIAVEL.search(fora):
        return None
    return texto.replace('{% raw %}', '').replace('{% endraw %}', '')


def normalizar(texto: str) -> str:
    return texto.replace('\r\n', '\n')


def linguagem(repo: Path) -> str | None:
    for nome, achou in LINGUAGENS.items():
        if achou(repo):
            return nome
    return None


def gerenciados(modelo: Path, ling: str | None) -> dict[str, Path]:
    """Caminho no repositório -> arquivo no skeleton."""
    base = modelo / 'base'
    saida = {}
    for f in sorted((base / '.github').rglob('*')):
        if f.is_file():
            saida[f.relative_to(base).as_posix()] = f
    if ling:
        dep = modelo / ling / '.github' / 'dependabot.yml'
        if dep.is_file():
            saida['.github/dependabot.yml'] = dep
    return saida


def codeowners(repo: Path, catalogo: Path) -> tuple[str, int] | None:
    """Texto esperado do .github/CODEOWNERS e quantas pessoas ele lista.

    None quando não dá para saber (sem catalog-info.yaml, sem Component com
    dono, donos diferentes ou dono sem ninguém): aí o check "Catálogo no
    padrão" já avisa.
    """
    import codeowners as regra  # catalogo/codeowners.py (pede pyyaml)

    info = repo / 'catalog-info.yaml'
    if not info.is_file():
        return None
    donos = {
        e.get('spec', {}).get('owner')
        for e in regra.entidades([info])
        if str(e['kind']).lower() == 'component' and e.get('spec', {}).get('owner')
    }
    if len(donos) != 1:
        return None
    dono = donos.pop()
    pessoas = regra.pessoas_do_dono(dono, list(regra.entidades([catalogo, info])))
    if not pessoas:
        return None
    # O mesmo texto que o portal grava na criação (textoDoCodeowners).
    texto = '\n'.join([
        f'# Gerado pelo portal a partir do dono no catálogo ({dono}).',
        '# O check "Catálogo no padrão" confere esta linha: ao trocar o',
        '# spec.owner do catalog-info.yaml, troque as pessoas aqui também.',
        '* ' + ' '.join(f'@{p}' for p in pessoas),
        '',
    ])
    return texto, len(pessoas)


def ignorados(repo: Path) -> set[str]:
    arq = repo / '.github' / 'modelo-ignorar'
    if not arq.is_file():
        return set()
    linhas = (l.split('#', 1)[0].strip() for l in arq.read_text('utf-8').splitlines())
    return {l for l in linhas if l}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument('--modelo', required=True, type=Path)
    p.add_argument('--repo', required=True, type=Path)
    p.add_argument('--saida', required=True, type=Path)
    p.add_argument('--catalogo', type=Path)
    a = p.parse_args()

    ling = linguagem(a.repo)
    if ling is None:
        print('::warning::Linguagem não reconhecida (go.mod, package.json ou '
              'src/**/*.csproj): o dependabot.yml fica de fora.', file=sys.stderr)
    pular = ignorados(a.repo)
    arquivos = a.saida / 'arquivos'
    diffs: list[str] = []

    for caminho, fonte in gerenciados(a.modelo, ling).items():
        if caminho in pular:
            print(f'::notice::{caminho} está em .github/modelo-ignorar.', file=sys.stderr)
            continue
        novo = renderizar(fonte.read_text('utf-8'))
        if novo is None:
            print(f'::warning::{caminho} usa variável do template; fica de fora.',
                  file=sys.stderr)
            continue
        alvo = a.repo / caminho
        atual = normalizar(alvo.read_text('utf-8')) if alvo.is_file() else None
        if atual == novo:
            continue
        destino = arquivos / caminho
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(novo, 'utf-8', newline='\n')
        diffs.extend(difflib.unified_diff(
            (atual or '').splitlines(keepends=True),
            novo.splitlines(keepends=True),
            fromfile=f'a/{caminho}' if atual is not None else '/dev/null',
            tofile=f'b/{caminho}',
        ))
        print(caminho)

    # Compara pelas pessoas da linha "*", não pelo texto: um CODEOWNERS
    # escrito à mão com as mesmas pessoas está em dia.
    caminho = '.github/CODEOWNERS'
    esperado = codeowners(a.repo, a.catalogo) if a.catalogo else None
    if esperado and caminho not in pular:
        import codeowners as regra

        texto, total = esperado
        alvo = next((a.repo / c for c in regra.LUGARES if (a.repo / c).is_file()), None)
        atual = normalizar(alvo.read_text('utf-8')) if alvo else None
        if atual is None or regra.linha_geral(atual) != regra.linha_geral(texto):
            destino = arquivos / caminho
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(texto, 'utf-8', newline='\n')
            rel = alvo.relative_to(a.repo).as_posix() if alvo else None
            diffs.extend(difflib.unified_diff(
                (atual or '').splitlines(keepends=True),
                texto.splitlines(keepends=True),
                fromfile=f'a/{rel}' if rel else '/dev/null',
                tofile=f'b/{caminho}',
            ))
            a.saida.mkdir(parents=True, exist_ok=True)
            (a.saida / 'revisores.txt').write_text(f'{total}\n', 'utf-8')
            print(caminho)

    a.saida.mkdir(parents=True, exist_ok=True)
    (a.saida / 'modelo-em-dia.diff').write_text(''.join(diffs), 'utf-8', newline='\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
