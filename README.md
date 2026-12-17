# Reusable GitHub Actions Workflows

[![Maintenance](https://img.shields.io/badge/Maintained%3F-yes-green.svg)](https://GitHub.com/Naereen/StrapDown.js/graphs/commit-activity)
[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](https://lbesson.mit-license.org/)
[![Terraform](https://img.shields.io/badge/Terraform-v1.7.5+-623CE4?logo=terraform)](https://img.shields.io/badge/Terraform-v1.0.0+-623CE4?logo=terraform)
[![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-v2+-2088FF?logo=github)](https://img.shields.io/badge/GitHub%20Actions-v2+-2088FF?logo=github)
[![Trivy](https://img.shields.io/badge/Trivy-v0.19.2+-35495E?logo=trivy)](https://img.shields.io/badge/Trivy-v0.19.2+-35495E?logo=trivy)

This repository contains a collection of reusable GitHub Actions workflows for automating CI/CD processes with Docker, ECR, Terraform, and security scanning with Trivy.

## Workflows

### Build and Push

File: `build-push-scan.yml`

This workflow is responsible for building, pushing, and scanning a Docker image. It checks if the ECR repository exists, logs in, builds the image, pushes it to ECR, and saves the image name as an artifact.

### ECR Repository Management

File: `create-repository-elastic-container-registry.yml`

This workflow manages ECR repositories using Terraform. It initializes Terraform, configures AWS credentials, plans, and applies changes to the ECR repository.

### Terraform Resources

File: `create-resources-with-terraform.yml`

This workflow deploys infrastructure using Terraform. It configures AWS credentials and the SSH deploy key, initializes Terraform with the S3 backend, and runs plan and apply in the given working directory.

### Trivy Scan

File: `trivy.yml`

This workflow scans Docker images for vulnerabilities using Trivy. It downloads the Docker image name, configures AWS credentials, logs into ECR, and runs the scan with Trivy.

### SonarQube Scan

File: `sonarqube.yml`

This workflow scans code quality using SonarQube. It configures the SonarQube scanner, runs the scan, and sends the results to SonarQube.

### Create Pull Request

File: `create-pull-request.yml`

This workflow creates a pull request from the current branch to the given destination branch, using the GitHub CLI. The branch name must follow the `<task-id>/<summary>` format (for example, `TL-100/create-post-api`), and the caller must grant `pull-requests: write`.

### Validate Catalog

File: `validar-catalogo.yml`

This workflow checks the repository's Backstage catalog entities against the naming standard (`docs/padroes/nomenclatura.md` in homelab-gitops): required fields, owner is a team, system and domain exist, and type, lifecycle and tags come from the allowed lists. The format rules live in `catalogo/schema.json` and the cross-entity rules in `catalogo/validar.py`. Callers use `@main`, so a rule change reaches every repository at once. Outside the `backstage` repository, the caller must pass `CATALOGO_TOKEN`, a read-only token for the contents of `FWesleycosta/backstage`. Private repositories pass `runs-on: self-hosted`.

The same job has a step named `Dono no padrão` (`catalogo/codeowners.py`): when the repository has a `CODEOWNERS` file, its `*` line must list exactly the people of the Component's `spec.owner`, by GitHub login. For a group owner these are the users with the group in `spec.memberOf` plus the group's `spec.members`; a team with nobody falls back to its parent team. GitHub teams are not used because the repositories live in a personal account. A repository without `CODEOWNERS` passes with a notice.

### Validate Pull Request Title

File: `validar-titulo.yml`

This workflow checks that the pull request title follows Conventional Commits as defined in the padrao-git skill: `<type>(<scope>)!: <description>`, with one of the types feat, fix, docs, style, refactor, perf, test, build, ci, chore or revert, a lowercase scope, and a description that starts in lowercase, has no trailing period and has at most 72 characters. With squash merges the title becomes the commit message, so this keeps the history and the CHANGELOG consistent. The caller should listen to `pull_request` with the `edited` type, so fixing the title runs the check again. The check is named `<job> / Título no padrão`. Private repositories pass `runs-on: self-hosted`.

### Service Template Pipelines

Files: `.github/actions/entrega/action.yml`, `.github/actions/limpeza/action.yml`, `tag-e-release.yml`, `preview.yml`

The logic of the pipelines of the `criar-servico` template lives here, so a fix reaches every service without a pull request; the service repository keeps short callers that use `@main`. `entrega` is a composite action, not a reusable workflow, so the service job keeps the name `Testes e imagem`, the required check of `develop` and `main`: it runs lint, tests, the image build, the Trivy scan (CRITICAL and HIGH with a fix block the merge) and, outside pull requests, publishes `ghcr.io/<owner>/<repo>:sha-<commit>`. `limpeza` is a composite action that deletes old images from ghcr.io: it keeps the `manter` newest versions (default 10) and the one in production, read from `pedidos/pedidos/servico-<repo>.yaml` in `FWesleycosta/kratix-pedidos` or from `servicos/<repo>/kustomization.yaml` in `FWesleycosta/homelab-gitops`. If it cannot tell which version is in production, it deletes nothing and ends green with a warning. The caller grants `packages: write` and passes `CATALOGO_TOKEN` as `token-gitops`; `simular: true` only lists what would go. Repositories outside the template pass `arquivo-gitops`, the `homelab-gitops` file with the version in production. `tag-e-release.yml` creates the annotated tag and the GitHub Release when a `release/vX.Y.Z` or `hotfix/vX.Y.Z` pull request is merged into `main`. `preview.yml` runs the per-pull-request environment behind the `preview` label; the caller keeps the `concurrency` block, because the same group in both files would deadlock. To protect the single worker, at most `limite` previews (default 3) stay open per service: the oldest pull requests keep the slots, and a newer one loses the label and gets a comment, so Argo CD never creates its Application. The preview uses the production manifests: for a service requested from Kratix, it takes `pedidos/pedidos/servico-<repo>.yaml` from `FWesleycosta/kratix-pedidos`, swaps the name and the image, drops the database and the bucket, and runs the render script of the `servico` Promise read from `FWesleycosta/homelab-gitops` (the caller must pass `CATALOGO_TOKEN`); for a service with its own manifests, it builds `deploy/`. Each preview namespace gets a ResourceQuota (4 pods, 500m CPU and 256Mi memory requested, 512Mi memory limit) and a LimitRange with defaults for containers without `resources`.

### Template Up to Date

File: `modelo-em-dia.yml`

This workflow compares the service's managed files (the workflows and pull request template from the template's `base/.github`, plus the language's `.github/dependabot.yml`) with the `criar-servico` template in `FWesleycosta/backstage` (`develop` by default), using `modelo/comparar.py`. When they differ, it opens or updates an issue labeled `modelo-em-dia` with the diff and a one-line command that downloads the new files from the run artifact; when they match, it closes the issue. It only detects: the `GITHUB_TOKEN` cannot change `.github/workflows/`, and a pull request it opened would not run the required checks. It also manages `.github/CODEOWNERS`, computed from the Component owner in `catalog/entities.yaml` with the same rule as `catalogo/codeowners.py` (compared by the people on the `*` line, so a hand-written file with the same people is up to date). When it changes, the team changed, and the issue adds the `gh api` commands that set the review rule on the `develop` and `main` protection: 1 code-owner approval with 2 or more people, none with 1. The `GITHUB_TOKEN` cannot read or change that part of the protection, so someone with admin runs them. Paths listed in `.github/modelo-ignorar` are skipped. The caller grants `contents: read` and `issues: write` and passes `CATALOGO_TOKEN`.

### Image in Production

File: `imagem-no-ar.yml`

This workflow scans, with Trivy, the image that is running in production: it reads the image and tag from the service request, `pedidos/pedidos/servico-<repo>.yaml` in `FWesleycosta/kratix-pedidos`, or, without a request, from `servicos/<repo>/kustomization.yaml` in `FWesleycosta/homelab-gitops`, and uploads the SARIF to the repository's code scanning under the category `imagem-no-ar`. Only CRITICAL and HIGH findings that have a published fix become alerts, the same bar as the pull request scan in the service template. Each upload replaces the previous one of that category, so a finding that disappears is marked fixed. A service that was never published ends green with a notice. The caller runs it on a weekly `schedule` and on `workflow_dispatch`, grants `contents: read`, `packages: read` and `security-events: write`, and passes `CATALOGO_TOKEN`, which must also read the contents of `homelab-gitops`. The service page in the portal reads the open alerts of this category.

### Kratix Promise Images

Files: `imagem-promises.yml`, `.github/actions/promises-alteradas/action.yml`

This workflow builds the pipeline images of the Kratix Promises from a single Dockerfile in the Promises folder (`pasta`). Each `<promise>/workflows/resource/configure/<pipeline>/<promise>-pipeline` folder is a build context, with the shared `comum/` folder as a second one named `comum`, and becomes `ghcr.io/<owner>/<promise>-pipeline`, tagged `sha-<commit>` and with the branch name. Only the Promises that changed are built; a change in the Dockerfile or in `comum/`, or a `workflow_dispatch`, builds all of them. Pull requests build without publishing. The caller keeps the `concurrency` block, grants `packages: write` and passes the runner labels as JSON in `runs-on`.

## Usage

To use the workflows, add the following code to your main workflow:

```yaml
jobs:
  build-push-scan:
    uses: FWesleycosta/Reusable-Actions/.github/workflows/build-push-scan.yml@v1.2.0
    secrets:
      AWS_SECRET_ACCESS_KEY: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
      AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID }}
      AWS_REGION: ${{ secrets.AWS_REGION }}
      ECR_REPOSITORY: ${{ secrets.ECR_REPOSITORY }}

  create-repository-elastic-container-registry:
    uses: FWesleycosta/Reusable-Actions/.github/workflows/create-repository-elastic-container-registry.yml@v1.2.0
    secrets:
      AWS_SECRET_ACCESS_KEY: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
      AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID }}
      AWS_REGION: ${{ secrets.AWS_REGION }}
      ECR_REPOSITORY: ${{ secrets.ECR_REPOSITORY }}
      WORKING_DIRECTORY: ${{ secrets.WORKING_DIRECTORY }}
      DEPLOY_KEY: ${{ secrets.DEPLOY_KEY }}
      TF_BACKEND_KEY: ${{ secrets.TF_BACKEND_KEY }}
      TF_BACKEND_REGION: ${{ secrets.TF_BACKEND_REGION }}
      TF_BACKEND_BUCKET: ${{ secrets.TF_BACKEND_BUCKET }}

  create-resources-with-terraform:
    uses: FWesleycosta/Reusable-Actions/.github/workflows/create-resources-with-terraform.yml@v1.2.0
    with:
      environment: 'Development' # change to 'Production' for production
    secrets:
      AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID_PRD }}
      AWS_REGION: ${{ secrets.AWS_REGION }}
      AWS_SECRET_ACCESS_KEY: ${{ secrets.AWS_SECRET_ACCESS_KEY_PRD }}
      DEPLOY_KEY: ${{ secrets.DEPLOY_KEY }}
      WORKING_DIRECTORY: ${{ secrets.WORKING_DIRECTORY }}
      TF_BACKEND_KEY: ${{ secrets.TF_BACKEND_KEY }}
      TF_BACKEND_REGION: ${{ secrets.TF_BACKEND_REGION }}
      TF_BACKEND_BUCKET: ${{ secrets.PROD_TF_BACKEND_BUCKET }}

  trivy-scan:
    uses: FWesleycosta/Reusable-Actions/.github/workflows/trivy.yml@v1.2.0
    secrets:
      AWS_SECRET_ACCESS_KEY: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
      AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID }}
      AWS_REGION: ${{ secrets.AWS_REGION }}

  sonarqube-scan:
    uses: FWesleycosta/Reusable-Actions/.github/workflows/sonarqube.yml@v1.2.0
    secrets:
      SONAR_TOKEN: ${{ secrets.SONARQUBE_TOKEN }}
      SONAR_HOST_URL: ${{ secrets.SONARQUBE_URL }}

  create-pull-request:
    uses: FWesleycosta/Reusable-Actions/.github/workflows/create-pull-request.yml@v1.2.0
    permissions:
      contents: read
      pull-requests: write
    with:
      destination-branch: 'develop'

  validar-catalogo:
    uses: FWesleycosta/Reusable-Actions/.github/workflows/validar-catalogo.yml@main
    secrets:
      CATALOGO_TOKEN: ${{ secrets.CATALOGO_TOKEN }}

  titulo:
    uses: FWesleycosta/Reusable-Actions/.github/workflows/validar-titulo.yml@main
```

