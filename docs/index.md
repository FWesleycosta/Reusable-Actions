# Workflows reutilizáveis

Esteiras prontas do GitHub Actions que os repositórios chamam em vez de copiar. Esta página mostra o que existe, como chamar cada peça, qual versão usar e o que é preciso passar na chamada.

Todo repositório de código precisa das mesmas rotinas automáticas: testar o que mudou, montar o pacote que vai para produção, procurar falhas de segurança e conferir se os nomes seguem o padrão. Se cada repositório guardasse a sua cópia dessas rotinas, uma correção teria de ser repetida em todos eles.

Este projeto guarda as rotinas em um só lugar. Cada repositório fica com uma chamada de poucas linhas, e a correção é feita uma vez, aqui. Quem mantém é o time plataforma.

- Quero saber o que existe: [O que tem aqui](#o-que-tem-aqui)
- Quero chamar uma peça: [Como chamar](#como-chamar)
- Não sei qual versão usar: [Qual tag usar](#qual-tag-usar)
- Deu erro de permissão ou faltou um secret: [O que passar na chamada](#o-que-passar-na-chamada)
- Uso um workflow de 2024: [Workflows antigos](#workflows-antigos)

## O que tem aqui

São dez peças em uso: sete workflows reutilizáveis e três actions compostas.

Um workflow reutilizável é um trabalho completo que roda sozinho, como um serviço que você contrata pronto. Uma action composta é um passo que entra em um trabalho seu, como uma ferramenta emprestada. A diferença na hora de chamar está em [Como chamar](#como-chamar).

Alguns termos aparecem nas tabelas. PR é o pull request, o pedido de revisão de uma mudança. Imagem é o pacote do serviço pronto para rodar, e o ghcr.io é o registro de imagens do GitHub. O Trivy é a ferramenta que procura falhas de segurança conhecidas. O catálogo é a lista de projetos, times e sistemas do Backstage, o portal de desenvolvimento.

Tabela: Workflows reutilizáveis em uso

| Peça | O que entrega |
| --- | --- |
| [validar-catalogo.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/validar-catalogo.yml) | Confere as entidades do catálogo contra o padrão de nomes e se o `CODEOWNERS`, o arquivo que diz quem revisa o repositório, lista as pessoas do time dono. O check se chama "Catálogo no padrão". |
| [validar-titulo.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/validar-titulo.yml) | Confere se o título do PR segue o formato `<tipo>(<escopo>): <descrição>`, do Conventional Commits. O check se chama "Título no padrão". |
| [tag-e-release.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/tag-e-release.yml) | Cria a tag `vX.Y.Z` e a Release do GitHub quando o PR de uma branch `release/vX.Y.Z` ou `hotfix/vX.Y.Z` é mesclado. |
| [preview.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/preview.yml) | Para o PR com o rótulo `preview`, publica a imagem e grava os manifests do ambiente temporário na branch `ambiente/pr-<n>`. Apaga a branch quando o PR fecha ou perde o rótulo. |
| [modelo-em-dia.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/modelo-em-dia.yml) | Compara os arquivos de esteira do serviço com o modelo `criar-servico` e abre, atualiza ou fecha a issue `modelo-em-dia`. Só detecta: não altera nenhum arquivo. |
| [imagem-no-ar.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/imagem-no-ar.yml) | Analisa com o Trivy a imagem que está em produção e envia as falhas que já têm correção ao code scanning do repositório, na categoria `imagem-no-ar`. |
| [imagem-promises.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/imagem-promises.yml) | Monta uma imagem para cada Promise do Kratix que mudou e publica em `ghcr.io/<dono>/<promise>-pipeline`. No PR, só monta, sem publicar. |

Tabela: Actions compostas em uso

| Peça | O que entrega |
| --- | --- |
| [entrega](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/actions/entrega/action.yml) | Roda o lint e os testes, monta a imagem e a analisa com o Trivy. Falha CRITICAL ou HIGH que já tem correção faz o passo falhar. Fora do PR, publica `ghcr.io/<dono>/<repo>:sha-<commit>`. |
| [limpeza](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/actions/limpeza/action.yml) | Apaga do ghcr.io as imagens antigas do serviço. Guarda as mais novas (10, por padrão) e a que está em produção. Se não souber qual está em produção, não apaga nada. |
| [promises-alteradas](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/actions/promises-alteradas/action.yml) | Lista as Promises do Kratix que mudaram desde um commit. Quem a usa é o `imagem-promises.yml`. |

Há também seis workflows de 2024, listados à parte em [Workflows antigos](#workflows-antigos).

Fonte: o bloco `on.workflow_call` e o comentário do topo de cada arquivo em `.github/workflows/`, e o `action.yml` de cada pasta em `.github/actions/`.

## Como chamar

Um workflow reutilizável entra no lugar de um job inteiro. Uma action composta entra como um passo dentro de um job seu. Nos dois casos, a chamada é uma linha `uses:` com o caminho da peça e a tag.

### Workflow reutilizável

O `uses:` fica no nível do job, sem `runs-on` nem `steps`: a máquina e os passos são definidos pelo workflow chamado. Os parâmetros vão em `with:`, e os secrets, em `secrets:`.

Exemplo com o `validar-titulo.yml`, que não pede parâmetro nem secret:

```yaml
on:
  pull_request:
    types: [opened, edited, reopened, synchronize]
    branches: [develop, main]

jobs:
  titulo:
    uses: FWesleycosta/Reusable-Actions/.github/workflows/validar-titulo.yml@v1.18.0
```

Para funcionar:

- O gatilho precisa ser `pull_request`. O workflow lê o título do PR no evento; com outro gatilho, o título chega vazio e o check falha.
- O tipo `edited` faz o check rodar de novo quando alguém corrige o título, sem commit novo.
- O check aparece como `titulo / Título no padrão`: o nome do seu job, uma barra e o nome do job do workflow. É esse o nome que vai na proteção da branch.
- Repositório privado passa `runs-on: self-hosted` em `with:`. O padrão é `ubuntu-24.04`.

### Action composta

O `uses:` fica dentro de `steps:`. O job é seu: você escolhe o nome, a máquina e as permissões.

Exemplo com a `entrega`:

```yaml
jobs:
  imagem:
    name: Testes e imagem
    runs-on: ubuntu-24.04
    permissions:
      contents: read
      packages: write
    steps:
      - uses: FWesleycosta/Reusable-Actions/.github/actions/entrega@v1.18.0
```

Para funcionar:

- O job precisa de `contents: read` e `packages: write`.
- O repositório precisa de um `Dockerfile` na raiz com os estágios `lint` e `teste`. A action monta os dois antes da imagem, e o passo falha se um deles não existir.
- Não ponha um passo de checkout antes: a action já baixa o código.

A `entrega` foi feita como action para o job continuar se chamando `Testes e imagem`, que é o check obrigatório da `develop` e da `main` nos serviços. Em um workflow reutilizável, o nome viraria `<job> / Testes e imagem`, e a proteção das branches teria de mudar.

### Exemplo das outras peças

Nove das dez peças trazem o exemplo de chamada no comentário do topo do arquivo. A `promises-alteradas` não traz. Esses exemplos usam `@main` ou uma tag antiga: ao copiar, troque pela tag atual, como explica [Qual tag usar](#qual-tag-usar).

Fonte: `.github/workflows/validar-titulo.yml`, `.github/workflows/titulo.yml` e `.github/actions/entrega/action.yml`.

## Qual tag usar

Chame sempre por tag, como `@v1.18.0`. A tag funciona como a edição datada de um contrato: o que você chamou não muda até você trocar o número.

Com a tag, o arquivo de quem chama diz qual versão está em uso, e o Dependabot abre um PR quando sai uma versão nova. A mudança só entra depois que você aceita esse PR.

As versões e o que mudou em cada uma estão no [CHANGELOG.md](https://github.com/FWesleycosta/Reusable-Actions/blob/main/CHANGELOG.md).

### Situação atual

Hoje o modelo `criar-servico` e quase todos os repositórios ainda chamam com `@main`. Quem chama assim recebe qualquer mudança deste repositório na hora, sem PR.

### Peças com uma segunda referência

Em três peças, a tag do `uses:` não fixa tudo, porque elas buscam outra parte deste repositório enquanto rodam.

Tabela: Peças que buscam outra parte deste repositório

| Peça | O que busca | De onde | Como fixar |
| --- | --- | --- | --- |
| `validar-catalogo.yml` | A pasta `catalogo/`, com as regras | Parâmetro `versao`, com padrão `main` | Passe a tag em `versao` |
| `modelo-em-dia.yml` | As pastas `modelo/` e `catalogo/` | Parâmetro `versao`, com padrão `main` | Passe a tag em `versao` |
| `imagem-promises.yml` | A action `promises-alteradas` | `@main`, escrito no próprio arquivo | Quem chama não consegue fixar |

Exemplo com o `validar-catalogo.yml`, com a mesma tag nos dois lugares:

```yaml
jobs:
  catalogo:
    uses: FWesleycosta/Reusable-Actions/.github/workflows/validar-catalogo.yml@v1.18.0
    with:
      versao: v1.18.0
    secrets:
      CATALOGO_TOKEN: ${{ secrets.CATALOGO_TOKEN }}
```

O Dependabot só troca a tag do `uses:`. A do `versao` precisa ser atualizada à mão.

**Atenção:** no `imagem-promises.yml`, a lista das Promises alteradas sempre vem da `main`, mesmo quando a chamada usa uma tag.

Fonte: `.github/workflows/validar-catalogo.yml` (parâmetro `versao` e passo "Baixar as regras"), `.github/workflows/modelo-em-dia.yml` (parâmetro `versao` e passo "Baixar o comparador") e `.github/workflows/imagem-promises.yml` (passo "Lista as Promises alteradas").

## O que passar na chamada

Cada peça pede permissões, e algumas pedem um secret. Permissão é o que o job pode fazer no repositório, como um crachá: a peça só entra onde o crachá do seu job abre. Secret é um valor guardado nas configurações do repositório, como um token, que não aparece no código.

As permissões vão no bloco `permissions:` do job que chama. O secret vai em `secrets:` nos workflows e em `with:` nas actions.

Tabela: Permissões, secrets e exigências de cada peça

| Peça | Permissões do job | Secret ou token | Outras exigências |
| --- | --- | --- | --- |
| `validar-catalogo.yml` | `contents: read` | `CATALOGO_TOKEN`, menos no repositório `backstage` | Nenhuma |
| `validar-titulo.yml` | Nenhuma | Nenhum | Gatilho `pull_request` |
| `tag-e-release.yml` | `contents: write` | Nenhum | Gatilho `pull_request` com o tipo `closed` |
| `preview.yml` | `contents: write`, `issues: write`, `packages: write`, `pull-requests: write` | `CATALOGO_TOKEN`, só nos serviços pedidos ao Kratix (sem a pasta `deploy/`) | `Dockerfile` com o estágio `teste`; bloco `concurrency` em quem chama |
| `modelo-em-dia.yml` | `contents: read`, `issues: write` | `CATALOGO_TOKEN` | Nenhuma |
| `imagem-no-ar.yml` | `contents: read`, `packages: read`, `security-events: write` | `CATALOGO_TOKEN` | Nenhuma |
| `imagem-promises.yml` | `contents: read`, `packages: write` | Nenhum | Parâmetro `pasta`; bloco `concurrency` em quem chama |
| `entrega` | `contents: read`, `packages: write` | Nenhum | `Dockerfile` com os estágios `lint` e `teste` |
| `limpeza` | `packages: write` | `CATALOGO_TOKEN`, no parâmetro `token-gitops` | Nenhuma |
| `promises-alteradas` | Nenhuma | Nenhum | Parâmetro `pasta`; código já baixado, com `fetch-depth: 0` |

Os parâmetros opcionais e os valores padrão estão no bloco `inputs` de cada arquivo. Os links estão em [O que tem aqui](#o-que-tem-aqui).

### O que o CATALOGO_TOKEN precisa ler

O `CATALOGO_TOKEN` é um token só de leitura do conteúdo de dois repositórios. Cada peça usa um deles:

- `FWesleycosta/backstage`: `validar-catalogo.yml` e `modelo-em-dia.yml`.
- `FWesleycosta/homelab-gitops`: `preview.yml`, `imagem-no-ar.yml` e `limpeza`.

### Exemplo com permissões, secret e concurrency

Chamada do `preview.yml`, a peça que mais pede:

```yaml
on:
  pull_request:
    types: [opened, synchronize, reopened, labeled, unlabeled, closed]
  workflow_dispatch:
concurrency:
  group: preview-${{ github.event.number || github.run_id }}
  cancel-in-progress: true
jobs:
  preview:
    uses: FWesleycosta/Reusable-Actions/.github/workflows/preview.yml@v1.18.0
    permissions:
      contents: write
      issues: write
      packages: write
      pull-requests: write
    secrets:
      CATALOGO_TOKEN: ${{ secrets.CATALOGO_TOKEN }}
```

**Atenção:** o bloco `concurrency` fica só em quem chama. Repetido no workflow chamado com o mesmo grupo, uma execução esperaria a outra para sempre.

### Mensagens de quando falta o token

Tabela: Mensagens de erro ligadas ao CATALOGO_TOKEN

| Peça | Mensagem | O que fazer |
| --- | --- | --- |
| `validar-catalogo.yml` | "Falta o secret CATALOGO_TOKEN para ler o catalog/entities.yaml do backstage." | Passe o secret na chamada |
| `preview.yml` | "O preview.yml deste repositório não passa o secret CATALOGO_TOKEN" | Passe o secret na chamada |
| `preview.yml` e `imagem-no-ar.yml` | "O CATALOGO_TOKEN precisa ler o homelab-gitops." | Dê ao token a leitura do `homelab-gitops` |
| `limpeza` | "Nenhuma imagem apagada: o token não lê o repositório homelab-gitops" | Dê ao token a leitura do `homelab-gitops`. O job termina verde, só com o aviso |

Fonte: os blocos `permissions`, `secrets` e `inputs` de cada arquivo em `.github/workflows/`, os arquivos `action.yml` de `.github/actions/` e o `.github/actions/limpeza/limpar.sh`.

## Workflows antigos

Seis workflows são de 2024 e ficam à parte das peças em uso. Não encontramos quem os chame, e eles não são a opção recomendada.

Quatro deles foram escritos para a AWS: guardam a imagem no ECR, o registro de imagens da AWS, ou aplicam a infraestrutura com o Terraform, a ferramenta que cria infraestrutura a partir de arquivos de código.

Tabela: Workflows de 2024

| Workflow | O que faz | O que saber antes de usar |
| --- | --- | --- |
| [build-push-scan.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/build-push-scan.yml) | Monta a imagem, publica no ECR e guarda o nome dela no artefato `image-name`. | Apesar do nome, não analisa a imagem. Se o repositório do ECR não for encontrado, pula os passos seguintes e termina verde, sem publicar. |
| [trivy.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/trivy.yml) | Lê o artefato `image-name` e analisa a imagem com o Trivy 0.41.0. | O resultado só aparece no log: o comando não traz opção que faça o job falhar. Sem o artefato, termina verde sem analisar. |
| [sonarqube.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/sonarqube.yml) | Envia o código ao SonarQube e espera o resultado do Quality Gate. | Roda sempre em runner próprio (`self-hosted`), sem parâmetro para trocar. |
| [create-repository-elastic-container-registry.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/create-repository-elastic-container-registry.yml) | Cria o repositório do ECR com o Terraform 1.7.5. | Aplica com `-auto-approve`, sem pausa para alguém conferir o plano. |
| [create-resources-with-terraform.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/create-resources-with-terraform.yml) | Aplica o Terraform da pasta informada, no ambiente do parâmetro `environment`. | Aplica com `-auto-approve`. Não tem passo que instale o Terraform: usa o que houver no runner. |
| [create-pull-request.yml](https://github.com/FWesleycosta/Reusable-Actions/blob/main/.github/workflows/create-pull-request.yml) | Abre o PR da branch atual para a branch de destino. | A branch precisa se chamar `<id-da-tarefa>/<resumo>`, como `TL-100/create-post-api`, e o job precisa de `pull-requests: write`. |

O exemplo de chamada dos seis está na seção Usage do [README.md](https://github.com/FWesleycosta/Reusable-Actions/blob/main/README.md).

Fonte: os seis arquivos da tabela, em `.github/workflows/`, e o `CHANGELOG.md` (versões 1.0.0 e 1.2.0).
