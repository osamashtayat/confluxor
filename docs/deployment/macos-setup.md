# Install Confluxor on Apple Silicon macOS

This guide takes a Mac from nothing to a claimed personal workspace using the native packages. It stops there: see [what this guide does not cover](#what-this-guide-does-not-cover). For other platforms and channels see the [distribution guide](distribution.md).

## Before you start

- A Mac with Apple Silicon (`uname -m` prints `arm64`) and macOS 14 or later.
- A regular macOS account. Do not run Confluxor as root. An administrator password is needed only to install or remove the packages.
- PostgreSQL 17 tools. With Homebrew: `brew install postgresql@17`. Confluxor creates its own private database and does not use a running PostgreSQL service. It can be installed beside another version, such as 18, without `--postgres-bin`.
- The packages, their `.receipt.json` files, `NATIVE-SHA256SUMS` and `native-packages.json`, received over your trusted private channel, with the source revision you approved. There are no published releases yet; if nobody supplies them, [build them](#build-the-packages).

The packages are private, unsigned builds. Signing and public distribution are not available yet. Do not switch off Gatekeeper to work around this; if macOS refuses a package, stop and ask whoever supplied it. A maintainer builds them as described below and in the [distribution guide](distribution.md).

## Build the packages

Skip this if you were given the packages. Building needs Git, Python 3 and .NET SDK 10; the build accepts only SDK 10.0.116 to 10.0.199 and 10.0.405 to 10.0.499 (check with `dotnet --version`), and `brew install --cask dotnet-sdk` may install a newer major version. It also needs Apple's Command Line Tools for `swiftc` (`xcode-select --install`). `--with-portal` also needs Node and npm.

The checkout and the output folders must be inside one folder that only you can open (mode 700), named by `CONFLUXOR_ENGINEERING_CUSTODY`. It must not be in a temporary or cache location. From the checkout inside that folder:

```bash
export CONFLUXOR_ENGINEERING_CUSTODY="$(cd .. && pwd)"
chmod 700 "$CONFLUXOR_ENGINEERING_CUSTODY"
python3 -I -B scripts/distribution/build.py --version 0.7.0 --rid osx-arm64 --with-portal \
  --output "$CONFLUXOR_ENGINEERING_CUSTODY/build"
python3 -I -B scripts/distribution/installers.py build --format pkg --product runtime --rid osx-arm64 --version 0.7.0 \
  --payload "$CONFLUXOR_ENGINEERING_CUSTODY/build" --output "$CONFLUXOR_ENGINEERING_CUSTODY/packages"
python3 -I -B scripts/distribution/installers.py build --format pkg --product cli --rid osx-arm64 --version 0.7.0 \
  --payload "$CONFLUXOR_ENGINEERING_CUSTODY/build" --output "$CONFLUXOR_ENGINEERING_CUSTODY/packages"
python3 -I -B scripts/distribution/installers.py seal --packages "$CONFLUXOR_ENGINEERING_CUSTODY/packages" \
  --output "$CONFLUXOR_ENGINEERING_CUSTODY/native"
```

`--payload` is the whole build output folder, not a folder inside it. `seal` copies both packages into `native` with their receipts, `native-packages.json` and `NATIVE-SHA256SUMS`: send that whole folder. It refuses to replace an existing `native` folder, and every build gives different checksums, so send the files of one build together. `distribution.json` and `SHA256SUMS` in `build/artifacts` cover the archives only.

## Verify what you received

In the folder with the packages and `NATIVE-SHA256SUMS`:

```bash
shasum -a 256 -c NATIVE-SHA256SUMS
```

Every line must end with `OK`. If one does not, do not install. Compare `sourceRevision` in `native-packages.json` with the revision you approved.

If you received the archives instead, run `shasum -a 256 -c SHA256SUMS` in their folder and compare the revision in `distribution.json`. That file does not cover the packages.

## Install

Open the runtime package (`confluxor-runtime-VERSION-osx-arm64.pkg`) and follow the installer. It puts the program in `/Applications/Confluxor`. Installing does not start anything.

The same package puts the ChatGPT setup program in `/Library/Confluxor/setup`. It puts the guard, certificate list refresh program, sender, subscription ingress and local identity signer in `/Library/Confluxor/package`. The HTTPS library is still missing, so `finish` refuses and ChatGPT cannot be activated from this package.

The command line client is a separate package (`confluxor-cli-VERSION-osx-arm64.pkg`). It installs into `/usr/local/lib/confluxor/cli` and adds `/private/etc/paths.d/confluxor-cli`. Open a new Terminal window afterwards, then:

```bash
confluxor --version
```

The revision after `+` must match the approved one. Without the package, extract `confluxor-cli-VERSION-osx-arm64.tar.gz` and run `./confluxor` from that folder.

## Prepare and start

Open `/Applications/Confluxor/local-setup.command` in Finder, or run it in Terminal.

1. In the menu, choose **1. Prepare a new private local database and HTTPS credentials** and answer `y`. Expect `The isolated PostgreSQL database is prepared`. Your data is in `~/.confluxor-local`; the message names the `profile` folder inside it.
2. Open it again and choose **2. Start using your macOS account**. Approve the macOS prompt if one appears. Expect `Confluxor is ready at https://127.0.0.1:PORT`. It also prints `Inference remains disabled.`
3. At any time, choose **3. Check local status**, or **4. Stop local services and preserve data** to stop.

If preparation reports that PostgreSQL 17 was not found, install it and run step 1 again, or give its folder:

```bash
/Applications/Confluxor/host/ConfluxorHost local prepare --postgres-bin /absolute/path/to/postgresql@17/bin
```

### A second, separate installation

A named profile has its own database and data in `~/.confluxor-local-profiles/NAME`. Names use lower case letters, digits and single dashes.

```bash
/Applications/Confluxor/local-setup.command --profile trial
```

## Claim your personal workspace

With Confluxor running (add `--profile NAME` after `local` for a named profile):

```bash
confluxor local --owner bootstrap bootstrap status
```

The word `bootstrap` appears twice on purpose: it is the value of `--owner` and then the command. A new installation shows `state unclaimed` and an `owner` identifier. Create the workspace, with a new identifier from `uuidgen` as the operation, the owner shown above, and a name:

```bash
confluxor local --owner bootstrap bootstrap personal-workspace "$(uuidgen | tr A-Z a-z)" OWNER "My workspace"
```

Expect `state claimed` and a `workspace` identifier. Check it:

```bash
confluxor local workspace list
```

For the default installation, open **Confluxor** from Applications. If the installation is stopped, the app asks before starting it. For a named profile, use Local Setup with that profile and choose **5. Open the personal portal** while Confluxor is running.

## Upgrade

The runtime installer stops this installation’s services for the user at the console before replacing files. It refuses to continue if it cannot stop them or verify a listed service. Stop Confluxor in every other logged-in macOS account first. To stop the default installation and a named profile manually, run the following commands in the relevant account. Replace `trial` with the profile name.

```bash
/Applications/Confluxor/host/ConfluxorHost local stop
/Applications/Confluxor/host/ConfluxorHost local --profile trial stop
```

Then install the newer package and start again. Your data is kept. To go back, stop, install the previous package and start. If the newer release changed the database schema, follow the [recovery runbook](recovery.md) instead.

## Remove

The runtime uninstaller also removes the packaged ChatGPT programs in `/Library/Confluxor`. If ChatGPT was ever set up on this Mac, the setup's lock file and, if permits were used, the record of them stay there. While a ChatGPT setup is still installed, the uninstaller refuses and changes nothing.

Stop Confluxor in every other logged-in macOS account first. From the account running this installation, open `/Applications/Confluxor/uninstall-confluxor.command` and confirm removal. The uninstaller stops this installation’s services, removes the runtime and attempts to forget the `io.github.mmeshref.confluxor.runtime` receipt. It keeps local data. If it cannot verify that the services have stopped, check local status and resolve the problem before retrying.

For the command line client:

```bash
sudo rm -rf /usr/local/lib/confluxor/cli /private/etc/paths.d/confluxor-cli
sudo rmdir /usr/local/lib/confluxor
sudo pkgutil --forget io.github.mmeshref.confluxor.cli
```

Your data stays in `~/.confluxor-local` and `~/.confluxor-local-profiles`. Installing again reuses it. Delete those folders only if you want to lose the database and keys for good.

## Troubleshooting

| What you see | What to do |
| --- | --- |
| `PostgreSQL 17 was not found` | Install it, or pass `--postgres-bin` as above. |
| `Confluxor is already loaded` | Check status, or stop before starting again. |
| `An existing local process has not stopped` | Run stop, then start. |
| `not-found-or-denied` | The answer is the same for missing and for forbidden. Check the workspace with `workspace list` and the profile name. |

## What this guide does not cover

- Creating a project, connecting a provider, funding, limits and the first engineering task: these depend on open release work ([issue 51](https://github.com/Confluxor/confluxor/issues/51)).
- Homebrew and hosted installations.

## What was checked

The runs below predate the app launcher and runtime uninstaller. They do not verify those additions.

On 28 December 2026, at source revision `0d69ded2`, on macOS 27.2.1 (Apple Silicon), with a locally built unsigned build and a new named profile:

- run: checksum verification, the CLI from its archive (`--version`, `--help`), Local Setup choices 1 to 4 from the runtime archive, `bootstrap status`, `bootstrap personal-workspace` and `workspace list`;
- inspected only: the contents and install paths of the CLI package;
- not run at this revision: installing through the installer, the default profile, the portal, upgrade, rollback and removal.

Other contributors ran later revisions on 29 December 2026:

- at `f64be992`, on a clean Mac (macOS 27.2.1, M4 Pro): the guide end to end with the installer, the default profile, the portal, removal, and an upgrade that reinstalled the same version;
- at `a956f1f3`, from a fresh clone (macOS 27.3, .NET SDK 10.0.405): the build commands as then written, `seal`, the `NATIVE-SHA256SUMS` check, both packages installed, a named profile (start, status, claim, list, stop, restart) and removal.

Upgrade from an older version and rollback were not run.
