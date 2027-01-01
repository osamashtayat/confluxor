# Setup of the personal ChatGPT guard and sender

The Apple Silicon runtime package includes the setup, the [guard](personal-credential-guard.md), the [sender](personal-sender.md), its helpers and the [certificate list](#the-certificate-lists) refresh program ([issue #55](https://github.com/Confluxor/confluxor/issues/55)). The build can add the [HTTPS library](../deployment/distribution.md), but its files are not approved yet. Without it, `finish` refuses and the package cannot activate ChatGPT.

- **Part 1** passed all 16 checks as an administrator in a virtual Mac with macOS 27.3.1 on 30 and 31 December 2026: real accounts and services, 80 setups and removals killed at different moments, two real restarts, and a withdrawal by the emergency stop. It has never run on a real Mac.
- **Part 2** passed as an administrator in the same virtual Mac on 31 December 2026, with stand-ins for OpenAI, the browser and Touch ID: the sign-in, the confirmation, `finish`, the running sender, its start after a kill and after a hard power-off, the sign-out, the emergency stop, a hostile program with the sender's account that puts links in the place of its files, and `finish` killed at 25 different moments. Removals stop there while nobody answers [macOS's question](../troubleshooting.md#the-chatgpt-removal-does-not-continue), and work when they are repeated. It has never run on a real Mac.
- **Part 3** is in progress. The Mac Host reads the [public route](personal-sender.md#the-workers-public-route) and uses the sender's database verifier for [offline connection and separate enablement](../deployment/personal-managed-engineering.md#connect-the-installed-chatgpt-sender). The Host can enrol the Worker and check both system services before opening admission or dispatch. Closed recovery skips those service checks. Host `status` does not yet show either service. On macOS, changes based on `59da448b` passed 25 Host database checks with PostgreSQL stand-ins, 44 Host route checks and 35 sender settings checks. The SQL and installed sender still need verification.
  On macOS, the changes based on `a9bd8412` passed 38 Host start, 27 Host database, 44 Host route and 37 sender settings checks offline. All nine deliberate faults were detected. The closed start before choosing a task and the switch to Build raise the Host start checks to 68. The full switch with a running Worker has not been tried. The start checks use synthetic credentials and stop at an empty PostgreSQL program directory. They do not prove an installed start or a live call. These checks are registered, and the whole part has not run in the virtual Mac or on a real Mac.
- **The certificate lists** passed as an administrator in the same virtual Mac on 31 December 2026, with a made-up OpenAI and made-up certificates: the refresh as root inside its limit, the guard and the sender with good, missing and revoked lists, the regular times, the retry, the emergency stop during a refresh, setups, `finish`, refreshes and removals killed at many moments, a power cut during a setup and one during a refresh, and the removal of a setup from before the lists. Sleep and the real addresses were not tried. It has never run on a real Mac.
- **A real sign-in was never tried.** The guard now gets the lists that it needs for the real OpenAI, but the refresh has never contacted the real addresses.

| Part | What it adds |
| --- | --- |
| 1. Setup core | Two hidden accounts, the folders, the settings, the guard's service, and a complete removal |
| 2. First sign-in | The owner's commands, the check of the guard's proof, the route file, the sender's files and its service |
| 3. Host | The database row and the Worker's settings |
| 4. Package | The programs are in the Apple Silicon package. The HTTPS library and short commands are pending. Without the library, `finish` refuses. |

The code is in `src/Confluxor.SenderSetup`. It is a small program of its own, because it runs as root. It loads neither the Worker nor the guard. It compiles small existing files that depend on nothing else: the private file checks, the names of the two services, the format of the proof, the guard's measuring of files, and the kernel's answer about who is behind a socket.

## Commands

```text
sudo sender-setup install --deployment GUID --profile NAME --provider ID --model NAME --approval-key KEY --sender-port PORT --database-port PORT
sender-setup sign-in --key FILE
sender-setup confirm --key FILE
sudo sender-setup finish --database-ca FILE
sender-setup sign-out
sudo sender-setup uninstall [--session-stays-open]
sender-setup status
```

The order is `install`, `sign-in`, `confirm`, `finish`.

- The owner is the personal account that runs `sudo`.
- `--approval-key` is the public key that the [owner's helper](personal-owner-approval-v1.md) prints.
- `--provider` and `--model` must each start with an ASCII letter or digit. Each name can contain up to 128 ASCII letters, digits and `-._:`. Slashes are not allowed.
- `--key` is the owner's private key file, which the same helper made. It must be named `chatgpt-approval-key` and be in a folder that belongs to the owner and has mode 700.
- `--database-ca` is the certificate that signed the certificate of the local database, `postgres-ca.pem` in the owner's profile. Only the certificate itself is copied.
- `status` changes nothing and needs no administrator.

## What an installation makes

| Place | Owner, mode | Content |
| --- | --- | --- |
| `/Library/Confluxor/chatgpt-setup.json` | root, 644 | The record of this setup: its ID, its accounts and its state. Nothing secret |
| `/Library/Confluxor/ChatGPT/programs` | root, 755 | Copies of the guard, the sender, the TLS helper, the helper that asks the owner with Touch ID, and the program that refreshes the certificate lists. An update of the app does not change them |
| `…/settings` | root, 755 | `guard.json`, `service.json`, `sender.sb`, the sender's network limit, and `lists.sb`, the limit of the refresh. After `finish` also `route.json`, the [public route](personal-sender.md#the-workers-public-route) |
| `…/lists` | root, 755 | The [certificate lists](#the-certificate-lists). Nothing secret |
| `…/logs` with `guard.log`, after `finish` also `sender.log` | root, 755; the files: guard or sender, 600 | The error text of the two programs. macOS opens these files for them, so they must not be able to put a link in their place |
| `…/logs/lists.log` | root, 600 | What each refresh of the lists answered |
| `…/guard` with `sign-in`, `proof-key`, `tmp` | guard, 700 | The guard's private files |
| `…/guard-exit` | guard, 755 | The guard's socket. Every account may connect, and the kernel names the caller |
| `…/sender` with `socket`, `tmp` | sender, 700 | The sender's private files. After `finish` they include its keys, its certificate for `localhost`, the database password and, in `transport`, the HTTPS library with OpenAI's root certificate and the place of the lists |
| `…/handover` with `handoff-token` and `database-verifier` | root, 755 | After `finish`, the owner holds both files at mode 600. Only root can add, replace or remove entries. |
| `…/sender-ledger` | sender, 700 | The used permits. The sender refuses to start when this folder is inside its own |
| `/Library/LaunchDaemons/org.confluxor.credential-guard.plist` | root, 644 | The guard's service |
| `/Library/LaunchDaemons/org.confluxor.personal-sender.plist` | root, 644 | Only after `finish`: the sender's service, inside its network limit |
| `/Library/LaunchDaemons/org.confluxor.certificate-lists.plist` | root, 644 | The regular refresh of the lists, inside its own limit |

The accounts are `_confluxorguard` and `_confluxorsender`, each with its own group. They have no password, no shell and no home folder, and are hidden. They get the two highest free numbers from 450 to 499. Their `RealName` is `Confluxor ChatGPT` and the setup's ID. This mark is the first value that the setup writes.

`guard.json` names a route of 64 zeros. No real route has this hash, so the guard can sign in, but no call can use its proofs. `finish` writes the real one.

## The certificate lists

Before the guard or the sender talks to OpenAI, it checks that OpenAI's certificate was not revoked. The [lists](certificate-lists.md) for this check end after some days, so they must be refreshed.

- **`install` fetches them once**, before the guard starts, because the guard needs them for the sign-in. If that fails, the setup stays and says so. The sign-in may not work until macOS has fetched the lists.
- **macOS refreshes them** at 00:00, 06:00, 12:00 and 18:00 and when the Mac starts. After a failure it tries again 30 minutes after the last start. The virtual Mac showed the times and the retry. A time that was missed during sleep should run when the Mac wakes. That follows macOS's manual and was not tried, because the virtual Mac cannot sleep.
- **`finish` refreshes them again** and refuses when that is not complete. It has then changed nothing except the lists.
- **A failed refresh never removes a good list.** When a list has ended, the sender refuses new calls as "not sent" or, if only an intermediate's list is missing, [leaves them uncertain](personal-sender.md#refreshed-certificate-lists). Nobody gets a notification. `status` shows until when the lists are good.
- **The emergency stop leaves the refresh running.** It has no sign-in and sends no call, and the guard needs current lists to end the session at OpenAI.

The refresh runs as root, because the sender accepts only root's lists, and with root it can keep every other account from changing them. macOS limits it with `lists.sb`, which closes everything that is not named there. It may read and change only the files of the lists, and read its own program and macOS's own system files. It cannot change the folder itself, make a link in it, read any other file's contents, start another program, send a signal, or set the clock. It may connect to the ports 443 and 80 of other computers, but to no program on this Mac except macOS's name lookup. The limit names ports and not computers, because macOS's rules cannot name an internet host. The program's own .NET must therefore be in its folder `package/certificate-lists`, because it cannot read one that is installed elsewhere on the Mac.

The removal first takes the refresh's lock, or makes it when it is missing, and then renames the folder. So a refresh that a stopped setup has left behind cannot start again in the middle of the removal.

## The first sign-in

The owner's commands run without `sudo`. They ask the guard and start the owner's helper. They never see a password or a token.

1. **`sign-in`** opens a request at the guard. The owner approves it with Touch ID, and then signs in to ChatGPT in the browser. The command waits and says how it ended.
2. **`confirm`** asks the owner to confirm, again with Touch ID, that ChatGPT's own settings have a limit for Confluxor and that extra credits are off. The confirmation is good for 30 days.
3. **`finish`** does the rest as the administrator, in this order:
   1. It refuses after an emergency stop, when a service is switched off, when the package has no HTTPS library (`package/transport` with `bridge.dylib` and `root.der`), when the network limit was changed, when the certificate lists cannot be refreshed, or when the sender's port is used.
   2. **It tries the network limit** as the sender's account. macOS itself must refuse the internet and another port of this Mac, both over IPv4 and IPv6, UDP to the internet and on this Mac, another private socket, listening elsewhere, and another program. The guard must be reachable. Only macOS's own refusal counts, so a missing network does not look like a working limit. This shows that the limit is active and closes these ways. It is no proof that nothing else is open: the rules for system services, service jobs and Apple events are installed and compared, but not tried. The rules are the installed ones and one more line, which lets the setup's own program start.
   3. **It gets a fresh proof** from the guard, as the owner, and checks all of it: the signature with the guard's installed key, the time, this installation, profile, model and address, and the hashes of the guard, the sender, the TLS helper and the network limit, which the setup measures itself. The proof also tells which ChatGPT account signed in.
   4. It writes the sender's files and `route.json`. The setup makes new keys, a certificate for one year, the database password and the Worker's token. Root makes the files in a folder that only root can enter, gives them to the sender's account there, and then moves them. The sender could put a link in the place of anything in its own folder, so root writes, gives away and deletes nothing there through a path. Old files are deleted with the sender's own rights.
   5. It gives the guard the real route, starts it again, and checks a second proof for exactly this route and the same account.
   6. The sender checks its own files, as its own account and inside the limit.
   7. **The sender starts last.** The setup waits until its port answers.

If a step of `finish` fails, it removes the sender's files and service again. The guard then runs as before, and the sign-in stays. After a sudden stop, `status` says so, and `finish` can simply be run again. It never removes the mark of an emergency stop and never switches a service on again.

In part 3 the Host gives PostgreSQL the SCRAM verifier and enrols the Worker with its own copy of the token. The database password stays with the sender. Both handover files stay until `uninstall`. A new setup changes the token. An earlier enrolment refuses it pending a separate decision. The Worker still lacks short proof renewal, so every call is refused.

`sign-out` ends the session at OpenAI and deletes it here. If OpenAI does not confirm it, the command says that you should also disconnect Confluxor in ChatGPT's settings.

## What the setup refuses

`install` checks all of this before it changes anything:

- root through `sudo`, Apple Silicon, macOS 27, and the values above;
- a complete package without links, which only root can change, down to each file and its access list;
- no earlier setup, and no account, service or folder with one of its names;
- no service switched off. After an old stop, `sudo launchctl enable system/NAME` lifts it;
- a free port for the sender, and no earlier ChatGPT sender in the same profile.

A refusal can leave only the empty lock file, see below.

macOS 27 is the only version on which the network limit was tested. Another version needs a new test and then a change to the list in the code.

## One command at a time

`install`, `finish` and `uninstall` hold the lock `/Library/Confluxor/chatgpt.lock` while they check and change the installation, and refuse at once while another command holds it. The emergency stop's commands use the same lock. macOS frees it when the program ends, also after a crash. Only root can open the file, so nobody else can block a command. The file always stays, also after a removal: a program that still had a deleted file open would not keep out one that makes a new file.

## When something goes wrong

The record is written before anything else is made, and removed last.

- **A step fails:** the setup undoes itself and says why.
- **The Mac or the program stops suddenly:** the record stays. `status` says that the setup did not finish, `install` refuses, and `uninstall` removes what is there. An account that macOS had only begun to make has no mark yet. It is removed too, when it has neither a mark nor a number, because the name was free before.
- **`finish` fails or stops:** see [above](#the-first-sign-in). `uninstall` works from there too.
- **The removal stops:** run `uninstall` again. Every step may already be done.

## Removal

`uninstall` stops the services, waits until no refresh of the lists runs, ends the accounts' programs, and removes the folders, then the accounts, and last the record.

**macOS may ask** whether Terminal may "administer your computer" while an account is deleted. Choose **Allow**. It can ask again at the next removal, because the answer does not last. The setup waits up to two minutes for it. If the removal stops there, run it again. What happens after "Don't Allow" was not tried.

- It refuses while ChatGPT is signed in, because only the guard can end the session at OpenAI. It looks again when the guard has stopped, and if a sign-in has just finished, it tries to start the guard again and says so when macOS refuses. Run `sender-setup sign-out` first, after a restart of the Mac if the guard does not run. If that is not possible, for example after an emergency stop, disconnect Confluxor in ChatGPT's settings and use `uninstall --session-stays-open`.
- An emergency stop always leaves a note about signing out, also when nobody ever signed in. Then the removal says that no session can be open, and asks only for `--session-stays-open`.
- If ChatGPT was ever signed in here, it asks you to check ChatGPT's settings. A sign-out may not have reached OpenAI.
- It stops at an account or group that has our name but not this setup's mark. It also stops when our account has another number, or when another account has the same number, because programs and folders are found by that number.
- **The ledger of used permits is kept** when it is not empty, in `/Library/Confluxor/kept-ledger-ID/ledger`. Only root can enter that folder. The files themselves are not changed and still name the removed account's number. The ledger shows which permits were used, and a call may still be uncertain.
- The programs in `setup` and `package` stay, so that ChatGPT can be set up again. The [runtime uninstaller](../deployment/macos-setup.md#remove) removes them, and refuses while a setup remains. It keeps the ledger and the lock file.
- macOS makes a few folders for every account in `/private/var/folders`, and protects some of them even from root. When some stay, the removal names the account. They can stay.
- When an administrator had switched a service off, for example with the emergency stop, the removal ends that and says so. A new setup has a new guard key and no sign-in. A setup that undoes itself does not end such a stop.

## Limits

- An update of the programs or the settings, and another ChatGPT account, are not supported. Remove the setup and install again. This is also the way for a setup from before the certificate lists: it keeps its fixed list until that ends, `status` says so, and `finish` refuses it.
- The sender's certificate ends after one year. Renewing it is not built yet.
- One setup for each Mac, for one owner.
- The setup trusts root. Another administrator who changes these files or accounts at the same time is not held back by the lock.
- Time Machine is told to leave the folder out. If it refuses, the setup goes on and says so. Never restore this folder from a backup: an old ledger or an old proof counter would forget what was used.
- The network limit has one known gap. macOS's certificate service may fetch certificate data from the internet for the sender.
- The limit of the refresh closes every address that this Mac has, but not 127.0.0.2 to 127.255.255.254 on the ports 443 and 80. macOS's rules cannot name them. Nothing answers there unless an administrator adds such an address to the Mac.
- The limit of the refresh cannot say which computers on the internet it may reach, only the two ports.
- OpenAI may show a certificate whose list was never fetched. The guard and the sender then refuse the connection until the next refresh.
- A Mac that sleeps longer than the lists last has none that are good when it wakes. The refresh should then run at once.

## Checks

On macOS, the packaging changes based on `428109f5` passed nine portable checks and two checks that expanded packages made with stand-in programs. The checks detected all six deliberate faults. The real runtime package was neither built nor installed. The checks of the HTTPS library use stand-ins for the compiler.

```bash
python3 -I -B tests/independent/distribution/macos_chatgpt_package_check.py -v
python3 -I -B tests/independent/distribution/macos_chatgpt_https_check.py -v
python3 -I -B tests/independent/distribution/macos_uninstall_chatgpt_check.py -v
python3 -I -B tests/independent/distribution/macos_uninstall_programs_check.py -v
```

The last two check the runtime uninstaller with stand-ins for launchd and `sudo`. No installed package was removed with it yet.

These three check the setup itself:

```bash
python3 -I -B tests/independent/sender-setup/test_sender_setup.py
python3 -I -B tests/independent/sender-setup/test_owner_commands.py
python3 -I -B tests/independent/sender-setup/test_sender_settings.py
```

The first takes about three minutes, and the third about one. It lets every step of the setup, the finish and the removal fail once, and stops suddenly at every step. A step is a macOS command or one change of a file or folder. The sudden stops are before and after each command, between making an account and writing its mark, before each change of a file or folder, and between the two parts of a change that has two. They are not in the middle of deleting a folder with many files. A sudden stop is simulated in the program, so what a real power failure does to the disk is not shown. Afterwards nothing may be left, except the lock file, a used ledger, and macOS's own folders when the administrator is told about them.

macOS's account, service and process tools are stand-ins, and the current user plays root. On macOS the check compares the answers that the setup reads from `dscl`, `launchctl`, `ps`, `uname` and `sw_vers` with the real tools, with commands that only read. The commands that change something cannot be compared this way. On macOS the guard is real and starts with the written settings, except for two account numbers and without launchd, and a small probe tries macOS's real network limit. The setup's own trial of the limit runs too, and must notice ten kinds of holes. The real refresh program starts inside its real limit, and ends there before it connects, because the check holds its lock. Two probes try what the limit must allow and stop. A hostile sender is simulated too, which puts links in the place of its files before every step of `finish`, and so are pipes and devices in the place of files that root reads.

The second runs the owner's commands against the guard's real parts, with stand-ins for OpenAI, the browser and the helper. The setup's proof is the guard's real one there.

The third builds the Worker. The sender's and the Worker's own code must accept every file that `finish` writes and calculate the same route, and must refuse them when one value differs. On macOS it also reads a pinned file inside the network limit that the setup writes. With `CONFLUXOR_HTTPS_LIBRARY` it also runs the sender's whole check command with the real HTTPS library, and lets the sender's own code read a list that the refresh program's code has saved.

They do **not** show that real accounts, real services, a real restart or the macOS commands that change something behave like the stand-ins. The virtual Mac showed it for both parts and for the refresh of the lists, but not for sleep. The real addresses of the lists, real Touch ID, a real sign-in, a real ChatGPT call and a real Mac are still open. All three are registered: `v1-owner-commands` for macOS and Linux, `v1-sender-setup` and `v1-sender-settings` for macOS on Apple Silicon. The run with `CONFLUXOR_HTTPS_LIBRARY` is manual.
