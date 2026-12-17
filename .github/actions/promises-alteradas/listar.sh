#!/usr/bin/env bash
# Lista, em JSON, as imagens de Promise do Kratix que precisam ser montadas:
# uma por pasta <promise>/workflows/resource/configure/<pipeline>/<nome>-pipeline.
#
# Variáveis: PROMISES (pasta das Promises) e BASE (commit de comparação; vazio
# ou inexistente lista todas). Roda na raiz do repositório, com o histórico.
set -euo pipefail

main() {
  local pasta itens=()
  for pasta in "$PROMISES"/*/workflows/resource/configure/*/*-pipeline; do
    [ -d "$pasta" ] || continue
    # O Dockerfile e a pasta comum/ são de todas: mudança neles monta todas.
    if mudou "$PROMISES/Dockerfile" "$PROMISES/Dockerfile.dockerignore" \
      "$PROMISES/comum" "$pasta"; then
      itens+=("{\"imagem\":\"$(basename "$pasta")\",\"pasta\":\"$pasta\"}")
    fi
  done
  (IFS=,; echo "[${itens[*]}]")
}

mudou() {
  git cat-file -e "${BASE:-}^{commit}" 2> /dev/null || return 0
  ! git diff --quiet "$BASE" HEAD -- "$@"
}

main
