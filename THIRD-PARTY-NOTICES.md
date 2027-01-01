# Third-party notices and NuGet dependency inventory

This inventory records the packages resolved for the nine projects in the [solution](Confluxor.slnx) after the foundation update. Its source is each project's restored `obj/project.assets.json` graph for `net10.0`, with licence expressions, copyright fields and packaged notice files checked against the matching local NuGet cache entries. It covers the framework-dependent restore on the macOS ARM64 reference host. Runtime-specific, self-contained and container release graphs require their own review.

Confluxor-owned material designated under Confluxor Public License 1.1 uses `LicenseRef-Confluxor-Public-1.1`; earlier valid Apache-2.0 grants are preserved. The incorporated Apache base text is `docs/legal/LICENSE-BASE.txt` (distributed as `LICENSE-BASE.txt`), not a separate grant for newly designated material. Third-party material retains its upstream terms. The table provides evidence for attribution and release review. Artifact-specific obligations remain open. The Owner waived paid external legal review; see the internal licensing and privacy review. [Project licence](LICENSE) · [Project attribution](NOTICE) · [Copyright](docs/legal/COPYRIGHT)

## Restored package inventory

V1-009 adds `Microsoft.ML.Tokenizers` 3.0.0 (MIT), Copyright Microsoft
Corporation. The Worker uses the package's .NET 8 asset for its .NET 10 target.
This asset group adds no transitive packages. Include the package's `LICENSE`
and `THIRD-PARTY-NOTICES.TXT` in applicable redistribution. The bounded GPT-OSS
frame follows OpenAI Harmony v0.0.8 (Apache-2.0). The OpenAI vocabulary is staged
separately from the Worker by the operator. Review vocabulary redistribution
terms before including it in a release artifact.
[Package metadata](https://www.nuget.org/packages/Microsoft.ML.Tokenizers/3.0.0) ·
[Harmony licence](https://github.com/openai/harmony/blob/ec7606df9e87e3d0a1fec9f50928c1e407f0c438/LICENSE)

Each row is a resolved package ID and version. **D** marks a project-level direct package reference. **T** marks a dependency reached through a package or project reference. A dash means the package version is absent for that project. The 31 resolved ID/version pairs represent 29 unique package IDs and include three direct references.

| Key | Solution project | Direct | Transitive |
| --- | --- | ---: | ---: |
| Core | `Confluxor.Core` | 0 | 0 |
| PG | `Confluxor.Persistence.PostgreSql` | 1 | 2 |
| Codex | `Confluxor.Providers.Codex` | 1 | 1 |
| Worker | `Confluxor.Worker` | 1 | 27 |
| PG tests | `Confluxor.Persistence.Tests` | 0 | 3 |
| Codex tests | `Confluxor.Providers.Codex.Tests` | 0 | 2 |
| Probe | `CodexProbe` | 0 | 0 |
| Smoke | `CodexSmokeTest` | 0 | 2 |
| Migrator | `DatabaseMigrator` | 0 | 3 |

| Package | Version | Licence expression | Core | PG | Codex | Worker | PG tests | Codex tests | Probe | Smoke | Migrator |
| --- | --- | --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Microsoft.Extensions.Configuration.Abstractions | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Configuration.Binder | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Configuration.CommandLine | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Configuration.EnvironmentVariables | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Configuration.FileExtensions | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Configuration.Json | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Configuration.UserSecrets | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Configuration | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.DependencyInjection.Abstractions | 10.0.0 | `MIT` | — | T | — | — | T | — | — | — | T |
| Microsoft.Extensions.DependencyInjection.Abstractions | 10.0.15 | `MIT` | — | — | T | T | — | T | — | T | — |
| Microsoft.Extensions.DependencyInjection | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Diagnostics.Abstractions | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Diagnostics | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.FileProviders.Abstractions | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.FileProviders.Physical | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.FileSystemGlobbing | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Hosting.Abstractions | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Hosting | 10.0.15 | `MIT` | — | — | — | D | — | — | — | — | — |
| Microsoft.Extensions.Logging.Abstractions | 10.0.0 | `MIT` | — | T | — | — | T | — | — | — | T |
| Microsoft.Extensions.Logging.Abstractions | 10.0.15 | `MIT` | — | — | D | T | — | T | — | T | — |
| Microsoft.Extensions.Logging.Configuration | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Logging.Console | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Logging.Debug | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Logging.EventLog | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Logging.EventSource | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Logging | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Options.ConfigurationExtensions | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Options | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Microsoft.Extensions.Primitives | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |
| Npgsql | 10.0.4 | `PostgreSQL` | — | D | — | — | T | — | — | — | T |
| System.Diagnostics.EventLog | 10.0.15 | `MIT` | — | — | — | T | — | — | — | — | — |

## Milestone P configuration probe and verification

The two new file-based entry points resolve the same three package versions
already inventoried above. Each reaches Npgsql 10.0.4 and
Microsoft.Extensions.DependencyInjection.Abstractions and
Microsoft.Extensions.Logging.Abstractions 10.0.15 through project
references. The framework-dependent graph was checked from the converted
projects' `project.assets.json` files. There are no new NuGet package
identities or versions.

The P.2 database operations CLI and additive .NET suite use this same
resolved package graph and introduce no package versions. Mounted secret
verification uses operating-system APIs at runtime. No native libraries
are copied into the repository or shipped by the new code.

The candidate container packages the probe and database operations CLI
using Microsoft's .NET 10 SDK and runtime base images. Image digests, Linux components, runtime notices and
redistribution obligations have yet to be reviewed against a built image.
The candidate copies this inventory and project attribution. Keep the
release gate open until the actual image graphs and upstream notices have
been checked. [Container scope](docs/deployment/portable-hosting.md#container-configuration-probe)

The optional private management image in `deploy/management` packages the framework-dependent Worker with an operator-pinned ASP.NET Core 10 runtime image. The native ARM64 fixture retained the .NET runtime licence and third-party notices at `/usr/share/dotnet/LICENSE.txt` and `/usr/share/dotnet/ThirdPartyNotices.txt`, as well as the project's four root notice files. The retained runtime notice digests are respectively `cfc21f5e8bd655ae997eec916138b707b1d290b83272c02a95c9f821b8c87310` and `2dc8f8c5a39401e928b5784ab564eb8b3ceb99ead3df8f260e0cab7e0bbecc7a`. Review the exact base image and resolved OS component terms per architecture before redistribution. [Management image](deploy/management/README.md)


## Upstream licence and attribution evidence

| Packages | Copyright field from local package metadata | Licence and file evidence |
| --- | --- | --- |
| Microsoft.Extensions packages and System.Diagnostics.EventLog (all versions above) | © Microsoft Corporation. All rights reserved. | The manifests declare `MIT`. All 30 versioned packages carry byte-identical `THIRD-PARTY-NOTICES.TXT`, a .NET Runtime notice collection identifying separately licensed third-party material. SHA-256 `6d15e10a101c6bfff2ab4429ed061bf76c456fc4b23ad6b03e0d0f8377148a21`. No separate licence file was listed in these packages. [MIT licence text](https://licenses.nuget.org/MIT) |
| Npgsql 10.0.4 | Copyright 2025 © The Npgsql Development Team | The manifest declares `PostgreSQL`. No separate licence or notice file was listed in the cached package. [PostgreSQL licence text linked by the package](https://licenses.nuget.org/PostgreSQL) |

## Redistribution scope and open obligations

- The source checkout references packages for restore. Framework-dependent executable builds can carry third-party assemblies. The reference build copied Microsoft assemblies into the worker and copied the relevant Microsoft assemblies and Npgsql into the corresponding CLIs and test outputs. A source checkout, NuGet package, app bundle and container image have different contents.
- Before distribution, inventory the actual artifact and preserve all applicable copyright notices and licence texts. Carry forward applicable portions of the packaged Microsoft notice collection and include the licence texts and copyright notices for distributed MIT and Npgsql components. Review whether additional upstream attribution or licence terms apply to embedded material, runtime assets or native dependencies. That artifact-to-notice mapping and any additional Npgsql attribution beyond the observed manifest are unresolved.
- The externally acquired .NET SDK and shared runtime, PostgreSQL server and client tools, Bash, Git, Python, Homebrew, Swift and Codex CLI are separate from the application NuGet graph. Keychain is an OS facility. Subscription and cloud providers and optional local runtimes are external integrations. If a future distribution bundles any of these components, including .NET runtime packs or a container base image, review and include the applicable licence and attribution material for the exact artifact.

## Hosted CI references

The proposed GitHub workflows reference upstream Actions by immutable commit.
Their code and bundled dependencies are resolved and run by GitHub-hosted CI.
These components are outside the NuGet graph and are not bundled in Confluxor.
If a future artifact redistributes any of them, review the complete bundled
dependency and upstream notice inventory for that artifact.

| GitHub Action | Pinned version | Licence and attribution source |
| --- | --- | --- |
| `actions/checkout` | 4.4.0 | MIT. [Upstream licence](https://github.com/actions/checkout/blob/11d5960a326750d5838078e36cf38b85af677262/LICENSE) |
| `actions/setup-dotnet` | 6.1.0 | MIT. [Upstream licence](https://github.com/actions/setup-dotnet/blob/0f4a354dd5547a28c70b7853dbd95d5b67886e73/LICENSE) |
| `actions/create-github-app-token` | 3.2.0 | MIT. [Upstream licence](https://github.com/actions/create-github-app-token/blob/bcd2ba49218906704ab6c1aa796996da409d3eb1/LICENSE) |

Milestone G's private management candidate adds a framework reference to
`Microsoft.AspNetCore.App` for the worker. A framework-dependent deployment
expects the .NET 10 ASP.NET Core shared runtime on the host. Before distributing
any worker bundle or image, inventory the resolved runtime and its transitive
components and preserve the applicable upstream licences and notices. A
runtime payload and its version-specific notice set have yet to be reviewed
for this draft.

## Milestone H private release inventory delta

H adds a Python 3 standard-library evidence guard and a .NET benchmark
that references the existing Worker project. There are no new package,
shared-framework, tool distribution or pinned Action declarations in H.

| Intended material | Inventory and release obligation |
| --- | --- |
| Source candidate | Preserve root LICENSE and NOTICE, and docs/legal/COPYRIGHT (distributed as COPYRIGHT). Review the exact source archive for bundled third-party material and exclude private logs, state, credentials and approval receipts. |
| Framework-dependent tools and worker | Reconcile all direct and transitive packages against each actual restored assets graph. Compare versions and notices with the historical baseline above. Capture the exact .NET and ASP.NET Core runtime versions and applicable upstream terms for deployed and redistributed runtimes. |
| Self-contained or container variant | Review by OS, architecture and artifact digest, including runtime packs, OS packages, base layers and native crypto libraries. Map applicable texts, copyrights and obligations to shipped files. |
| External tools and services | Record actual versions and inclusion status. Audit and include applicable terms where those components are redistributed, including any bundled runtimes. |

No H restore or bundle was created. Resolved C–G deltas, artifact contents,
version-specific licence/notice sets, transitive advisories and SBOMs remain
held for private review. Historical resolved inventories remain scoped to
their recorded targets.


## V02.8 browser verification dependencies

The project-local test bootstrap pins `playwright` and its sole npm dependency `playwright-core` to 1.65.2. Both resolved packages declare Apache-2.0 and include LICENSE, NOTICE and ThirdPartyNotices.txt. Their notices credit Microsoft Corporation and code derived from Puppeteer. The pinned Playwright installer selects Chrome for Testing, Chrome Headless Shell and FFmpeg for the host. These downloads stay outside source and product artifacts. Preserve the original notices in the installed packages. Any future redistribution requires an artifact-specific review of browser, codec and transitive licences and bundled notices. No browser distribution approval has been established. [Verification dependency details](docs/verification/browser-dependencies.md)

The optional on-device inference helper uses the host's Swift compiler and Apple FoundationModels framework. The repository contains the helper source. The SDK, framework, generated helper and system model stay outside project distributions. Redistribution of a native bundle or third-party assets requires separate review of the exact artifact and applicable Apple licensing terms.

## V04 optional SQL verification dependency

The supplementary, single-process SQL check loads an operator-selected temporary copy of `@electric-sql/pglite` 0.3.14. The npm tarball declares Apache-2.0, carries the Apache 2.0 LICENSE, identifies Electric DB Limited as author, and resolves with no additional npm runtime packages. Its README offers a choice of Apache 2.0 or PostgreSQL terms for PGlite and identifies changes to PostgreSQL itself as PostgreSQL-licensed. The tested binary reports PostgreSQL 17.5. The package and its compiled PostgreSQL, extensions and runtime assets stay outside Confluxor source archives, the application dependency graph and deployable images. [Package metadata](https://www.npmjs.com/package/@electric-sql/pglite/v/0.3.14) · [Upstream licence](https://github.com/electric-sql/pglite/blob/main/LICENSE) · [PostgreSQL licence](https://www.postgresql.org/about/licence/)

If a distribution includes this verification dependency, inventory the exact binary and all linked/bundled components, preserve applicable copyright and licence notices, and include any required upstream NOTICE material. A complete transitive source-to-WebAssembly attribution inventory was unavailable in the inspected npm tarball. The source checkout contains a verification script and SQL fixture only. [Reproduction and fixture integrity](docs/verification/v04-observability-contracts.md#supplemental-sql-verification)

## V06 development-only cryptographic inspection

CryptoInventory uses the Roslyn compiler assemblies supplied by the locally installed .NET SDK. The server and engineer CLI do not redistribute these assemblies. Retain the SDK's applicable Microsoft and third-party notices if a separate scanner binary is distributed. The pinned MIT-licensed quantum-safe scripts were reviewed and no upstream material was incorporated. The [review inventory](docs/architecture/cryptographic-inventory.md#v06-discovery-and-transport-qualification) records the exact commit, source file checksums and selection decisions.


### V06 Windows service lifetime

The Worker restores `Microsoft.Extensions.Hosting.WindowsServices` 10.0.15 and `System.ServiceProcess.ServiceController` 10.0.15. The macOS ARM64 `net10.0` resolved graph introduced those two new packages. Both declare MIT with Microsoft Corporation attribution and include `THIRD-PARTY-NOTICES.TXT` with SHA-256 `6d15e10a101c6bfff2ab4429ed061bf76c456fc4b23ad6b03e0d0f8377148a21`. Retain applicable MIT text, notices and attribution when redistributing the corresponding Worker assemblies. The Windows artifact graphs and their included notice bytes still require review. [WindowsServices package](https://www.nuget.org/packages/Microsoft.Extensions.Hosting.WindowsServices/10.0.15)

### Private workspace sidecars

The private workspace verification fixture pulls the original NGINX Unprivileged and official PostgreSQL OCI images by architecture-specific manifest digest. Confluxor's image does not contain their layers. NGINX Unprivileged's build repository declares Apache-2.0. The NGINX server and PostgreSQL server retain their upstream licences, and the images include operating system packages under their own licences. A distribution that bundles or republishes the sidecar images needs a dependency and notice review of its exact manifests before redistribution. [NGINX Unprivileged](https://github.com/nginx/docker-nginx-unprivileged) · [NGINX source licence](https://github.com/nginx/nginx/blob/master/LICENSE) · [PostgreSQL licence](https://www.postgresql.org/about/licence/) · [Verified image digests](docs/verification/v06-continuation.md#linux-verification-and-cryptographic-transport)

## V06 optional transport distribution inputs

Optional libcurl/OpenSSL, Envoy and OpenSSH remain outside the managed
dependency graph. The source and candidate runtime dependencies, licence
obligations and missing exact distribution inputs are recorded with the
native bridge. No third-party binary is shipped by the standard solution.
[Native provenance and notice inputs](deploy/crypto/README.md)

## HTTPS library of the personal ChatGPT sender

The distribution build can link curl (curl licence, Copyright (c) 1996 - 2026 Daniel Stenberg and contributors) and OpenSSL (Apache-2.0) statically into `package/transport/bridge.dylib` of the Apple Silicon runtime. [The pinned versions and SHA-256 values](deploy/crypto/https-library.json) are a proposal until they are approved. The build copies `COPYING` and `LICENSE.txt` from the same pinned archives into `package/transport/third-party`. The library uses macOS's own system libraries and no zlib. Its root certificate is public data of the certificate authority. No package with this library has been distributed.
