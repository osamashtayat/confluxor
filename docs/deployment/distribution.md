# Private installation and distribution

V07 produces unsigned private builds. Use the candidate's receipt for its
exact source revision, supported artifact files and focused check results.
Public release and package-manager submission require applicable V11/V12 assurance, V12.1 real-world acceptance, V13 distribution qualification and an explicit owner decision. Public source availability is not a release.

## Install a client

Verify `SHA256SUMS` in the downloaded archive directory. On macOS use
`shasum -a 256 -c SHA256SUMS`. On Linux use
`sha256sum -c SHA256SUMS`. On Windows compare `Get-FileHash -Algorithm SHA256`
for each selected archive against the manifest. A checksum detects mismatch
with the supplied manifest. Obtain the manifest over the trusted private
delivery channel and compare its recorded full source revision to the
approved candidate.

Choose the matching standalone CLI tarball or Windows ZIP. Extract the whole
folder into a location you control and keep the runtime files beside the
executable. Open a terminal in that folder and run `./confluxor --help` on
macOS or Linux or `.\confluxor.exe --help` in Windows PowerShell. Add the
folder to PATH if desired. The graphical CLI installers and Debian package
configure PATH for newly started sessions. Use `confluxor --version` to compare
the version and revision against the manifest.

Ask the installation administrator for the public registration file. Run
`confluxor login /absolute/path/to/registration.json`. Select a workspace after
sign-in. The API origin must use HTTPS and the issuer registration must match
the deployment. Machine commands use private redirected stdin for tokens.
The local startup output identifies the public loopback anchor. Use
`confluxor --loopback-ca /absolute/path/to/management-ca.pem login /absolute/path/to/local-registration.json`
with a registration for the prepared origin. The explicit pin applies only to the
127.0.0.1 management API. The issuer still uses normal HTTPS verification.
[Engineer CLI and exit codes](../../tools/ConfluxorCli/README.md)

## Install a runtime

Use the runtime package or archive matching the deployment and open its
bundled `onboarding.html`. The macOS runtime package places it in
`/Applications/Confluxor`. The Windows definition provides a Start Menu
shortcut. The Linux package uses `/usr/lib/confluxor/runtime`. The runtime
ships the management Worker, configuration probe, and portable database
operator. The Worker portal is an optional build input.

The Apple Silicon runtime package moves the staged `chatgpt` folder to
`/Library/Confluxor`, where only root can replace the programs. The `setup`
folder holds the setup program. The `package` folder holds the guard, the
certificate list refresh program and the sender with its subscription ingress
and local identity signer. Each of the four programs ships its own .NET runtime,
adding about 300–400 MB before compression. The sender always includes the
ingress. The `--with-mac-subscription-ingress` flag still controls the regular
Worker. Without the HTTPS library, `finish` refuses. The runtime
uninstaller removes both folders.

`--https-library-inputs DIRECTORY` adds the sender's HTTPS library on a Mac. The
directory must hold exactly the two source archives and the `root.der` that
`deploy/crypto/https-library.json` names. The build downloads nothing and checks
each SHA-256 before it compiles. It uses only Apple's tools, leaves out every
curl protocol except HTTP and HTTPS, and refuses a library that contains a path
of the build Mac, loads anything besides macOS's own libraries or offers other
functions than the bridge's. The path of the build folder must not contain a space.
The library needs macOS 27, the only version that the ChatGPT setup allows. The rest
of the package still runs from macOS 14. The result is `package/transport` with the library,
the root certificate, both licence texts and a record of the inputs. The release
inventory lists them as `httpsLibrary`. The named curl version also needs the
same version in `deploy/crypto/hybrid-curl.c`. The root certificate is not
approved yet, so this option still refuses.

On Apple Silicon, open the bundled local setup helper to prepare a new private
PostgreSQL 17 cluster, generate loopback TLS material, apply the existing portable
schema and use the current user's graphical launchd domain. Obtain a supported
PostgreSQL 17 build if the helper reports it is missing. The path never attaches
to a running PostgreSQL service. The accepted V07 packages enrolled the owner
with macOS authentication and a Secure Enclave key, pinned the loopback
anchor, and exercised a provider-free diagnostic. This describes those
historical packages only. [V07 receipt](../verification/v07-owner-native.md)

The approved V09 personal target uses an OS-account-backed internal owner and
protected CLI and portal sessions without interactive product login. It
supports the shared engineering pipeline under separately authorized policy,
without making inference, funding, publication or remote access implicit.
Use ordinary OS privileges for the runtime. If installation genuinely requires
administrative authorization, the owner approves that exact operation through
the OS. Shared and remote deployments still authenticate explicitly.
V09 closed this installed reference path at its accepted historical candidate; the current candidate and other targets retain their applicable independent verification and acceptance requirements. See the candidate selection and continuation procedure. [V09 implementation](../implementation/milestone-v09.md)
[ADR 0049](../adr/0049-local-first-personal-identity-and-on-demand-privilege-elevation.md)

Hosted and enterprise runtime accounts keep their prepared prerequisites.
On Mac the `macos-service.sh` helper supervises an operator-reviewed
LaunchAgent in that profile. Windows and Linux use their existing service
managers. `Confluxor.Worker ready` verifies the loopback TLS identity under
the supplied trust policy. [Native hosting](portable-hosting.md) ·
[PostgreSQL isolation](portable-postgresql.md)

Configure provider authentication and funding in the existing deployment and
administration surfaces. A missing funding selection supplies no execution
authority. Preserve all private grant, certificate and provider custody paths
outside installed package directories. Installing or removing binaries does
not run migrations or remove service-owned directories.

## Upgrade and removal

Drain and stop the service using the deployment runbook. Back up and check the
schema lineage and target artifact compatibility. Retain the previous binary
release and its digest. Upgrade by installing the newer package or by extracting
the newer binary archive beside the prior version and switching the reviewed
supervisor path. Keep readiness and reconciliation checks separate from
resuming admission. If startup fails before a schema change, stop and switch
back to the previous compatible release. After a schema change follow the
[recovery runbook](recovery.md) and use a new isolated restore if compatibility
is uncertain.

The macOS runtime package stops this installation's running services before an
upgrade replaces its files, and refuses to install if they cannot be stopped.
The installer and the uninstaller also stop, without changing any file, if a
service is still listed but its details cannot be read.
Start them again afterwards with `local start`. To remove the macOS runtime, run
`/Applications/Confluxor/uninstall-confluxor.command`; it keeps local data. Both
handle one macOS account only: the installer acts for the user at the console and
the uninstaller for the user who runs it. Stop Confluxor in every other logged-in
account first. The database does not run from an installation, so the Worker's
launch file of its profile tells which installation it belongs to; a database
without that file is treated as this installation's.

Remove the ChatGPT setup with `sudo sender-setup uninstall` before removing the macOS runtime.
The uninstaller stops before prompting if the setup record or ChatGPT folder remains, even as a broken link, or if it cannot enter an existing `/Library/Confluxor`.
It looks again after the services have stopped, and removes nothing if a setup was started meanwhile.
It then removes `/Library/Confluxor/setup` and `/Library/Confluxor/package` before the runtime, so it can run again if that fails. The lock file, a kept ledger of used permits and anything else there stay, and it says so. An empty `/Library/Confluxor` is removed.

Stop and remove only the enrolled application service, then remove the binary
directories or uninstall the corresponding Windows/Debian package. For macOS
use the package receipt and verified file inventory to identify package-owned
files under the runtime or CLI installation root. The CLI package also
creates `/private/etc/paths.d/confluxor-cli`. Remove that entry only if it
still names the Confluxor CLI directory. Removing the package receipt does
not remove its files. Shared parent directories, configuration, state,
credential stores and databases stay in place by default. Obtain explicit
approval for destructive data removal.

## Maintainer build and channels

Use a clean checkout of the exact private candidate and a new output
directory under the owner-private persistent custody root. Run the
[session initialization gate](../development/session-initialization.md) first.
The package build requires Git, Python and .NET SDK 10. Node and npm are build
dependencies only when including the optional portal.

```sh
python3 -I -B scripts/distribution/build.py --version 0.7.0 --output "$CONFLUXOR_ENGINEERING_CUSTODY/confluxor-v07-output" \
  --rid osx-arm64 --rid osx-x64 --rid linux-arm64 --rid linux-x64 --rid win-arm64 --rid win-x64
```

The builder exports committed source, publishes per RID and produces
`artifacts/distribution.json` and `artifacts/SHA256SUMS`. It also writes a
file inventory and resolved package graph under each payload and includes
project, runtime and resolved package notices. Use `--with-portal` to include
the optional Worker portal, and set its existing public asset configuration
at deployment. Package builders consume the exact staged product/RID tree.

| Channel | Prepared V07 path | External release prerequisite |
| --- | --- | --- |
| macOS ARM64/x64 | Separate graphical PKG, with installer eligibility checks | Apple Developer ID Installer signing, notarization, stapling and Gatekeeper verification |
| Windows ARM64/x64 | Separate ZIP and WiX graphical MSI definitions | Native WiX build and installation evidence, then Authenticode signing and approved identity |
| Linux ARM64/x64 | Portable tar.gz and DEB definitions | Verify target distro prerequisites and lifecycle, sign APT metadata before serving |
| Homebrew | Cask generated from per-architecture PKG checksums | Approved final HTTPS asset addresses, notarized packages and authorized tap/submission |
| WinGet | Manifest set generated from MSI identity and checksums | Signed native MSIs, final HTTPS URLs, WinGet validation and publisher submission |
| GitHub Releases | Staged assets, revision, release inventory and checksums | Pin exact approved tag/commit and sign/attest final bytes before owner-authorized release |
| NuGet tool | Existing optional .NET tool package | Authorize destination and package signing separately |
| Docker | Existing configuration probe and separate management Containerfile/Compose | Approved digest-pinned bases, image inventory, signing/attestation and private registry authority |

Run `python3 -I -B scripts/distribution/installers.py --help` for the native
package, manifest and flat APT index operations. Packaging tools are
`pkgbuild` and `productbuild` on macOS, WiX and its UI extension on Windows,
and `dpkg-deb`/`dpkg-scanpackages` on Debian. Channel definitions use the
package bytes as inputs. Keep all output private. Recalculate hashes and
channel manifests after adding signatures. Stage GitHub asset lists locally
and verify the final tag and file digests before any later release action.
Docker reuses the [probe](portable-hosting.md#container-configuration-probe)
and the [management service profile](../../deploy/management/README.md);
use their distinct entrypoints and state handling.

The [V07 decision register](../implementation/milestone-v07.md#nine-binding-owner-decisions)
lists the owner-approved deferrals. Use the [qualification receipt](../verification/v07-distribution.md)
for exact tested configurations.
