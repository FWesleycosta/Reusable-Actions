#!/usr/bin/env bash
# Baixa a pasta dados/ do plataforma-dados para $PASTA e diz, na saída do
# passo, de onde os dados vêm: origem=reduzidos ou origem=antigo.
#
# Só o 404 leva ao caminho antigo: é o que o GitHub responde a um token que
# não enxerga o repositório. Qualquer outro erro para o job, para um check
# nunca passar sem os dados.
#
# Variáveis: TOKEN (lê o plataforma-dados), PASTA, RUNNER_TEMP, GITHUB_OUTPUT e
# GITHUB_API_URL.
set -euo pipefail

erro() {
  echo "::error::$1"
  exit 1
}

[ -n "${TOKEN:-}" ] || erro "Falta o secret CATALOGO_TOKEN, que lê os dados da plataforma. PR de fork não o recebe."

pacote="$RUNNER_TEMP/dados-reduzidos.tar.gz"
codigo=$(curl -sSL --max-time 60 -o "$pacote" -w '%{http_code}' -H "Authorization: Bearer $TOKEN" \
  "${GITHUB_API_URL:-https://api.github.com}/repos/FWesleycosta/plataforma-dados/tarball/main") ||
  erro "Não consegui falar com o GitHub para ler o plataforma-dados. Rode o job de novo."

case "$codigo" in
  200) ;;
  404)
    echo "Dados: caminho antigo, backstage e homelab-gitops (o token não enxerga o plataforma-dados)."
    echo "origem=antigo" >> "$GITHUB_OUTPUT"
    exit 0
    ;;
  401) erro "O GitHub recusou o CATALOGO_TOKEN (HTTP 401): ele venceu ou foi revogado." ;;
  *) erro "Não consegui ler o plataforma-dados (HTTP $codigo)." ;;
esac

defeito="O pacote do plataforma-dados veio com defeito. Rode o job de novo."
# Um link apontaria para fora dos dados. Conferido antes de abrir: na lista do
# tar, a linha de um link começa com l (simbólico) ou h (físico).
lista=$(tar -tvzf "$pacote") || erro "$defeito"
if grep -q '^[lh]' <<< "$lista"; then
  erro "O pacote do plataforma-dados tem um link, e os dados só têm arquivos comuns."
fi

# O pacote traz tudo dentro de uma pasta com o nome do commit.
aberto=$(mktemp -d "$RUNNER_TEMP/dados-reduzidos.XXXXXX")
tar -xzf "$pacote" -C "$aberto" --strip-components=1 || erro "$defeito"
for item in origem.txt catalogo/entities.yaml modelo/skeleton/base/.github servico/scripts/render.py; do
  [ -s "$aberto/dados/$item" ] || erro "Falta dados/$item no plataforma-dados: rode lá o workflow Atualizar os dados."
done
rm -rf "$PASTA"
mv "$aberto/dados" "$PASTA"

echo "Dados: plataforma-dados ($(paste -sd, "$PASTA/origem.txt"))."
{
  echo "origem=reduzidos"
  echo "pasta=$PASTA"
} >> "$GITHUB_OUTPUT"
