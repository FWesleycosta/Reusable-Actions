#!/usr/bin/env bash
# Apaga do ghcr.io as imagens antigas do serviço, sem tocar na que está no ar.
#
# Guarda as MANTER versões mais novas e, fora delas, a versão no ar. Na dúvida
# sobre qual está no ar, não apaga nada e termina com um aviso: imagem a mais
# só ocupa espaço, e imagem a menos deixa o Pod sem subir.
#
# Só usa curl e jq, que existem no runner do GitHub e no do homelab.
#
# Variáveis: GH_TOKEN (packages: write), ARQUIVO_GITOPS (opcional) e
# TOKEN_GITOPS (lê o homelab-gitops, só com o ARQUIVO_GITOPS), MANTER,
# SIMULAR (true = só lista), GITHUB_REPOSITORY e RUNNER_TEMP.
set -euo pipefail

api=https://api.github.com
dono="${GITHUB_REPOSITORY%%/*}"
servico="${GITHUB_REPOSITORY#*/}"
pacote="$api/users/${dono}/packages/container/${servico,,}/versions"
resposta="${RUNNER_TEMP:-/tmp}/limpeza-resposta"

desiste() {
  echo "::warning::Nenhuma imagem apagada: $1"
  exit 0
}

[[ "$MANTER" =~ ^[1-9][0-9]*$ ]] || { echo "::error::manter precisa ser um número maior que zero."; exit 1; }

# pede <token> <url> [opções do curl]: grava em $resposta e diz o código HTTP.
pede() {
  local token="$1" url="$2"
  shift 2
  curl -sS -o "$resposta" -w '%{http_code}' -H "Authorization: Bearer $token" "$@" "$url" || true
}

# le <token> <repo> <arquivo> <branch> <campo>: põe a tag em $no_ar. Devolve 1
# quando o arquivo não existe. O GitHub também responde 404 para repositório
# que o token não lê; por isso o 404 só vale depois de ler o repositório.
# O campo precisa aparecer uma vez só: com duas imagens, não dá para saber.
no_ar=
le() {
  local codigo valores
  codigo=$(pede "$1" "$api/repos/FWesleycosta/$2/contents/$3?ref=$4" -H "Accept: application/vnd.github.raw+json")
  if [ "$codigo" = 404 ]; then
    codigo=$(pede "$1" "$api/repos/FWesleycosta/$2")
    [ "$codigo" = 200 ] || desiste "o token não lê o repositório $2 (HTTP $codigo)."
    return 1
  fi
  [ "$codigo" = 200 ] || desiste "não consegui ler $3 no $2 (HTTP $codigo)."
  valores=$(sed -nE "s/^ +$5: *[\"']?([A-Za-z0-9_][A-Za-z0-9_.-]*)[\"']? *(#.*)?\r?\$/\1/p" "$resposta")
  if [ -z "$valores" ] || [ "$(wc -l <<< "$valores")" -ne 1 ]; then
    desiste "$3 no $2 não diz qual é a versão no ar ($5)."
  fi
  no_ar="$valores"
}

if [ -n "${ARQUIVO_GITOPS:-}" ]; then
  [ -n "${TOKEN_GITOPS:-}" ] || desiste "o arquivo-gitops precisa do token-gitops, que lê o homelab-gitops."
  le "$TOKEN_GITOPS" homelab-gitops "$ARQUIVO_GITOPS" develop newTag ||
    desiste "$ARQUIVO_GITOPS não existe no homelab-gitops."
else
  # Sem pedido, pode ser um serviço novo com o PR do pedido aberto ou um pedido
  # que mudou de pasta: não dá para saber.
  pedido="pedidos/pedidos/servico-${servico}.yaml"
  le "$GH_TOKEN" kratix-pedidos "$pedido" main versao ||
    desiste "não há $pedido no kratix-pedidos, que diz a versão no ar. Num serviço ainda não publicado, é o esperado."
fi

versoes='[]'
pagina=1
while :; do
  codigo=$(pede "$GH_TOKEN" "${pacote}?per_page=100&page=${pagina}" -H "Accept: application/vnd.github+json")
  [ "$codigo" = 200 ] || desiste "não consegui listar as imagens (HTTP $codigo)."
  versoes=$(jq -c --argjson antes "$versoes" \
    '$antes + map({id, criada: .created_at, tags: (.metadata.container.tags // [])})' "$resposta")
  [ "$(jq length "$resposta" | tr -d '\r')" -eq 100 ] || break
  pagina=$((pagina + 1))
done

if ! jq -e --arg t "$no_ar" 'any(.[]; .tags | index($t))' <<< "$versoes" > /dev/null; then
  desiste "a versão no ar, ${no_ar}, não está no ghcr.io. Publique uma que exista."
fi

apagar=$(jq -r --arg t "$no_ar" --argjson n "$MANTER" \
  'sort_by(.criada) | reverse | .[$n:][] | select(.tags | index($t) | not)
    | "\(.id) \(.criada) \(.tags | join(","))"' <<< "$versoes" | tr -d '\r')

echo "Versão no ar: ${no_ar}. Imagens no ghcr.io: $(jq length <<< "$versoes" | tr -d '\r')."
if [ -z "$apagar" ]; then
  echo "Nada a apagar."
  exit 0
fi
while read -r id criada tags; do
  if [ "$SIMULAR" = true ]; then
    echo "Apagaria ${tags:-sem tag} (${criada})."
    continue
  fi
  codigo=$(pede "$GH_TOKEN" "${pacote}/${id}" -X DELETE < /dev/null)
  if [ "$codigo" = 204 ]; then
    echo "Apagada ${tags:-sem tag} (${criada})."
  else
    echo "::warning::Não consegui apagar ${tags:-sem tag} (HTTP ${codigo})."
  fi
done <<< "$apagar"
