# Reusable-Terraform : Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.20.0] - 2026-12-30

### Changed
- `.github/actions/dados-reduzidos`: a 404 from `plataforma-dados` (the token
  cannot see the repository) now fails the job and says which access is missing.
- `imagem-no-ar.yml`: `CATALOGO_TOKEN` is now optional and unused. It stays
  declared because services still pass it.
- `imagem-no-ar.yml`: a 404 for the service request only counts as "not published"
  after `kratix-pedidos` itself can be read; otherwise the job fails.
- `.github/actions/limpeza`: `token-gitops` is now optional, only needed with
  `arquivo-gitops`.
- `.github/actions/limpeza`: a service without a request in `kratix-pedidos` no
  longer has images deleted. The job ends green with a warning.

### Removed
- Direct reads of `backstage` and `homelab-gitops` in `validar-catalogo.yml`,
  `modelo-em-dia.yml`, `preview.yml` and `imagem-no-ar.yml`. `limpeza` only reads
  `homelab-gitops` when the caller passes `arquivo-gitops`.
- `imagem-no-ar.yml` and `.github/actions/limpeza`: `servicos/<repo>` in
  `homelab-gitops` is no longer read as the source of the version in production.
- `modelo-em-dia.yml`: the `modelo-ref` input, which no repository used.

## [1.19.0] - 2026-12-30

### Added
- `.github/actions/dados-reduzidos`: downloads `dados/` from the private
  `FWesleycosta/plataforma-dados` repository, a reduced copy of the catalog, the
  `criar-servico` template and the `servico` Promise render. A 404 (the token
  cannot see the repository) selects the old path; any other error, a missing part
  or a link inside the package fails the job.

### Changed
- `validar-catalogo.yml`, `modelo-em-dia.yml` and `preview.yml`: read from
  `plataforma-dados` when `CATALOGO_TOKEN` can see it, and from `backstage` or
  `homelab-gitops` otherwise. The log says which one was used. Callers do not
  change.

### Security
- `preview.yml`: Python runs isolated (`-I`), so a `venv.py` or `pathlib.py` in the
  pull request is no longer imported by a step that holds the token.

## [1.18.1] - 2026-12-29

### Added
- TechDocs: `docs/index.md`, `mkdocs.yml` and the `backstage.io/techdocs-ref`
  annotation in `catalog-info.yaml`, so the documentation shows up in
  Backstage. Documentation only: no workflow or action changes.

## [1.18.0] - 2026-12-22

### Added
- `catalogo/schema.json`: accepts the `proxmox` and `keycloak` tags.

## [1.17.0] - 2026-12-17

### Added
- `preview.yml`: runs the `servico` Promise render in Python when its `render`
  container calls `python /scripts/render.py`. The new step downloads the
  pipeline scripts, templates and `comum.py` from `homelab-gitops` (`develop`)
  with `CATALOGO_TOKEN` and installs PyYAML at the Dockerfile version in a venv.
  The shell render keeps working as before.

## [1.16.0] - 2026-12-17

### Added
- `imagem-promises.yml`: builds and publishes one image per Kratix Promise from
  a single Dockerfile, only for the Promises that changed. The shared `comum/`
  folder is a second build context. The list comes from the new composite action
  `.github/actions/promises-alteradas`.

## [1.15.0] - 2026-12-17

### Changed
- `preview.yml`: reads the `servico` Promise from `plataforma/kratix/` in
  `homelab-gitops` and, while the folder has not moved, from `kratix/`.

## [1.14.0] - 2026-12-14

### Added
- `.github/actions/limpeza`: input `arquivo-gitops`, for repositories outside
  the `criar-servico` template, says which `homelab-gitops` file has the
  version in production.

### Changed
- `.github/actions/limpeza`: needs only `curl` and `jq`, so it also runs on the
  self-hosted runner. A deletion that fails is a warning, not a failed job.

## [1.13.1] - 2026-12-14

### Fixed
- `preview.yml`: leaves out the resources of the `Servico` request (the new
  `usa` list, which replaces `banco` and `bucket`). Without this, the preview
  of a service that uses a database or a bucket would fail.

## [1.13.0] - 2026-12-14

### Added
- `.github/actions/limpeza`: composite action that deletes a service's old
  images from ghcr.io, keeping the newest ones (`manter`, default 10) and the
  one in production, however old. When it cannot tell which version is in
  production, it deletes nothing and ends with a warning.

## [1.12.0] - 2026-12-14

### Added
- `preview.yml`: services requested from Kratix (a `Servico` in
  `kratix-pedidos`, no `deploy/` in the repository) get a preview rendered by
  the script of the `servico` Promise. Their caller must pass
  `CATALOGO_TOKEN`. Services with `deploy/` work as before.
- `imagem-no-ar.yml`: reads the running version from the `Servico` request,
  falling back to `servicos/<repo>/kustomization.yaml`.

### Changed
- `.github/actions/entrega`: the summary tells how to publish in the format
  the service uses.

## [1.11.0] - 2026-12-12

### Added
- `modelo-em-dia.yml`: also manages `.github/CODEOWNERS` from the
  Component owner in the catalog; when it changes, the issue adds the
  commands that set the review rule on the branch protection.

## [1.10.0] - 2026-12-12

### Added
- `preview.yml`: at most `limite` open previews per service (input,
  default 3); a newer pull request loses the `preview` label and gets a
  comment. Each preview namespace gets a ResourceQuota and a LimitRange.

## [1.9.0] - 2026-12-12

### Added
- `.github/actions/entrega`: composite action with the logic of the
  `Entrega` pipeline of the `criar-servico` template (lint, tests, image,
  Trivy scan, publish). The service job keeps the name `Testes e imagem`.
- `tag-e-release.yml` and `preview.yml`: reusable workflows with the logic
  of the template's `Release` and `Preview` pipelines.
- `modelo-em-dia.yml` and `modelo/comparar.py`: weekly comparison of the
  service's managed files with the template; opens, updates or closes the
  issue labeled `modelo-em-dia`.

## [1.8.0] - 2026-12-12

### Added
- `imagem-no-ar.yml`: weekly Trivy scan of the image running in production
  (tag read from `homelab-gitops`), uploaded to code scanning under the
  category `imagem-no-ar`. `CATALOGO_TOKEN` must also read `homelab-gitops`.

## [1.7.0] - 2026-12-11

### Added
- `validar-catalogo.yml`: step `Dono no padrão` in the `Catálogo no padrão`
  job, backed by `catalogo/codeowners.py`. When the repository has a
  `CODEOWNERS` file, its `*` line must list the GitHub logins of the
  Component owner's people in the catalog (an empty team falls back to its
  parent). Repositories without `CODEOWNERS` pass with a notice.

## [1.6.0] - 2026-12-11

### Added
- `catalogo/schema.json`: a Template's `metadata.title` may also start with
  `Solicitar `, for access requests that need approval (for example,
  "Solicitar acesso a um time"). The `metadata.name` rule does not change.

## [1.5.0] - 2026-12-10

### Added
- `catalogo/schema.json`: Templates that grant access instead of creating
  something: `metadata.name` may start with `entrar-`, `metadata.title` with
  `Entrar `, and `spec.type` accepts `acesso`.
- `titulo.yml`: this repository's own pull requests to `develop` and `main`
  now run `validar-titulo.yml` (local path), and the ruleset `exige-titulo`
  requires the check "titulo / Título no padrão".

## [1.4.0] - 2026-12-10

### Added
- `validar-titulo.yml`: checks that the pull request title follows
  Conventional Commits (types, lowercase description, no trailing period,
  at most 72 characters).

## [1.3.1] - 2026-12-08

### Fixed
- `validar-catalogo.yml`: the checkout no longer runs `git clean`, so it keeps
  the `node_modules` that a self-hosted runner caches between jobs.

### Changed
- Pull requests to this repository now run the catalog check.

## [1.3.0] - 2026-12-08

### Added
- `validar-catalogo.yml`: checks Backstage catalog entities against the naming
  standard, with the rules in `catalogo/schema.json` and `catalogo/validar.py`.
  Callers outside the `backstage` repository pass the `CATALOGO_TOKEN` secret.

### Changed
- The catalog entry is now owned by the `plataforma` team, with a title and
  description that follow the standard.

## [1.2.0] - 2026-12-04

### Added
- `catalog-info.yaml` to register the repository in the Backstage catalog.

### Fixed
- `create-pull-request.yml` now uses the GitHub CLI instead of the archived
  `repo-sync/pull-request` action, and takes the source branch and title from
  the pushed branch. Callers must grant `pull-requests: write`.

## [1.1.0] - 2024-08-26

### Changed
- Changed workflow `create-pull-request.yml` to use variables for the pull request title and body.

## [1.0.0] - 2024-08-22

### Added
- Added `build-push-scan.yml` workflow for building, pushing, and scanning Docker images.
- Added `ecr-repository-management.yml` workflow for managing ECR repositories using Terraform.
- Added `terraform-deploy.yml` workflow for deploying lambda function using Terraform.
- Added `trivy.yml` workflow for scanning Docker images for vulnerabilities using Trivy.
- Added `sonarqube.yml` workflow for scanning code quality using SonarQube.
- Added `create-pull-request.yml` workflow for creating a pull request using the GitHub API.

### Changed
- None

### Removed
- None

