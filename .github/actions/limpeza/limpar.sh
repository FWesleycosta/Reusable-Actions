#!/usr/bin/env bash
# Apaga do ghcr.io as imagens antigas do serviço, sem tocar na que está no ar.
#
# Guarda as MANTER versões mais novas e, fora delas, a versão no ar. Na dúvida
# sobre qual está no ar, não apaga nada e termina com um aviso: imagem a mais
# só ocupa espaço, e imagem a menos deixa o Pod sem subir.
#
# Variáveis: GH_TOKEN (packages: write), TOKEN_GITOPS (lê o homelab-gitops),
# MANTER, SIMULAR (true = só lista), GITHUB_REPOSITORY e RUNNER_TEMP.
set -euo pipefail

dono="${GITHUB_REPOSITORY%%/*}"
servico="${GITHUB_REPOSITORY#*/}"
pacote="${servico,,}"
arquivo="${RUNNER_TEMP:-/tmp}/versao-no-ar.yaml"

desiste() {
  echo "::warning::Nenhuma imagem apagada: $1"
  exit 0
}

[[ "$MANTER" =~ ^[1-9][0-9]*$ ]] || { echo "::error::manter precisa ser um número maior que zero."; exit 1; }

# baixa <token> <caminho na API>: grava em $arquivo e devolve o código HTTP.
baixa() {
  curl -sS -o "$arquivo" -w '%{http_code}' -H "Authorization: Bearer $1" \
    -H "Accept: application/vnd.github.raw+json" \
    "https://api.github.com/repos/FWesleycosta/$2" || true
}

# le <token> <repo> <arquivo> <branch> <campo>: põe a tag em $no_ar. Devolve 1
# quando o arquivo não existe. O GitHub também responde 404 para repositório
# que o token não lê; por isso o 404 só vale depois de ler o repositório.
no_ar=
le() {
  local codigo
  codigo=$(baixa "$1" "$2/contents/$3?ref=$4")
  if [ "$codigo" = 404 ]; then
    codigo=$(baixa "$1" "$2")
    [ "$codigo" = 200 ] || desiste "o token não lê o repositório $2 (HTTP $codigo)."
    return 1
  fi
  [ "$codigo" = 200 ] || desiste "não consegui ler $3 no $2 (HTTP $codigo)."
  no_ar=$(yq "$5" "$arquivo") || desiste "$3 no $2 não é um YAML válido."
  [ -n "$no_ar" ] && [ "$no_ar" != null ] || desiste "$3 no $2 não diz a versão no ar."
}

if ! le "$GH_TOKEN" kratix-pedidos "pedidos/pedidos/servico-${servico}.yaml" main .spec.versao &&
  ! le "$TOKEN_GITOPS" homelab-gitops "servicos/${servico}/kustomization.yaml" develop '.images[0].newTag'; then
  echo "::notice::O serviço ainda não foi publicado: só valem as ${MANTER} imagens mais novas."
fi

versoes=$(gh api --paginate "users/${dono}/packages/container/${pacote}/versions?per_page=100" |
  jq -s 'add // [] | sort_by(.created_at) | reverse
    | map({id, criada: .created_at, tags: (.metadata.container.tags // [])})')

if [ -n "$no_ar" ] &&
  ! jq -e --arg t "$no_ar" 'any(.[]; .tags | index($t))' <<< "$versoes" > /dev/null; then
  desiste "a versão no ar, ${no_ar}, não está no ghcr.io. Publique uma que exista."
fi

apagar=$(jq -r --arg t "$no_ar" --argjson n "$MANTER" \
  '.[$n:][] | select(.tags | index($t) | not) | "\(.id) \(.criada) \(.tags | join(","))"' <<< "$versoes")

echo "Versão no ar: ${no_ar:-nenhuma}. Imagens no ghcr.io: $(jq length <<< "$versoes")."
if [ -z "$apagar" ]; then
  echo "Nada a apagar."
  exit 0
fi
while read -r id criada tags; do
  if [ "$SIMULAR" = true ]; then
    echo "Apagaria ${tags:-sem tag} (${criada})."
  else
    gh api --method DELETE "users/${dono}/packages/container/${pacote}/versions/${id}" < /dev/null
    echo "Apagada ${tags:-sem tag} (${criada})."
  fi
done <<< "$apagar"
