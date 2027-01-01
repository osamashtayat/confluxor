# Changelog

- The Apple Silicon runtime package now puts the ChatGPT setup and service programs in `/Library/Confluxor` (Issue #55).
- The distribution build can add the ChatGPT sender's HTTPS library with its licences, built only from pinned archives. It refuses until the root certificate for OpenAI is approved (Issue #55).

- The Mac Host supports closed pre-submit and switching to Build with the installed ChatGPT sender (Issue #55).

- The Mac Host also tells the Worker where the installed ChatGPT sender's settings are, so that it can find the guard, and the documents now say that only the guard gets the renewed proofs of a running call (Issue #55).

- The Mac Host enrols the Worker and checks the installed ChatGPT services before opening admission or dispatch (Issue #55).

- The personal ChatGPT setup gives the owner the Worker token and database verifier and checks provider and model names at install time (Issue #55).

- Add offline Mac Host commands to connect and enable the installed ChatGPT sender and match the database certificate address (Issue #55).

- Add a [Mac Host reader](docs/implementation/personal-sender-setup.md) for the personal ChatGPT route (Issue #55). Only the offline checks use it so far.

- The setup of the personal ChatGPT guard and sender now provides the certificate lists (Issue #55). It fetches them once, tells the guard and the sender where they are, and lets macOS refresh them four times a day, as root inside a limit of its own that closes everything it does not need. `finish` refuses when the lists cannot be refreshed, `status` shows until when they are good, and the removal waits for a running refresh. A setup from before must be removed and installed again. It passed its offline checks, and an administrator's test in a virtual Mac with macOS 27.3.1 and a made-up OpenAI with made-up certificates: the refresh as root inside the limit, the regular times, the retry, sudden stops, two power cuts, the emergency stop and the removal. Sleep, the real addresses and a real Mac were not tried yet. [Details](docs/implementation/personal-sender-setup.md#the-certificate-lists)

- Add the second part of the setup for the personal ChatGPT guard and sender (Issue #55): the owner's commands to sign in, confirm and sign out, and an administrator's command that tries the sender's network limit, checks the guard's signed proof, writes the sender's files and the public route, starts the guard again with that route, and starts the sender last. A failure leaves the guard and the sign-in as before. It passed its offline checks, and an administrator's test in a virtual Mac with macOS 27.3.1 and stand-ins for OpenAI, the browser and Touch ID. It has never run on a real Mac. The Worker and the database are not connected, so no ChatGPT call is possible yet. The removal no longer says that ChatGPT is signed in when an emergency stop left its note and nobody ever signed in. [Details](docs/implementation/personal-sender-setup.md)

- Add the first of four parts of the setup for the personal ChatGPT guard and sender (Issue #55): a small administrator program that makes two hidden accounts, their folders and settings, starts the guard, and removes everything again, also after a failure or a sudden stop at any step. It does not start the sender, so no ChatGPT call is possible yet. It passed its offline checks, and all 16 checks as an administrator in a virtual Mac with macOS 27.3.1: 80 setups and removals killed at different moments, two restarts, and a withdrawal by the emergency stop. It has never run on a real Mac, and no package contains it yet. [Details](docs/implementation/personal-sender-setup.md)

- Add an administrator's emergency stop for the personal ChatGPT sender (Issue #55): `withdraw` refuses new calls, ends the open ones, keeps the guard and the sender off after a restart and ends the sign-in. `reactivate` works at the earliest 15 minutes later, and the owner must then sign in and confirm again. Nobody has to create or delete the file `withdrawn` by hand any more. Checked offline only, because nothing installs these services yet. [Guide](docs/implementation/personal-sender-emergency-stop.md)

- The personal credential guard can check the issuers' revocation lists itself (Issue #46). With the new optional setting `revocationListDirectory` it reads the stored lists from that folder and checks them with the same code as the Worker's ChatGPT sign-in. It is off by default, and the guard downloads nothing. Tested offline on Linux with made-up issuers, not on macOS. [Details](docs/implementation/personal-credential-guard.md#known-limit-certificate-revocation)

- The guarded personal sender can read refreshed certificate revocation lists for each call without restarting. [Refs #55](docs/implementation/personal-sender.md#refreshed-certificate-lists)

- The personal ChatGPT sender under its own account can start inside the network limit that the installer will give it (Issue #55). Its check for links in the paths of its HTTPS library and certificate lists asked .NET for file attributes. .NET then asked macOS for the account's groups, which the limit refuses, and the sender ended. The check now asks only whether an entry is a link, and refuses the same paths as before. A test in a virtual Mac found this. [Details](docs/implementation/personal-sender.md)

- The personal ChatGPT sender under its own account starts again after a power failure or a crash (Issue #55). It removes its own leftover socket, but only while it holds a lock on its private folder and when nothing answers there. The other senders behave as before. [Details](docs/implementation/personal-sender.md)

- Add an offline macOS test that runs one personal ChatGPT call through the owner's helper, the guard, the signed proof, the sender and the native HTTPS library together (Issue #55), with the important failures. It uses stand-ins for OpenAI, Touch ID, the Secure Enclave and the browser, and leaves out the database, the TLS program in front of the receiver, the installer and the Worker's renewal. It uses one account, so the separation of three real accounts is still unproven, and it is not yet in the registered test inventory.

- Add building blocks for a personal ChatGPT sender under its own account (Issue #55): the rule for three separate accounts from administrator-owned settings, the client for the guard's private socket, the sending order that asks the guard before the one-use permit is used up, the public route that the Worker reads instead of the sender's folder, the commands that start this sender, and the enrolment of the Worker's own token without reading that folder. Calls name the lasting route, so a renewed certificate or program needs no database change. They stay off without files that root installed, and nothing asks the guard for proofs yet, so no call can use them. [Details](docs/implementation/personal-sender.md)

- Add version 1 of the signed proof for the personal ChatGPT sender and its offline verifier (Issue #55), disabled by default. No installed route reads it yet. [Format](docs/implementation/personal-sender-proof-v1.md)

- Add `ox_curl_transfer_connected_v1` to the native HTTPS bridge (Issue #55): one request to `api.openai.com` over a private Unix socket that the caller has already connected, with the existing TLS 1.3, hybrid key exchange, certificate, name and revocation checks. The caller keeps and closes its socket; the function works on its own copy and ends the connection. Existing exports behave as before. Only the new personal sender calls the new one, and nothing installs that sender yet. The bridge's pinned digest changes when it is rebuilt.

- Extend the native identity helper with the owner's ChatGPT approvals (Issue #55): a separate Secure Enclave key, a signed answer to the guard's short challenge, and a sign-in link that goes only to the browser. The existing commands are unchanged. The guard accepts these approvals, but nothing installs it yet. The real Touch ID prompt was only tried by hand with a test key. [Format](docs/implementation/personal-owner-approval-v1.md)

- Add the personal credential guard (Issue #55): a separate small program that keeps the ChatGPT sign-in away from the owner's and the sender's accounts. It has one private socket where the kernel decides who may ask for what, one encrypted connection to OpenAI's fixed address for each announced call, the kept and renewed sign-in, the check that ChatGPT still offers the model, the signed 60-second proof that allows calls, the sign-in exchange, the owner's signed approval, the requests that the portal will use, and a sign-out that also ends the session at OpenAI. Nothing installs or starts it yet. [Details](docs/implementation/personal-credential-guard.md)

- Evaluate the four function lookups of the runtime schema check once per query instead of once
  per `pg_proc` row. The check is unchanged. On Linux its cost had exhausted the 45-second
  publication window before the Git push started (V08 AT03 and AT06).

- Add an offline library to verify and atomically store issuer revocation lists, prevent rollback after expiry or clock changes, and distinguish save failures from download failures. Add a one-run refresh command for the two OpenAI hosts, tested only with synthetic certificates and loopback. Nothing schedules it yet (Refs #55).

- Add an opt-in for Sign in with ChatGPT, reauthorization and refresh without a manual trust anchor, native bridge or CRL bundle (Issue #46). With `CONFLUXOR_CHATGPT_OAUTH_CRL_DOWNLOAD=enabled`, when the platform leaves revocation unknown, as macOS does for issuers without OCSP, the Worker reads and verifies the issuer's current lists before it sends the request. This also covers the registered model check. It is off by default: without the setting the transport is unchanged and fetches nothing. Hostname, chain and revocation checks stay mandatory, and the pinned native profile is unchanged. Tested on Linux, macOS 15 and macOS 26 with synthetic certificates and against OpenAI's public sign-in address without an account. A real sign-in is not tested yet.
- Add the portal panel and Worker API for ChatGPT sign-in, renewal, confirmation, cancel and sign-out (Issue #45). They call a separate credential guard and never receive a credential. The guard (Issue #55) is not available yet, so a normal installation does not show the panel. [ChatGPT sign-in](docs/frontend/v06.1/provider-sign-in.md)
- Add `provider-logout` to the Worker (Refs #45): the host operator can remove a saved ChatGPT subscription grant locally, with synthetic tests. It does not revoke access at the provider and does not remove an already activated sender copy.
- The macOS uninstaller refuses to remove the runtime while the ChatGPT setup remains or cannot be checked (Issue #55).
- The macOS uninstaller also removes the packaged ChatGPT programs in `/Library/Confluxor`, and keeps the setup's lock file and the ledger of used permits (Issue #55).
- Add a macOS runtime uninstaller and stop this installation's running services before an upgrade replaces its files (refs #43). A database that belongs to another installation is left running.
- macOS: the runtime package installs `Confluxor.app`, which opens the local portal window. Installing an older version replaces the app as well.
- A portal practice run now finds the command line client that the macOS package installs, and asks for it before setup when it is missing (refs #42).

- Adopt Confluxor Public License 1.1 and the revised CLA 1.1 package (Issue #59): permit compliant customer-directed AI inference including Claude, without granting excluded providers independent reuse or training rights. Document the owner-directed internal review, privacy assessment, private signing procedure and mandatory pre-merge rights verification. External legal review was waived, not certified; actual CLA enforcement and release qualification remain open.

- Reconcile the documentation with the public `Confluxor/confluxor` repository, protected `main` and `dev`, the merged Issue #50 workflow, current Build-policy options, and remaining V1 release gates. Historical evidence and licence terms are preserved. No product-code, test, workflow or branch-protection change is part of this documentation update.

- Keep the unchanged project copyright notice in `docs/legal/COPYRIGHT` to avoid duplicate GitHub licence detection on development branches. Preserve root-level notices in distributed packages and stage the incorporated base terms in management images.

- Store the unchanged incorporated Apache 2.0 base terms in `docs/legal/LICENSE-BASE.txt` so GitHub presents only the governing custom licence. Preserve root-level legal files in distribution packages and existing grants.

- Adopt the owner-approved Confluxor Public License 1.0 and CLA 1.0 documents on private branches (Issue #59). Preserve valid earlier grants and third-party licences. Record manual contributor verification and remaining legal, provenance, package and public-release qualification requirements.

- Show setup progress on the personal workspace page before engineering execution is configured
  (issue #42, first part): which steps are done, the next step, and a way to check again. The first
  project can now be created from that page instead of the CLI. Code, verification check, provider
  and limit setup for real code still require the CLI and configuration files.
- Local portal: a practice run can use your own folder. Choose it in a native panel, pick the files under `src` that may
  receive proposals and enter a check command. The command is tried once, without network, before setup. A failed setup explains why and keeps what was entered. The offline run
  never writes into your folder.
- A rehearsal profile without engineering setup offers a practice run from the portal (issue
  #42): after a native macOS confirmation the host writes fixed offline settings for a built-in
  sample repository and restarts the service. The page supplies only workspace and project IDs. The host then saves
  the practice code profile, and the native window gains an Edit menu so keyboard paste works. A practice setup sends a
  ready-made sample request, so any wording is accepted and nobody types its JSON. Its containment exception is
  enforced by the Worker: the written settings approve nothing outside an isolated offline practice.
  A catalogue that also lists a provider route gets no exception. Setup leaves out files that a Build
  refuses, names a chosen one, and refuses code too large for one request. A cloned repository can be used.
- Repair local verification: the portal browser suite signs in again against its synthetic
  server, its visual references and one locator match the current screens, and the portable
  .NET suites that declare their own sources and projects build again.
  On narrow screens the reporting window's filter list now fills its row, so the apply button
  no longer wraps when the browser measures that list a few pixels wider.
- Refuse a Build of an imported issue whose text is over 8,192 UTF-8 bytes when the Build is
  requested. No run is created, and the CLI and portal say to shorten or split the issue.
  Previously the request was accepted and a later step failed without naming the length.
- Register imported Build tests for the text limit, a second issue, a synced late edit and
  altered code.
- Rehearsal Workers with a subscription or metered loopback catalogue start again: the qualified source fixture is enabled only for a zero-cost loopback catalogue. Stale verification counts and fixtures now match the sealed Build contracts.
- Consolidate private V1 development into `main`: the Issue #50 runtime work and Issue #50
  itself (PR #60, written, reviewed and verified by Confluxor). The CLI help catalogue now
  also covers `task assign`, `run intent … --supersedes`, `platform maintenance`,
  `platform finance personal-capacity` and the raised subscription input limits.
- Refuse to replay a publication receipt after the base moved, unless the run has a sealed Build
  policy. The Issue #50 work had relaxed this check for every run.
- Register eleven test files that stopped the cumulative runner from listing its suites, and
  add the newer Build journeys. Checks that need a stopped pilot are registered as manual.
- Accept a retired `codex/backup-v1-<commit>` branch at session initialization only when
  that exact ref is absent and private `main` contains the commit. The bundle, tree and
  visibility checks are unchanged.
- Finish an accepted Build whose final verification could not start. Provisioning now adds
  the global `LocalComputeSlots` account that the verification needs when the approved plan
  names only provider slots. Its limit is the sum of those approved slots. A stage renewal
  without a dispatch also covers a verification that missed its deadline: it carries every
  accepted stage and repeats no request. Export, approval and publication confirm the
  carried accepting review against its original checkpoint.
- Create the candidate commit on a late or slow request. The CLI now waits up to 150 seconds
  for `candidate manifest` and `candidate approve`, which fetch the reviewed source. A commit
  attempt starts with the request that creates it and is bounded by the sealed run deadline.
- Let a person decide about open errors. Seal `openErrorsFromRound` with
  `warningsDoNotBlock`. From that round on, a reviewed candidate whose checks passed and
  whose revision applied completely becomes ready for approval even when its review still
  reports errors. The draft states that errors are open and lists them first. Failed
  checks and an explicit rejection keep their effect, and publication still needs the
  exact approval. Without the field an open error never completes a run.
- Let a sealed Build decide by severity. Seal `warningsDoNotBlock` with `candidateChecks`
  in the `buildPolicy`. A review that asks for changes without an error then accepts a
  candidate whose checks passed and whose revision applied completely. Errors, failed
  checks and an explicit rejection keep their effect. The reviewer is told that an unmet
  requirement is an error and that it must not lower a severity. The open findings become
  outstanding risks of the candidate, so the approved digest covers them, and the draft
  pull request lists them. Previously a reviewer could return small warnings without end.
  A policy without the field keeps its bytes, digest and requests.
- Run the required checks on every candidate before its review. Seal `candidateChecks`
  with `compactRevisions` in the `buildPolicy`. The checks use the same offline verifier,
  and the reviewer and the next author receive up to 24,576 bytes of the result. A
  candidate with a failed check is never approved, whatever the reviewer answers, and the
  checks after an approval still run. Forward migration 61/1061 stores one result per
  round, so a continuation repeats neither the checks nor a different request.
- Show authors and reviewers the original text around each writable excerpt. Seal
  `excerptContext`. The surrounding text stays read-only. Previously code outside the
  excerpt was invisible, and tests were written against wrong assumptions about it.
- Raise the largest personal Build request from 524,288 to 786,432 bytes. Route limits do
  not change by themselves. The CLI's `platform provider-config input-limits` reads the
  same range. It had refused a larger configured limit as an invalid answer.

- Give revisers and reviewers the findings of all earlier reviews. Seal `reviewHistory`
  with `compactRevisions` in the `buildPolicy`. Previously each author saw only the latest
  review and each reviewer saw none, so a cause with many occurrences came back one
  example at a time. The author is asked to correct a shared cause everywhere, and the
  reviewer to judge independently and to report every defect it can establish. The list
  holds at most 98,304 bytes, keeps the latest reviews and includes a continued run's.
  The review rules do not change. A policy without the field keeps its bytes, digest and
  requests. No migration is needed.
- Let a replacement Build run continue from the last candidate of the rejected run it
  supersedes. Seal `continuePredecessor` with `compactRevisions` in its `buildPolicy`.
  Its author receives that candidate and the review that is still open, and answers
  with replacements. Previously a run that used its last revision round lost all its
  work, because every replacement started again from the source.
  - The candidate is rebuilt from the stored answers. Each round must reproduce the
    diff that its recorded review names. Otherwise nothing is sent and the run is
    blocked with `ArtifactIntegrityError`.
  - No stage of the rejected run is adopted. The replacement makes its own author and
    review requests and its own verification, and an unchanged candidate is never
    approved. A policy without the field keeps its bytes and digest. No migration is
    needed.
- Continue a Build run whose current stage was refused before it was sent. When the
  sender attested every attempt of that stage as never sent, an admitted stage renewal
  without a dispatch now reopens the stage. One approved recovery then registers the
  successor. The Host can rebind the sender to such a run. Previously both refused it,
  and a run blocked at a revision stage could not continue after a credential refresh.
  An attempt that was sent, reports usage, holds capacity or has an output is still
  refused. No migration is needed.
- Read normally worded reviews in a qualified personal Build. A finding longer than
  512 characters, one with line breaks, or a ninth finding made the whole review
  invalid and ended the run as `ReviewRejected`, although the reviewer was never told
  these limits. Such a review now keeps its decision. An `accept` that reports an
  error is recorded as a revision request, never as an approval. Runs sealed with
  `compactRevisions` state the limits to the reviewer. Other review routes keep their
  exact rules and requests. No migration is needed.
- Ignore an edit that repeats an unchanged file, or that lists no replacement, in the
  first proposal of a qualified personal Build or in a compact revision. It ended the
  run as `ArtifactIntegrityError`. An answer that changes nothing else is still refused
  as a first proposal.
- Accept a renewed listener certificate on an enrolled personal subscription
  receiver. The certificate must keep the enrolled key and name and end later, and
  the enrolled certificate is retained as `listener.enrolled.pem`. Previously the
  Worker refused every receiver change except the ingress, so an expiring
  certificate could not be replaced. The enrolled handoff credential stays valid
  after the renewal, while TLS pins the renewed certificate. No migration is needed.
- Let a Build run be sealed with `compactRevisions` in its `buildPolicy`. Every
  revision round then states the response limit and may answer with exact
  replacements. A policy without the field keeps its bytes and digest.
  - A replacement whose `find` is missing, repeated or overlapping no longer ends
    such a run. It is left out, and the next reviewer and author receive a bounded
    `unappliedEdits` list. Nothing is matched approximately, and every other rule
    still refuses the whole answer.
  - The engine never approves a candidate that lacks part of its revision or that
    was already sent back. An `accept` for it is recorded as a revision request.
    Without a sealed round left, the run ends without a review.
- Raise the technical bounds of a personal Build request from 262,144 to 524,288
  bytes and words. A final response may use the existing 262,144-byte artifact
  bound. Installed routes, defaults, sealed runs and other routes keep their
  limits. A stored installation override stays within 262,144 (migration 49/1049),
  so there is no migration. The native TLS bridge and the macOS ingress do not
  change.
- Continue a Build run that stopped with `BudgetExhausted` because one answer
  exceeded the sealed response limit. An admitted stage renewal that names that
  exact confirmed attempt retires it once per stage round. The attempt keeps its
  history, usage and settlement, and the same role runs once more.
  - From that stage on, requests state the response limit, and a revising author
    may return exact replacements against its previous text instead of complete
    files. Runs without a retired attempt keep their exact requests.
  - The sender rebind guard accepts this history. No migration is needed.
- Send a Build stage request that exceeds its input limit as compact JSON in a
  smaller form with the same content, and tell a revising author how much edited
  text still fits. A run blocked with `InputLimitExceeded` before the stage was
  registered can continue through an admitted stage renewal.
- Finish `local stop` when a service exits while the Host is reading its start
  time. Previously the command failed and left the sender and PostgreSQL running.
- Return a Build candidate that fails its required checks to its author while a
  sealed revision round is left. Previously the run ended `RequiredChecksFailed`
  and the author never saw the output.
  - The next author revision and its reviewers receive a `failedChecks` report:
    every check outcome and the end of each failed check's output, at most
    4,096 bytes. Control sequences are dropped. Output that resembles a
    credential is withheld. The report is marked as evidence, not instructions.
  - The failure is recorded once per round in the append-only table
    `engineering_verification_failures` (forward migration 60/1060). Candidate
    export accepts the round only with that record.
  - A failure in the last sealed round, or without a remaining verification
    claim, still ends `RequiredChecksFailed`. Incomplete checks still defer.
  - Runs now seal verification claims for every round's candidate. Containment,
    checks and acceptance criteria are unchanged.
- Configure the number of Build revision rounds (`maximumRevisionRounds`, 0–8;
  previously at most 1). The value is sealed with the run:
  - Rounds after the first use the stage roles `author-revision-N` and
    `review-revision-N` and the stage ordinal N. Round 1 keeps its existing names,
    policy digests and candidate format.
  - Each round needs its own author and final-review capacity. A run therefore
    needs `2 + 2 × rounds` attempts of output tokens. More than one round is
    refused for a policy with a nonzero USD limit.
  - A revision identical to an earlier rejected candidate still ends the run. So
    does a revision request in the last sealed round (`ReviewRejected`).
  - Forward migration 59/1059 accepts the new roles in the sender's authority
    function. Earlier migrations are unchanged.
- Renew an admitted Build run whose authority lapsed before its current stage
  was registered. `POST …/renew-admitted-stage` now accepts `operation` without
  `dispatch`. It is refused if any attempt of that stage exists, so it can never
  repeat a request.
- Accept two more run histories in the subscription sender rebind guard:
  - a failed run that keeps an unresolved subscription request after a successor
    finished that stage (the request stays uncertain at its full assumed ceiling);
  - a run blocked on a deadline between revision stages.
- Recover a Build stage that was sent but whose outcome is unresolved
  (option B for replacement F, run `8c5a8283`, whose author revision `557ebd3d`
  was cancelled in flight). Before this change, a run sealed with one attempt per
  stage could never retry such an attempt. This is a general mechanism with no
  run-specific rule:
  - `POST …/renew-admitted-stage?operation=&dispatch=` (owner,
    `workspace:admin`) names the unresolved dispatch, which must be the latest
    attempt of the run's current stage. It carries every earlier accepted stage
    to a new `AuthorityRenewed` checkpoint: the author as before, and a review or
    author revision through the new `BuildStageCarryover`. It records the
    dispatch (`RenewedUncertainDispatch`) and reopens the run and stage windows
    under a later grant. It settles, releases and attests nothing.
  - `POST …/continue/recovery` with `uncertain=true` registers one successor.
    `BuildStageRecovery.UncertainPredecessor` exempts exactly that predecessor
    from the attempt cap, only across the renewal that fenced it, and only with
    the predecessor's request digest. The renewal is admitted only while the
    predecessor is unresolved (`EngineeringRunEvidence.SentOutcomeUnresolved`). An
    attested-unsent predecessor keeps its own rule; the two never combine.
  - The predecessor keeps its uncertain outcome and assumed-ceiling accounting.
    Only an output confirmed against the current checkpoint is accepted, so a
    late result can only settle its own accounting. Stage outputs remain
    insert-only, keyed by run, stage and ordinal.
  - A late outcome of the fenced predecessor neither withdraws nor blocks a
    registered successor (`Matches(..., predecessorFenced, registered)`). Before
    registration the predecessor's exact version still binds the recovery. A
    later stage renewal treats a fenced attempt like an attested non-send. These
    corrections follow Gemini's review (register §63, BUG-2 and BUG-3). A repeat
    of the same stage renewal operation returns "already renewed" instead of
    `grant-not-later`.
  - The Host's sender rebind guard accepts a Queued, uncancelled run waiting in
    that shape (`RecoverableUncertainRun`), together with its unresolved request.

  New coverage, with no new migration:
  - unit checks `CheckUncertainPredecessorRecovery`;
  - installed journey `TypedNativeUncertainRevision` (registry 14 → 15 bodies),
    in which the revision's connection drops after it is sent and one authorized
    successor completes review, revision and verification;
  - stopped-pilot guard test `test_uncertain_stage_run_rebind.py`;
  - `test_unresolved_run_rebind.py` updated to the new contract: it still refuses
    its four live-run cases with the waiting-run exemption disabled, and the
    complete guard accepts them;
  - a 46-step rehearsal on a cold copy of the pilot database, plus late-outcome
    modes before and after registration.

- Keep a personal Build call running while its catalogue qualification is
  renewed. Replacement F's author revision (run `8c5a8283`) was cancelled after
  263.8 s, 48 ms after a catalogue observation replaced the qualification
  receipt. The scheduler's one-second in-flight authority poll judged the route
  not current. Two transient gaps let an atomic renewal look like lost authority:
  - A reader that opened the former receipt just before the rename found it with
    no remaining link and refused it. `PosixPrivateStorage.OpenReceipt` now
    reads the name again, at most eight times, only in that case. Owner, mode, a
    hard link and a missing receipt are still refused at once.
  - The poll samples `now` once, then reads the receipt again. A renewal observed
    after that sample looked like evidence from the future. A catalogue route
    renewed in place is now qualified from its epoch's activation instant
    (`QualifiedGateway.QualifiedBy`). Every receipt read still refuses an
    observation later than its own clock. Stage authority, member quotes and
    routing use it. Routing reads the observation and its expiry together and
    evaluates at the renewed observation instant when that is later.

  Concurrent publishers of the receipt (the Host's renewal and an operator's
  catalogue read) now stage separate files, so neither can remove or rename the
  other's partly written stage. Withdrawal, credential rotation, a removed
  receipt, expiry, an expired run grant and future evidence still stop an
  in-flight call on the next poll. New checks `QualificationRefreshChecks` (18,
  registered as `native-qualification-refresh`) and installed scenario
  `CatalogueRenewedInFlight` (registry 13 → 14 bodies) reproduce every gap on
  the previous code.

- Serialize generated Build stage requests and the subscription transport
  envelope with compact JSON (`CompactJson`, C1). The default encoder wrote
  HTML-sensitive characters and all non-ASCII text as `\uXXXX`, so source nested
  in a stage request could grow up to sevenfold per byte. The compact writer
  keeps `< > & ' +` and non-ASCII Basic Multilingual Plane text literal, and
  still escapes quotation marks, reverse solidi, controls, U+2028, U+2029 and
  supplementary-plane code points. The parsed values are identical.
  - The size limits, the credential screen, the stage digest and the
    transmitted bytes all use the same compact text. ASCII-only requests are
    byte-identical to the previous encoding.
  - On replacement F's real author output, the review request falls from
    267,697 B to 241,214 B, including 1,644 B of operator evidence.
  - The permit the Worker hands to the dedicated subscription sender now
    escapes its prompt the same way. The Worker, the sender authority and the
    sender each bound a personal permit by the route's request limit plus
    `PermitMetadataBytes` (8,192), which holds only for a compact permit. With
    the default encoder, F's review fit the 262,144-byte request limit but its
    permit did not, so the Worker refused it after the dispatch was committed and
    the job became an uncertain dispatch. The installed rehearsal on F's recorded
    author found this before any live step. The sender still signs, digests and
    parses the exact bytes it receives.
  - Never embed this text in HTML or script.
- Classify a stage request that exceeds an enforced subscription byte or word
  limit as `InputLimitExceeded` (reason 23, C2). The run blocks before any send
  and stays resumable to the same stage. Previously the request was silently
  unresolvable until the stage window closed, and the run then blocked with a
  misleading `ExecutionDeadlineExceeded`. Forward migration 1058
  (`build_input_limit_reason`) widens the `engineering_runs.blocked_reason`
  check to 1..23. Scheduled-job and revocation reason codes still stop at 22.
- Let a review-stage renewal carry a completed author forward (C3). When a
  typed Build run is blocked at Review and its review was never dispatched,
  `renew-admitted-review` can record the run's single settled author (exact
  dispatch, receipt, staged output digest, source and original checkpoint) in
  the renewed checkpoint. The review, revision and final review then reuse that
  author output instead of sending a new author call.
  - Registering or dispatching another author under the carried checkpoint is
    refused.
  - Capacity is reserved only for the remaining stages. The author keeps its
    original reservation and settlement, and no other job, reservation or
    settlement changes.
  - The renewal accepts an optional `text/plain` UTF-8 body of at most 4,096
    bytes with bounded operator review evidence. It refuses blank text, NUL,
    invalid UTF-8 and credential patterns.
  - The evidence is recorded with its SHA-256 and passed to the reviewer and
    reviser as evidence to verify, not as instructions. A later renewal can
    replace it, and an identical replay is idempotent.
  - The store-level stage authority check now confirms a carried author against
    its original checkpoint, output row and receipt.
- Bound a personal execution renewal by the 60-minute personal Build lease
  maximum instead of a fixed 12 minutes. Every personal stage needs the route's
  whole execution bound of grant left when it is dispatched. The pilot's
  900-second route therefore could never dispatch even a review under a
  12-minute renewal, and a review, revision and final review need about
  50 minutes. The 12-minute limit dates from 300-second routes, like migration
  1056's 300-second sender cap. A renewal must still start after the original
  expiry, end within the active provider grant and bind the exact sealed
  intent. The `accepted-intent-execution-renewal` boundary now checks that a
  60-minute window is accepted and one tick more is refused.
- Let a subscription sender rebind proceed while a Build run waits, blocked at
  Review, for its carried-author renewal. A credential refresh needs a sender
  rebind, but the Host's mixed-history guard (`MixedSubscriptionHistory`)
  treated such a run's Queued job as live history. It refused the rotation the
  recovery depends on, and the only alternative was to cancel the run. The guard
  now also treats as inert a run that meets all of these conditions:
  - its job is Queued, governed and never claimed, dispatched or leased;
  - its lifecycle is Blocked at Review on ExecutionDeadlineExceeded or
    RunDeadlineExceeded and resumes to Reviewing;
  - it holds, settles and publishes nothing itself;
  - every one of its stage attempts (at least one) is an author attempt that is
    Completed, governed, confirmed and terminally settled with nothing held.

  Such a run's sealed policy names its former qualification, so it can send
  nothing under the new one until `renew-admitted-review` proves continuity. A
  review or other attempt, a claim, a live, unsettled or holding attempt, a
  publication intent, and any other lifecycle, stage, reason or resume target
  still refuse. New explicit pilot regression `test_resumable_run_rebind.py`:
  3 accepted, 20 refused, including three weakened clauses.
- Add `V093CompactStageRequest` (31 adversarial serialization, envelope,
  sender-permit, exact boundary and evidence-bound checks) and the T05 PostgreSQL class
  `T05CarriedBuildAuthorAcceptance` (both lineages). Add the installed in-flight
  class `TypedNativeCarriedAuthor` at pilot timing, and the optional class
  `TypedNativeCarriedFAuthor`, which replays a recorded author artifact supplied
  through private environment inputs and skips without them. The in-process
  remote SCM fixture can serve a supplied issue body. Migration inventory
  assertions now expect 58 portable migrations.
- Raise the restricted PostgreSQL sender authorization window to the 900-second
  technical transport bound with forward migration 1057
  (`sender_execution_window_bound`). Migration 1056's
  `orchestration.read_subscription_sender_dispatch` still refused any sealed
  `ExecutionSeconds` above 300 (`reason=execution-window`), so replacement D's
  900-second author (run 5633945e) was refused before transmission. This was the
  fourth enforcement point of the old 300-second limit. The C# sender check
  already allowed `PersonalBuildTechnicalBounds.TransportSeconds`.
  - 1057 is 1056 with one predicate changed (`> 300` to `> 900`). It keeps the
    same signature, grants, refusal reasons and owner; the request deadline must
    still fit inside the sealed window and the job lease.
  - Historical migration checksums are unchanged. The portable boundary accepts
    the new function body digest `57e4d000…` from 1057 on.
- Block a Build run whose stage attempt the sender attested as never sent, once
  no approved recovery could still start and finish inside the pinned stage and
  run windows. The run moves to `Blocked` with `ExecutionDeadlineExceeded`
  (or `RunDeadlineExceeded`), resumable to the same stage, instead of staying in
  `Authoring` with a pending review indefinitely. While a successor still fits,
  the run waits for an approved `/continue/recovery` as before. The unsent
  attempt, its zero settlement, its history and every reservation are unchanged,
  and no new attempt or send is made. Review-stage renewal already accepts this
  blocked state.
- Add installed coverage in `test_personal_build_inflight_authority.py`:
  - `TypedNativeLongAuthor`: a sealed 900-second window admits an author whose
    synthetic provider answers after 330 seconds, through the real restricted
    sender role. While that author is in flight, the database authorizes the
    exact request and refuses an expired deadline (`deadline-passed`), a wrong
    epoch (`sender-role`), a wrong dispatch and a deadline beyond the lease
    (`job-lease-state`), the runtime role, and, after settlement, the same
    request again.
  - `TypedNativeUnsentAuthorBlocks`: a database-refused author is fenced as not
    sent, waits while recovery is possible, and then blocks with
    `ExecutionDeadlineExceeded` without a new attempt, send or reservation.
- Migration inventory assertions now expect 57 portable migrations.
- Extend the unresolved-run rebind regression to histories with several cut-off
  runs. The subject is the run still live, or the last one, and every other run
  must already be cancelled. A new negative case per other run checks that
  making it live again refuses the rebind. On the stopped pilot, with run C live
  and run B cancelled, the current history is refused and 41 variants are
  refused. On a replica after cancelling run C, the history is accepted and the
  terminal and blocked regressions pass.
- Make the personal subscription transfer bound configurable up to 900 seconds.
  It was fixed at 300 seconds in three places: the managed technical bound, the
  native bridge and the macOS ingress (310 seconds). Two consecutive Issue #50
  author requests were cut off there at 298.5 seconds.
  - The bridge adds `ox_curl_transfer_revocation_v2`, which takes an explicit
    1–900 second bound. Version 1 and the gateway export keep 300 seconds.
  - The pinned subscription transport passes the route's `timeoutSeconds`. It
    fails closed when the pinned library lacks version 2 and the bound exceeds
    300 seconds.
  - The sender refuses `hybrid-required` routes above 300 seconds.
  - The ingress accepts connection windows up to 910 seconds.
  - Interrupted native transfers now log only the count of received body bytes.
  - Configured values are unchanged, so behaviour stays the same until an
    operator raises them.
  - Contract change: the Build lifecycle check now rejects a provider stage of
    901 seconds instead of 301, and accepts 900.
  - New coverage:
    - a ctypes check of the bridge's v2 and v1 exports;
    - a managed loopback fixture for version selection, fail-closed refusal and
      byte counts;
    - an ingress invocation-bound test.
- Correct the embedded migration identity check: it listed migrations 1–52, but
  migrations 53–56 were added on 2026-12-20/21 without updating it, so
  `MigrationTwoEmbedsRelationalAndPrivilegeBoundaries` had failed since
  0e5a81bc. The exact ordered list and both checksum assertions are unchanged.

- Fix the installed personal and mixed workflow fixtures. They start the funded
  recipient without `run_build`, so the recipient's interruption fields were
  unset and `PersonalRevision` raised AttributeError. That defect dates from
  2a84800b. `FundedImportedBuild` now declares no-interruption defaults, which
  `run_build` still replaces for each run. No assertion changed.
- Accept, during stopped-pilot disabled-sender rebind, a cancelled Build run
  that was interrupted at or before a provider stage whose personal
  subscription request is unresolved. This is a general recovery rule, not a
  run-specific exception. The run job must be exactly what `run cancel` leaves:
  Cancelled, terminally confirmed, governed, never claimed, with no dispatch or
  lease. The run must be this owner's remote-git Build with a source baseline
  and policy digest. Its lifecycle must be Admitted through Revising, or Blocked
  with one of those as the resume target for a recoverable reason. It must have
  at least one stage attempt and hold no reservation, settlement or draft
  intent. Each stage attempt must be either Completed, confirmed and terminally
  settled with nothing held, or an unresolved personal subscription request:
  - ReconciliationRequired (UncertainDispatch), claimed once and unconfirmed,
    with its lease expired;
  - its latest event the exact Dispatched binding, including the recomputed
    reservation digest;
  - output tokens on both the global and provider accounts at the assumed
    ceiling, with nothing held;
  - no terminal settlement, no reported usage and no legacy adoption.

  Cancellation is not evidence that the request was not sent. The request stays
  uncertain and counted at its full assumed ceiling, and its sender claim still
  refuses a second send. Each of these still refuses: a Queued, unconfirmed,
  Rejected or claimed run job; a Verifying or later lifecycle; a holding, leased,
  dispatching, reported, pending, single-scope, metered or foreign stage; and
  any unrelated live or unsettled operation. A cancelled blocked run whose
  stage attempts all completed and settled is now accepted too (a documented
  contract change in `test_blocked_run_rebind.py`). A live stage still refuses.

- Accept a cancelled Build run that the scheduler blocked before any stage
  existed during stopped-pilot disabled-sender rebind. The lifecycle must be
  Blocked by ExecutionDeadlineExceeded or RunDeadlineExceeded. The job must be
  Cancelled and terminally confirmed, as `run cancel` leaves an undispatched
  job, and also governed and never claimed. No stage job may exist for the run,
  and it must hold no reservation, settlement or draft intent. Each of these
  still refuses:
  - a Queued blocked run;
  - an unconfirmed or Rejected job;
  - any other block reason or lifecycle;
  - a claim, stage job, reservation or draft intent;
  - a confirmed job on a finished lifecycle.

- Add the engineer CLI command `task assign TASK REVISION OWNER [DELEGATE]`
  (or `none`) for the existing backlog assignment endpoint. A workspace
  administrator can re-confirm a local assignment after the issue text changes;
  the service rebinds it to the current issue revision. The request carries the
  exact backlog revision and no body, and a stale revision is a conflict.

- Accept a terminal, fully settled Build run during stopped-pilot
  disabled-sender rebind. The run's job must be Rejected or Cancelled and its
  lifecycle Failed or Cancelled. It must never have been claimed, and it must
  hold no reservation, settlement or publication intent of its own. Every
  stage attempt must be Completed, governed, confirmed and terminally settled
  for the same provider with nothing held. An unsettled, holding, foreign or
  ungoverned stage still refuses the rebind, as does any change to the
  retained quarantines.

- Let a stopped personal installation recover locally after its provider
  credential expired, without allowing inference. When both admission and
  dispatch are closed, the Host checks the subscription sender with the new
  `provider-check-recovery-personal-subscription` Worker operation. That check,
  journal outcome reads, ingress start and timeout shutdown accept an expired
  grant only for authenticated local recovery of a route with a personal Build
  budget. Such a route registers disabled, is never proposed for routing and is
  available only while its qualification is current. The ordinary sender
  check, catalogue opening, metered workspaces and every dispatch still refuse
  an expired grant. Before, a closed start refused at the sender check, so an
  operator could not reconcile a never-sent review before rotating the
  credential, and the rotation's sender rebind refused while that review was
  unreconciled.
- The Host's mixed-history sender rebind guard now accepts an adopted successor
  whose stage attempts are each an exact authenticated non-send. Each attempt
  must be Completed, governed and on the same provider, terminally settled as
  `build-not-sent` for its own dispatch, without any other terminal settlement
  or a provisional record that reports usage, and with every reservation
  released at zero use. A provider receipt, an uncertain attempt, an unsettled
  sibling or a retained hold still refuses. The guard SQL uses block comments
  only, because operators run it with its lines joined.
- A fully closed personal Host can now start when its provider grant and
  catalogue observation have both expired (C7c). Startup provisioning keeps
  the owner's pinned personal output policy for the current credential epoch
  only in a closed local-recovery process. Before, the provisioning stage
  required a current model qualification, so a closed start of the pilot
  refused at `personal-execution-provisioning`. The route still registers
  disabled and refuses inference. An open process, or a fenced or withdrawn
  epoch, still refuses. No migration changed.
- Five registered PostgreSQL suites expected exactly 53 portable migrations.
  That count has been stale since migration 1054, so each suite stopped at
  setup without running a check. They now expect the full catalogue of 56:
  qualified direct intent grant, personal execution provisioning, managed
  execution capacity, personal metered capacity and the V07 guardrail
  handoff.

- Recover a Build stage dispatch that the native sender never sent, without
  spending an attempt or creating another run. The Worker no longer stamps an
  installed stable route on a dispatch whose run was admitted on the exact
  route. Local pre-transmission refusals are logged with structured reason
  codes and kept separate from provider rejections; forward migrations 56/1056
  add database refusal reasons. When an operator reconciles an unclaimed
  permit, the sender fences it and attests it as not sent. Confluxor settles
  the stage at zero usage, renews the admitted review and admits one approved
  recovery under the renewed checkpoint. The stage attempt limit counts only
  dispatches that may have been sent; uncertain dispatches keep their
  reconciliation requirement and holds. An administrator receipt resolution
  that settles from an authenticated provider outcome now returns its
  result. Before, the response check accepted only recorded-receipt
  resolutions and returned 409 after a committed settlement. Renewal and
  recovery refusals are logged with structured reasons. A continuation whose
  caller's identity lapses mid-request, for example after a client deadline,
  no longer records an `ArtifactIntegrityError` fault for an adopted or
  accepted stage output. Before, that fault permanently blocked the run.

- Keep a committed Build stage continuation running when its client disconnects.
  The `/continue` and `/continue/recovery` routes now stop a dispatched provider
  effect only on Host drain, as the engineering pump already did; `run continue`
  and `assist continue` use the existing bounded extended CLI deadline. Before
  this change the CLI's ten-second private-loopback header deadline aborted an
  inline review and left it `ReconciliationRequired` with unknown usage. Slow
  CLI-driven and pump-driven installed review journeys cover the defect.

- Classify an inert, source-sealed legacy Build successor during stopped-pilot
  disabled-sender credential rotation. The original uncertain reviewer must
  remain verified by the mixed-history manifest. A successor review child,
  reservation, settlement or draft intent still refuses this rebind.

- Add a bounded admitted-review authority renewal checkpoint for an imported
  Build whose author is already adopted. A compatible personal subscription
  grant can refresh the same run's review launch and run deadlines without
  clearing historical holds or creating a review child. Forward migrations
  55/1055 add the checkpoint kind. The installed four-process personal
  rotation and synthetic draft journey passed offline before pilot packaging.

- Verify the installed legacy Build journey through Host APIs, a retained
  uncertain reviewer, a distinct successor review, Docker verification,
  candidate commit and native draft. Correct adoption of pre-lifecycle runs
  and their unclassified historical consumption holds. Rebind a verified
  author response to the successor's separately sealed source revision.
  Qualified loopback source and draft fixtures now run through the installed
  test Host under the disposable database guard.

- Allow a typed legacy Build successor to carry a source-sealed issue instruction
  absent from its predecessor artifact only when its content revision matches
  the pinned successor intent. Both complete source artifacts remain hash verified;
  changed files, Git identity and an instruction mismatch still refuse adoption.

- Admit a sealed legacy Build successor under a closed dispatch gate for
  effect-free author adoption. Provider revocation and admission closure remain
  effective; independent review still requires separate dispatch authority.

- Correct legacy Build adoption for separately sealed predecessor and
  successor source artifacts. Each SHA-256 remains verified; only run ID and
  capture time are excluded from semantic source comparison. The original
  uncertain review and reservations remain unchanged.

- Allow disabled-sender mixed-history rebinding to retain an expired personal
  qualification that deferred before any claim, dispatch, reservation or
  settlement. The inert record stays durable; active or uncertain work still
  requires its exact protected history binding.

- Preserve the pinned uncertain legacy review as local qualification occupancy
  only when its same-run author is completed and terminally settled, and the
  review dispatch and full unknown-usage holds remain intact. This closes the
  isolated pilot qualification gap without replaying either stage.

- Accept an explicitly listed uncertain legacy reviewer during a disabled
  subscription-sender rebind only when its same-run author has terminal
  settlement and no retained hold. Other active sibling attempts still refuse
  the rebind. This closes the isolated pilot's post-author credential rotation
  boundary without clearing unknown review usage.

- Add forward migrations 54 and 1054 and an explicit legacy Build author
  adoption receipt. A typed successor can enter independent review using the
  verified original author artifact and sealed source. The original run,
  uncertain reviewer and reservations remain immutable. Legacy successors
  cannot dispatch another author while adoption is pending.

- Authorize typed Build dispatches through the existing restricted subscription
  sender with forward migrations 53 and 1053. Bind the sender to the durable
  attempt, active task head, stable route and exact credential generation.

- Keep migrated Build history visible to its authorized owner. Ambiguous
  legacy runs show the recorded block and original stage evidence without
  acquiring an execution policy or new deadline.

- Bound remote source authority checks by the pinned capture, stage launch,
  and publication operation windows for policy-bound Builds.

- Persist terminal Build failures for unusable author output and a revision
  that repeats the previous diff. Preserve actual settled usage and prevent
  verification or draft materialization from rejected work.

- Report authority renewal separately from revoked authority before a new
  inference stage. A failed renewal leaves previously settled work in place.

- Apply the contained local verification slot to policy-bound Builds across
  qualified funding routes. Verification can continue from settled review
  evidence after the inference route is disabled or expires.

- Let a policy-bound personal Worker start with its authenticated catalogue
  route closed after observation expiry. A permitted renewal can restore
  readiness without restarting the Worker or replacing the enrollment.

- Keep signed provider metadata readable after expiry for admitted Builds.
  Expired routes remain disabled on restart while local verification and
  publication continue under their own authority.
- Resume a claimed draft branch intent after confirming its ref is absent.
  The native writer can create only the exact approved ref and commit, and
  checks the target again before the push.

- Expose confirmed usage, assumed ceiling exposure, effective commitment and
  unresolved usage separately in the existing owner capacity view.

- Persist canonical stage evidence digests so a settled author or reviewer
  can advance the Build immediately after a restart. Preserve the existing
  provider request identifier and diff protocol.

- Use the same bounded pinned read for historical personal output manifests in
  the host, Worker and sender so a ten-entry incident history can start closed.

- Reconcile an interrupted personal Build from the authenticated sender
  journal using the original dispatch identity, including after credential
  rotation. Preserve all reservations if the sender's outcome is unavailable.

- Seal the effective Build input, response and egress limits with the admitted
  stage graph. Reconstruct the local verification plan from that record after
  the live provider route becomes unavailable.

- Continue admitted local verification and exact draft publication after a
  source projection expires. Recheck the sealed revision and real source or
  requester withdrawal before proceeding.

- Report a verified target-branch move before pushing or creating a draft.
  Preserve the exact approved candidate and any prior branch evidence.

- Apply the pinned verification duration through contained checks, artifact
  staging and completion. Bind Docker recovery to the scheduler's local
  verification lease and refuse headless macOS custody in locations requiring
  interactive file consent.

- Add an installation maintenance epoch under the scheduler fence. Maintenance
  requires a closed installation and drained leases, preserves unresolved
  dispatches and reservation accounting, and fences an earlier Worker epoch.

- Show the durable Build position, attempt identities, recovery guidance and
  deadlines in the existing run graph and portal. An expired source observation
  can close new dispatch while the authorized requester reads retained progress.

- Advance policy-bound publication with the existing exact approval, branch
  readback and draft receipt transactions. Use pinned per-stage Git and API
  budgets and retain exact receipt reconciliation after an interrupted effect.

- Record a policy-bound remote Build's exact reviewed commit manifest and
  advance it to the existing draft approval boundary. Refuse replacement of
  the pinned commit or tree, and report missing or corrupt verified artifacts
  as an integrity block.

- Reconstruct admitted imported Build plans from their saved stage graph and
  sealed source. Require the original policy digest and current workspace
  authority before use. Renew the pinned personal catalogue at child launch
  and keep dispatch closed if renewal fails.
- Save exact known subscription outcomes in the sender's private permit
  ledger. An unacknowledged remote Build dispatch retains uncertain exposure
  even when the Worker reports zero acknowledged starts.

- Seal the exact GitHub issue instruction with the Build source artifact.
  Derive stage and successor queue deadlines from durable timestamps, and
  check scoped revocation before starting stages or accepting new outputs.

- Give policy-bound inference-free verification its own local scheduler slot.
  An occupied verification slot defers the run without reserving inference
  concurrency or tokens.

- Allow an explicitly approved, bounded successor for an uncertain Build
  stage. Preserve the original dispatch and accepted earlier outputs. Refuse
  duplicates and block the successor before sending if the original settles.

- Bound policy-enabled source capture to the original admission time and
  reject late sealing while preserving exact sealed-source replay.
- Validate the optional versioned `buildPolicy` in pinned engineering profile
  configuration and include the policy in the profile identity.

- Persist exact generated Build attempts and accepted output digests for
  policy-bound runs. Reuse verified stage output on continuation. Release
  local occupancy on uncertainty while retaining the metered consumption hold.
  Count conservative token exposure separately from confirmed consumption in
  subsequent admission decisions.

- Capture a stable GitHub issue content revision separately from its local
  assignment and reader projection. Persist Build policy snapshots and source
  seals in the scheduler's transactions. Preserve exact position when a
  recorded run encounters an isolated artifact or coordination fault.

- Add the reduced V1 Build lifecycle contracts and forward database schema in
  migrations 52 and 1052. Correct storage of `TaskExecutionConflict` and
  classify historical reservations without changing their balances or usage.
- Add an owner-approved repository-only initialization path that verifies the
  private checkpoint without clearing unresolved live effects.
- Fence new execution and publication for unclassified migrated Builds. Keep
  the historical graph and accounting evidence available under existing access
  controls.
- Verify the private remote-candidate commit marker before approving or
  publishing a policy-bound Build. Stop after a valid request to revise when
  the pinned revision budget is zero.
- Let a policy-bound personal catalog pin the stable Build route through
  credential rotation. The Worker still authenticates the current receiver
  epoch before each dispatch.

- Keep the macOS subscription TLS connection open for the installed route's
  qualified execution window, with bounded setup and response overhead.
  Preserve the existing enrollment across an explicitly pinned ingress-only upgrade.

- Revalidate qualification when replaying a direct engineering intent. Imported Build
  successors still reconcile their durable task head before preparing a new grant.

- Verify legacy migration 51 and portable migration 1051 against their
  respective immutable checksums.

- Accept canonical lowercase author recovery permit digests when validating
  mixed history for a disabled personal subscription sender rebind.

- Add a separately pinned version 2 quarantine capacity upgrade, bounded catalogue
  renewal between stages, and strict UTF-8 validation for recovered stage responses.

- Add an opt-in installation budget for qualified personal ChatGPT imported Build. See [dedicated sender configuration](docs/deployment/dedicated-provider-sender.md#personal-imported-build-budgets).

- Add explicit imported Build successors and transactional task ownership. The run graph exposes durable lineage and preserves access to superseded history under current workspace and task authorization.

## V12.1 production qualification

Source acquisition for a sealed personal Build recognizes an equivalent local
projection refreshed after its author checkpoint was recorded. The checkpoint
and original dispatch remain in custody.

A sealed personal Build can bind its unresolved original author to the old
qualification while a verified refresh of the same registration authorizes a
new child. The original dispatch, permit and reservations remain in custody.

The Worker now rechecks original author evidence immediately before issuing a
replacement handoff. Late observed usage, retained output, or changed holds
stop the replacement while its prior outcome remains recorded.

Catalogue-qualified personal imported Build stages have a separate
coordination deadline for source and scheduler checks. The signed provider
window remains 30 seconds. Subscription receiver logs correlate local
transport start, buffered response and interruptions by dispatch.

An explicit personal Build renewal can record one new author checkpoint
for an already sealed run. Scheduler and native permit checks preserve
the first attempt and its reservations. Installed end-to-end verification
of this recovery path is pending.

A pinned personal Build renewal can recognize a refreshed local projection
of an already accepted, sealed task after source registration invalidation.
Execution and publication retain the accepted task revision.

The pinned personal Build inventory can supply a bounded execution window
for one accepted, sealed imported run. First admission records the renewed
grant revision with the original intent and source seal.
The personal execution renewal can verify credential-only rotation of the
same registered grant while preserving the original Build and source pins.

Personal Build startup validates Docker configuration and recovery custody
inside the enrolled profile before opening verifier directories or running the
helper. Private startup logs identify the verifier recovery phase.

The personal Build switch waits for authenticated HTTPS readiness within its existing bounded transition. This gives durable provisioning and verifier recovery time to finish before the Worker binds its listener.

The personal Build transition retains the existing read-only profile alongside its task-bound Build profile. A retained read-only profile has no execution policy. Worker startup logs identify profile inventory and Build policy failures without including policy values.

- Serialize personal managed work sources on one line for exact launchd
  readback during the management-only Build transition.

- Support a private, immutable local verifier image for registered personal
  imported Builds. Add an offline CLI compile fixture with pinned .NET and Python.

- Switch a closed named personal subscription profile to a pinned Build
  selection while retaining its verified sender and PostgreSQL processes.

- Require all original resource holds to remain intact before isolating an
  expired personal qualification's local occupancy. Keep confirmed,
  resource-settled history eligible for closed sender rebinding.

- Carry the verified dispatch identifier into subscription response diagnostics
  and preserve streaming content negotiation through the dedicated sender.
- Preserve three explicitly selected unresolved personal qualification leases
  while isolating only their expired local concurrency occupancy.

- Let a stopped named personal installation lower its registered subscription
  route's output limit. The changed route requires a fresh catalogue pin and
  disabled sender rebind while retaining original quarantined reservations.

- Allow a closed personal sender to bind its renewed qualification when the
  two selected expired qualification dispatches and all holds match durable
  history.

- Preserve both unresolved personal qualification reservations while isolating
  their exact expired local occupancy. Classify subscription response failures
  without logging provider payloads, and retain attributable usage if output
  validation fails.

- Add a pinned native HTTPS transport for the dedicated personal subscription
  receiver and isolate expired local occupancy from one exact unresolved
  qualification while preserving its durable reservations.

- Reserve provider output tokens for the four possible inference stages of
  a personal subscription Build. Its engine verifier reserves local compute
  and concurrency separately.

- Add an isolated scheduler operation for fixed personal subscription
  qualification, with a single claim and the existing provider dispatch
  and accounting fences.
- Expose authenticated qualification start and status commands for a
  separately pinned operation on a closed personal pre-submit profile.

- Allow the account-backed personal owner to read provider eligibility in a
  workspace they administer under the active installation provider-read grant.

- Allow a personal executable remote project policy to bind an imported
  Build to one exact task and revision. Intent creation and downstream
  authority checks enforce the binding.

- Prepare the first credential epoch for a stopped, named personal
  subscription receiver using its authenticated catalogue and exact mounted
  credential. Managed epochs and subsequent rotation retain independent approval.

- Record short-lived authenticated model catalogue evidence for an activated
  personal subscription sender, bound to its installation and credential epoch.
- Let an explicitly selected personal native receiver verify that evidence on
  startup and before upstream dispatch. Keep signed dispatch permits and
  the managed receiver's catalogue and assessment requirements.
- Bind a personal imported Build to that same catalogue epoch in the Worker.
  Existing routing, funding, dispatch, review and engine controls still apply.
- Use the pinned personal listener certificate as the trust anchor for its
  loopback route, retaining TLS 1.3 and hostname verification.
- Keep the stage quote stable when the personal model catalogue is refreshed
  during a Build. Each dispatch still requires fresh catalogue evidence.
- Route qualified imported Builds through native draft preparation. The
  manifest binds the Worker-created commit and its tree to the reviewed
  artifact and requires exact approval before stock publication.

- Use the scoped Contents grant for protected GitHub branch-ref reads and retain redacted status codes for verification. Bind registered model catalogue observations to the current protected app grant.

- Align the registered ChatGPT model catalog's strict HTTPS response limit with the catalog parser and report bounded transport failures.

- Report safe failure categories for registered-model verification. Retain
  the exact-grant catalog visibility and custody checks.
- Verify pinned remote source before submission with the protected Git
  read path. Leave the worktree, issue state and dispatch unchanged.
- Permit signed provider-managed personal subscription on both imported
  Build roles. Retain managed entitlements and independent review.

- Preserve verified personal installation authority when loading a pinned
  engineering generation. Managed installations retain the strict policy.

- Reject overlapping sender configuration and permit-ledger directories at
  native preflight, using the same check as dispatch and app activation.

- Persist the personal subscription policy beside the committed dispatch
  binding so the native sender can read it through the existing scoped
  PostgreSQL function. The receiver still compares the full binding.

- Show the verified provider request, token usage, price revision and final
  debit after private delayed Bedrock reconciliation. Match the signed debit
  to the committed settlement and original reservation before showing it.
- Keep native macOS GitHub intake on Network.framework while the guarded
  encrypted write opens its PostgreSQL authority check outside the TLS
  callback. The request still reaches the socket only under that check.
- Commit output-token capacity for both mixed Build rounds and local
  verification at admission. Subsequent leases and observed use replace
  portions of that commitment under the scheduler lock.
- Allow the enrolled personal Build to verify and export reviewed work using
  an authenticated held Bedrock outcome. Recheck the journal and full
  reservations at the scheduler and export fences. Release completed compute
  slots independently of debit settlement.
- Record the private held Bedrock computation under the scheduler fence.
  The nonterminal record binds dispatch, permit, request, output, usage and
  price without posting a debit or changing any reservation.
- Admit the signed personal ChatGPT reviewer at imported Build configuration
  and preserve both returned token counts in authenticated run reads across
  process restart. Keep the strict reviewer entitlement threshold in managed
  mode.
- Bind provider-managed ChatGPT admission and committed dispatch to the
  signed local personal route. Keep unavailable app billing separate from
  verified computation in the run graph.
- Recognize an explicit signed provider-managed ChatGPT qualification at
  the personal receiver boundary. Worker admission and workflow completion
  for this policy remain pending.

- Record the wire digest for authenticated private Qwen computation and show
  pending debit evidence on a matching imported Build stage with full holds.
  The projection reports billing separately from computation.

- Add an independently qualified personal Qwen request envelope for direct
  regional Bedrock Converse. The Worker and committed sender measure the
  exact request bytes before contact and enforce the signed framing, output
  and all-in monetary limits. The existing 30-second cutoff remains.

- Allow an explicitly pinned metered author and included-usage subscription
  reviewer on a serial imported Build. Bind each role and revision to its
  qualification and recipient. The parent commits both possible paid author
  calls, and the exact stage still needs a committed reservation at dispatch.

- Bind personal Mac sender jobs to a pinned local engineering selection and the
  prepared installation. Add same-grant registered ChatGPT model catalogue
  verification. Installed acceptance and paid-credit enforcement remain open.

- Include admitted imported Build commitments in the member allowance's
  reserved amount. Child holds and confirmed debits replace portions of that
  commitment so the same funds cannot be revoked or counted twice.

- Allow qualified imported Builds to select a dedicated subscription or
  metered sender. Commit the metered ceiling for both possible review rounds
  before admission. Reserve and settle each exact child separately and
  retain unresolved debit for recovery.

- Add an opt-in qualified loopback route for staged imported Builds. Bind
  author and review children to their requests, and check reservations and
  prior settlements at launch. Reserve a local compute slot for each child
  and for the verification lease. The disposable runtime covers GitHub
  intake, revision, recovery after the settled author, and exact export.

- Require a trusted private loopback connection in the CLI before sending a candidate export request.

- Reject remote creation grants that collide with an uncaptured Git path or put a new file below a tracked non-directory.

- Reject generated Build stage evidence when a recorded dispatch or context model differs from the exact stage grant.

- Show accepted imported candidate metadata to the mapped issue owner through the private candidate view. Keep receipt checks at handoff and native draft publication approval separate.

- Recheck the exact imported candidate and its review settlements under the PostgreSQL response delivery lock before disclosing candidate bytes.

- Allow a pinned macOS managed profile with configured work sources to select the existing compatible platform TLS backend.

- Keep GitHub source reconciliation pending when its first request finishes an in-progress incremental scan. The next reconcile request starts the full inventory.

- Let the version 3 imported Build rehearsal request a bounded revision tied to the exact proposal, including CLI, docs and additive regression edits.

- Complete a revised imported Build using the revised author and reviewer dispatches. Export verifies both rounds of settlements, the original revision request and final acceptance.

- Revalidate the exact author and reviewer settlements when reading an accepted imported Build for export or scoped run presentation.

- Recheck the settlements of earlier generated Build stages at scheduler admission, dispatch, Worker handoff and candidate completion. Unconfirmed or contradictory terminal evidence fences dependent work and preserves the original financial record.

- Require exact staged reviewer acceptance before exporting an imported Build. Use the same verified candidate evidence for bounded run observations.

- Bind remote Build prompts to optional UTF-8 excerpts for existing writable files. The Worker reconstructs complete files for protected verification and digest-bound export.

- Add an opt-in deterministic imported Build with separate author and reviewer dispatches. Both terminal settlements and successful protected checks are required before the candidate becomes available for private export.

- Add a private loopback export of exact remote Build review bytes and the pinned Git base. Support individual CLI, onboarding documentation and new independent regression paths in remote Build grants.
- Expose enrolled issue-source checkpoint and one-page synchronization through the CLI using the existing workspace administration endpoints.

- Add an opt-in managed engineering configuration for the private Mac profile. Reuse activated installation grants, scoped GitHub import and draft publication, and the existing provider and funding controls.

- Consolidate the Mac and Builvero production pilots into V12.1. The existing final release guard requires both pilot dispositions alongside the transferred live gates.
- Use the same verified provider receipt for scheduled and administrator-initiated metered reconciliation. This preserves retained output for authorized engineering continuation and prevents a second terminal settlement.

## V1-009 local metered token accounting

- Added local input bounds to the dedicated metered sender, with exact request and tariff checks before inference and actual usage reconciliation through the existing ledger.
- Added the optional pinned GPT-OSS 20B tokenizer contract. Haiku 5.5 and GPT-OSS 20B still require Bedrock wire and billing qualification before use.

## V12 assurance planning

- Require a sanitized ordinary issue in the private Confluxor repository for each distinct confirmed V1 vulnerability, including low severity. Keep sensitive supporting evidence restricted and independently review issue redaction before public release.

## V11 independent preparation

- Add a read-only governance readiness inventory with explicit unverified provenance, remote-enforcement and predecessor blockers. Preserve private development, strict implementations and release controls.
- Register five additive deterministic readiness cases; retain the historical development-profile tests unchanged.

## V10 documentation reconciliation

- Update the root README and technical documentation index to distinguish closed V09 local acceptance from the open V09.1–V09.3 provider and hosted gates, and to state that the repository and product are not publicly released.
- Add a disposition for each of the 24 tracked README files. Identify historical, private operational and public-facing material, and preserve historical evidence and its tested scope.
- Reconcile the current status summaries in the project context, roadmap and acceptance-register introduction with the owner-accepted V09 commit and current V09.1 candidate. Add the complete tracked-path inventory. No product source, provider implementation or platform dependency changed.

## V09.1 local subscription input limits

- Prepare an opt-in PostgreSQL subscription sender authority read with exact enrollment, current dispatch evidence and no direct sender table access. Generated and imported authority projections remain open.

- Bound the ChatGPT subscription preview by its assembled input word count and complete serialized request size. Scoped installation and workspace administrators can inspect and configure the effective limits through the portal or standalone CLI. Workspace overrides can only tighten installation limits.
- Preserve exact metered input and generation checks. Deployed exclusive sender and live usage qualification remain open.

## V09.1 dedicated provider sender

- Bind an explicitly qualified scheduler dispatch to the original reservation before sender handoff. Recheck the persisted binding and current workspace authorization in the PostgreSQL launch transaction. Refuse a fabricated request without the scheduler-owned handoff.

- Add an offline subscription credential activation command for the dedicated service identity. Pin the existing configuration and registered account, fence concurrent dispatch and unresolved refresh, and retain original permit claims when resuming an interrupted activation. Publish through checked directory descriptors and permit recovery with a fresh verified grant for the enrolled account. Durably fence OAuth refresh before provider contact.

- Add a separately operated POSIX sender that reads scoped credentials from private state, accepts one signed request bound to an exact provider, and uses a separate durable permit ledger. Reject granting ACLs, changed payloads, mismatched identities and unqualified framing or tariffs.
- Keep signed permit issuance, deployed credential and egress qualification, and authoritative settlement as separate gates.

## V09.1 preventive provider dispatch

- Refuse unqualified subscription input framing and Bedrock exposure before contacting the configured gateway. Bind the exact subscription wire digest and calculate a conservative USD ceiling from independently signed tariff inputs.
- Consume durable one-use permits before the qualified reference-route handoffs. Keep the original permit after an interrupted or uncertain result.

## V09.1 ChatGPT OAuth certificate revocation

- Allow a pinned native TLS profile for exact OAuth endpoints where the platform cannot establish CRL-only revocation. Require signed current chain revocation evidence before any HTTP transmission. Keep the strict platform transport as the default.

## V09.1 ChatGPT sign-in diagnostics

- Report the failing sign-in stage and, when available, the OAuth HTTP status. Keep credentials, callback contents, provider payloads and exception messages out of diagnostics. Retain the state-validated issued client in the private store before token exchange so interrupted first-time sign-in can reuse it without creating another registration.

## V09.1 ChatGPT subscription preview output limits

- Report generated-output limits separately from local output acceptance. Reject oversized preview results before use and preserve measured usage. The upstream generation limit for this subscription preview is deferred under issue #19. Metered generation caps and all financial controls remain mandatory.

## V09.1 exact-intent grant issuance

- Issue and revalidate source-bound single-author provider grants from explicit pinned management policy. Preserve subscription and metered funding separation and existing protected verification.

## V09.1 native charge reconciliation

- Recover already observed native token usage and signed final debit after coordinator interruption using the original dispatch fence and existing authorized reconciliation. Preserve all holds when the required terminal evidence is missing.
- Preserve exact-dispatch final-charge lookup after model qualification is withdrawn while the issuer's credentials and receipt remain current. Keep new inference fenced and require independently signed final-charge evidence.

## V09.1 native funding authorizations

- Require a temporary AWS session credential with an explicit expiration for every v4 Bedrock mandate before signing the exact inference request.
- Bind the qualified byte and token ceilings and single-request limit into signed native funding authorizations for V09.1.
- Refuse qualified subscription routing when the current entitlement window cannot cover the full scheduled request.
- Reject metered and prepaid gateway invocation ceilings finer than the scheduler’s USD precision before issuer contact.

## V09 final-candidate client corrections

- Bring the production portal within the existing transfer budget with view-scoped reads. Preserve exact decoders, authority cancellation, bounded polling, and confirmed refresh before editing.
- Present readable named-mode activity tables and show exact local delivery completion from its guarded receipt.
- Show the exact protected candidate to the requester on current imported Build run details. Reading the candidate does not require publication scope.
- Accept case-insensitive interactive CLI exit and add fixed troubleshooting hints for client-side failures.
- Keep reporting-table maintenance waits off the scheduler write fence so ordinary engineering and required clarification can proceed.

## V09 managed CLI issuer TLS

- Support optional private CA trust scoped to the exact managed CLI issuer authority and add an issuer discovery check without interactive sign-in. Keep the management API and browser trust separate.

## V09 managed compute provisioning

- Allow a managed deployment operator to pin bounded global and provider compute capacity to the exact catalog and an active workspace administrator. Reuse the existing PostgreSQL scheduling transaction. Keep member allowance and provider funding separately authorized.

## V09 archive recovery preflight

- Refuse to publish an empty CMS backup when OpenSSL exits successfully without producing archive bytes. Require a synthetic round trip with the selected OpenSSL for local restore preparation.

## V09 personal execution provisioning

- Require a pinned personal member allowance and bounded compute plan before opening native engineering effects. Use the existing atomic PostgreSQL scheduler and allowance operations. Qualify zero-dollar deterministic rehearsal separately from provider funding.
- Explain engineering capacity denials in the CLI and portal. Account-backed personal workspace setup and session controls reflect transparent local access.

## V09 personal implementation candidate

- Establish transparent account-backed CLI and native portal sessions with protected per-installation proof and durable owner attribution. Add scoped personal engineering startup, distinct local guarded apply and verified TLS for the isolated deterministic database purpose.
- Keep managed issuer composition and historical native authentication fixtures. Reference-Mac graphical, TLS and integrated installed acceptance remain open.

## V09 architecture decision

- Adopt OS-account-backed personal identity with protected transparent sessions, default-private service and ordinary-user engineering. Reserve native elevation for a separately approved exact OS operation. Preserve historical V07 prompt evidence and V08 deterministic acceptance. This entry records the approved target. The installed correction remains open. [ADR 0049](docs/adr/0049-local-first-personal-identity-and-on-demand-privilege-elevation.md)

## V08 interrupted native batch correction candidate

- Accept the complete AT05 native GitHub sync, signed trigger, refusal,
  replay, protected Build and no-publication journey at `b047322c`.
  Reconcile all eleven V08 journeys and the independent network-main changes;
  keep private integration subject to exact-tip owner authorization.
- Reproduce AT05's immediate-response macOS Network.framework body-read
  failure under the pinned GitHub TLS fixture. Apply the existing bounded
  pending-TLS-record receive rule to guarded work-source sockets. Verify
  100 complete fast-response rounds and denial of a truncated reply.
- Scope compatible work-source socket nonblocking mode to each fenced TLS
  record send, leaving response reads in blocking mode. Add a repeatable
  pinned Network.framework TLS source/observation probe and bounded transport
  error subclasses. AT05 native acceptance was open at that checkpoint.
- Retain the individual AT04 portal and AT07 two-repository native case passes
  at their exact tested revisions. The AT07 continuation passed an explicit
  foreign receipt-read denial and its full deterministic predicate. Record
  the other five unresolved native cases separately.
- Correct the AT08/AT10 verification query's clarification timestamp lookup,
  protect the pre-arm work-source stream write path, and read an accepted
  source-bound Build candidate from exact local verified custody for scoped
  observation. AT08–AT10 subsequently passed; AT05 and AT11 remain open.
- Reconcile the AT09/AT11 outsider CLI preflight denial with direct server
  resource denial. Replace AT10's interface-name oracle with an active
  no-egress probe in the pinned container. Add bounded AT05/AT08/AT10 failure
  classifications without exposing command arguments or response payloads.
- Correct AT11's restore-ledger query to select the immutable settlement
  `observations` column. Retain a fixed-class, fixture-only diagnostic for
  AT05's still unexplained source-unavailable result.
- Accept AT11's complete native restore and operations case at `9ab7b8b7`.
  The AT05 initial sync subsequently passed, reaching signed read-only actor
  denial. Add bounded status and source-read diagnostics for the remaining
  trigger stages while preserving the required HTTP and no-effect assertions.

## V08 private parallel execution and recovery

- Run disjoint project-bound authors through the existing stage scheduler.
  Bind each dispatch to the selected source, requester and recipient.
  Verify the integrated candidate in the pinned Docker executor.
- Protect POSIX artifact reads from linked and special files. Allow a
  configured free-space reserve for new source snapshots while retaining
  prior snapshots for delivery and reconciliation.
- Add the execution boundary, recovery and registration contract suites.
  Preserve the existing cumulative inventory and exact historical receipts.

## V08 private admission and operational verification

- Register the two accepted remote-source cases with independent custody
  evidence at their original tested revisions.
- Keep the portal's exact draft operations within the extended deadline
  and exercise signed GitHub admission through pinned WorkSources fixtures.
- Revalidate direct Build cancellation and operational disclosures under
  existing source-bound authority. Allow the existing parallel generated
  Build to select a protected Docker check.

## V08 private remote delivery and admission

- Bind shipped CLI draft review to the exact sealed remote source, Git
  commit and independently verified candidate. Exercise the pinned stock
  publisher on an isolated HTTPS fixture with the usual exact approval
  and reconciliation controls.
- Preserve complete bounded SCM responses on macOS when TCP closes
  with TLS records pending. Remote acquisition and classical draft
  publication reuse the gateway's existing receive handling.
- Route direct and imported remote Builds through the same project
  profile and stock admission. The portal can review the exact direct
  candidate. A configured signed GitHub label trigger verifies the
  current issue and actor before using existing synchronization and
  admission.

## V08 private remote Build recovery

- Resume protected verification through the existing engineering pump after a
  detached author has settled, using the exact dispatch and stored output.
  Bind a passing review to its immutable candidate reference.
- Materialize a verified manifest on its authorized Git commit in private Git
  custody. Reuse the exact draft approval and reconciliation journal with
  separately configured publication authority.

## V08 private multi-file Build checkpoint

- Add an opt-in protected local Build policy for create, replace, delete,
  rename and selected C#, Python and JavaScript manifest changes.
  Review exposes the verified before and after data. Exact guarded
  apply preflights and journals the whole manifest for file-level
  recovery and preserves subsequent edits.

## V08 private Git source checkpoint

- Seal authorized tracked and explicitly selected untracked local Git
  inputs with HEAD, index and working-tree provenance. The existing stock
  Build can verify that snapshot and refuses stale guarded apply. The
  joined AT02 acceptance remains open.

## V08 private local Build checkpoint

- Route direct local Build through the existing scheduler and offline rehearsal
  provider, independently verify the result, and seal the candidate for guarded
  delivery. The portal can execute, review and approve an exact loopback
  candidate. AT01 passed at the exact owner-native runtime revision.

## V08 private source capture checkpoint

- Capture explicitly listed files from an authorized local directory on private
  loopback installations. Seal exact file bytes and provenance in an immutable
  artifact, keep the original untouched and record an append-only reference.
- Give the affected ordinary macOS regression suites private scratch directories.

## V08 private run intake checkpoint

- Issue server-side task and run IDs for direct prompts and authorized imported
  work items. Bind provisional receipts to an exact project, profile revision
  and requester. Protect concurrent retries and deny legacy registration under
  the reserved run ID. Intake creates no jobs, reservations or provider calls.

## V08 private project administration checkpoint

- Add shared project membership administration with exact revision and replay checks. Withdraw prior project grants after workspace membership changes.
- Configure immutable code-profile revisions from a pinned deployment policy inventory. Profile setup requires explicit policy authorization. Stock-run admission and source acquisition remain open.

## V08 private project metadata checkpoint

- Add opt-in workspace project creation and visibility for the Worker, engineer CLI and signed-in portal. Project creation reuses the scheduler fence and requires current authority for both persistence and receipt delivery. Code-profile routing and direct task admission remain open.
- Expose the existing engineering cancellation endpoint through the CLI and preserve the reconciliation disposition for uncertain effects.

## V08 roadmap reconciliation

- Schedule architecture reconciliation and multi-project execution before installed acceptance. Renumber later milestones, including V10 README reconciliation, while retaining historical evidence and V1 qualification scope.
- Extend the planned public roadmap with V1 local and remote execution and V2 distributed orchestration. Retain the previous change governance and continuous improvement horizons as V3 and V4.

## V07 private packaging candidate

- Record owner acceptance of the provider-free native installation and transfer the outstanding actual provider authentication and explicit funding selection acceptance to V08.1.

- Wait for the exact private PostgreSQL cluster to report ready before verifying the local runtime connection, and resume native acceptance at the diagnostics checkpoint.

- Wait for the owned Worker and a bounded PostgreSQL smart shutdown before reporting local services stopped.

- Guide personal users through Mac sign-in and workspace setup with a prefilled name, reopen their existing workspace without engineering-only requests, and display the approved Confluxor symbol.
- Load the root-owned portal assets installed by the macOS PKG and distinguish console, queue and HTTPS listener startup errors.
- Give the personal PostgreSQL launchd job the same explicit locale as preparation, and report distinct connection, TLS, login, runtime role and catalog errors. The native acceptance procedure can resume with the existing disposable profile.
- Enroll a personal owner on Apple Silicon with a protected Secure Enclave key, verify fresh authority for owner operations, and use the private loopback portal and CLI without an external issuer.
- Offer an explicit nonbillable local queue diagnostic with provider and publication configuration closed.

- Guide isolated Apple Silicon PostgreSQL and loopback TLS preparation with the existing migration and GUI launchd paths. Scope the CLI loopback trust pin to the management API.
- Expose exact-grant exception and expiry history through the current owner and workspace authorization boundaries. Record portable schema transition and separate cutoff restore evidence.

- Stage self-contained engineer CLI and runtime releases, include native package definitions, and provide installed onboarding and separate service lifecycle guidance.
- Page the retained installation governance journal and export authorized redacted governance pages from both clients. [V07 scope](docs/implementation/milestone-v07.md)

## V06.2 technical identity

- Rename current .NET, CLI, portal, environment, deployment and telemetry identities to Confluxor. Retain database migration identities, persisted compatibility and original qualification receipts. [V06.2 scope](docs/implementation/milestone-v06-2.md)

## Private V06 and V06.1 integration

- Keep run graph resources in stable lease and account order. Attribute refused POSIX Git executables to the process adapter before launch. [P39 verification](docs/verification/v06-native-closure-progress.md#p39-engineering-graph-and-adapter-attribution)

- Commit operational disclosure authorization and completion in the same workspace stream after a full response handoff.
- Preserve the accent background and readable text on a hovered primary portal button.

- Commit allowed and completed PostgreSQL workspace response evidence together after a successful bounded HTTP handoff, including when the client immediately closes.
- Share the CLI command check for signed-in and headless installation operations so the published executable can reach its existing evaluation, telemetry profile and provider evidence handlers. [Verification](docs/frontend/v06.1/installation-evaluation.md#headless-cli-verification)
- Expose scoped local provider custody, versioned model discovery and on-demand model qualification in Admin. [Provider model qualifications](docs/frontend/v06.1/provider-model-qualification.md)

- Add optional guarded hybrid HTTPS for typed GitHub and Jira reads through the versioned native bridge. [Source invocation](docs/verification/v06-work-source-invocation.md)
- Add independent local provider custody verification, versioned discovery receipts and separately approved installed model qualifications. [Model qualification](docs/frontend/v06.1/provider-model-qualification.md)

- Retire one exact POSIX provider credential version through the credential epoch and require separately observed upstream denial before activation. [Verification](docs/verification/v06-provider-credential-withdrawal.md)

- Published draft receipts require current reviewer authority through the HTTP body handoff. [Verification](docs/verification/v06-residual-closure.md#published-draft-receipt-handoff)
- Bound stock publication read checks to the exact approved run and retain full proof before claiming, creating a branch, recording draft intent and submitting the draft. [Publication evidence](docs/verification/v06-native-closure-progress.md#stock-publication-remediation)
- Recheck current workspace membership and credit mutation authority immediately before PostgreSQL commits the change and audit. [Evidence](docs/verification/v06-workspace-mutation-commit.md)

- Gate outcome, annotation and redaction receipts separately against current reporting authority and the exact committed operation. [Evidence](docs/verification/v06-report-mutation-receipts.md)

- Bind clarification and backlog/source response bytes to the current scheduler revision, recipient and source freshness. Recheck work-source write authority before commit.

- Add a separately granted provider registration lifecycle for exact signed deployment variants. [Provider registrations](docs/frontend/v06.1/provider-registration.md)
- Add a granted lifecycle for selecting already qualified provider and model configurations across Admin, the CLI and Worker. [Provider configuration](docs/frontend/v06.1/provider-configuration.md)
- Add a separately granted installation incident aggregate in Admin, the CLI and Worker, with retained evaluation coverage and suppression. [Installation incidents](docs/frontend/v06.1/installation-incidents.md)
- Add an independently granted installation trust observation in Admin, the CLI and the Worker API. [Trust access](docs/frontend/v06.1/installation-trust.md)
- Allow an installation-authorized team Administrator to grant or withdraw recipient-specific reads of effective provider eligibility. Bind handoff to the current installation grant, both memberships, exact delegation and expiry.
- Add installation-granted creation of named team workspaces through the Worker, Admin console and headless CLI. Commit the initial administrator, display name and replay evidence in one transaction. [Team workspace authority](docs/frontend/v06.1/team-workspace-creation.md)
- Add a granted installation diagnostic queue observation in Admin, the CLI and the Worker API. [Queue access](docs/frontend/v06.1/installation-queue.md)
- Add a bounded personal provider evidence view for exact assigned runs across the Worker, CLI and portal. [Assigned-run provider evidence](docs/frontend/v06.1/personal-provider-evidence.md)
- Order delegated provider credential acquisition, adapter launch and staged gateway sends against committed workspace and membership withdrawals. Keep uncertain consumption under existing reconciliation.
- Add versioned workspace provider allowlists through scoped Worker and CLI operations. Recheck the current allowlist before admission, fallback, dispatch and provider invocation.
- Add installation-controlled metadata discovery, versioned workspace display names and bounded personal run governance across the Worker, CLI and portal.
- Hold enrolled PostgreSQL credential custody across active runtime checkouts and retire old pools on withdrawal. Keep the database login and trust-reload checks independent.
- Recheck the running credential epoch at installation response handoff. Withdrawal of a TLS-only epoch prevents an already-admitted read from returning data.
- Recheck the bearer at bounded user and service self-identity handoff and require acknowledged decision evidence for governed deployments. [Identity API](docs/implementation/milestone-core.md#direct-management-api)
- Recheck the actual recipient at bounded HTTP handoff for reconciled receipts and settled Analyze and Assist outputs. Serialize enrolled OTLP authorization headers with credential rotation.

- Select retained OIDC profiles, database trust roots, listener credentials and ingress peer/root bindings from the approved process epoch.
- Add an optional POSIX management listener cutover with physical TLS observation and exact retry or rollback under the credential epoch.
- Require an optional managed OIDC observation and retain the approved principal withdrawal floor across Worker restart and rollback.
- Allow an enrolled OIDC operator to withdraw one linked non-owner principal without changing any backend artifact.
- Apply versioned stop-control and enrolled engineering configurations through the Worker, CLI and console; enforce managed global USD ceilings in the scheduler while preserving declared capacity.
- Provision a personal workspace with independent owner reauthentication and a durable owner revocation fence. Recheck membership directory and complete history disclosures at transport handoff.
- Serve the optional unified console from the Worker and expose scoped installation reads and workspace discovery through the CLI.
- Journal delegated source and administrative reconciliation decisions and recheck operational disclosure.
- Preserve server audit settings during fenced PostgreSQL login transitions.
- Check exact frontend case identities and make mutation-driven history refresh cancel pending reads.

[Integrated management contracts](docs/frontend/v06.1/integrated-management.md)

## V06 native remediation and follow-up

- Preserve the existing Git scratch ticket and launch formats with generated JSON, including reflection-disabled recovery.
- Journal exact engineering continuation and incident administration decisions and use scoped PostgreSQL reads for Build authority checks.
- Add private NTFS archive-set coordination, explicit Git HTTPS pinning and strict-profile refusal, and exact public credential artifacts for Worker startup.

[Scope, outcomes and remaining verification](docs/verification/v06-native-closure-progress.md)

## V06 approved mechanisms candidate

- Supply the verified runtime role in the legacy migration transaction while retaining SQL identities.
- Add optional live-session hybrid HTTPS, authenticated Envoy evidence and supervised SSH proof.
- Add queue and disclosure evidence, independent privileged eligibility, POSIX archive-set rotation and credential epoch fencing.
- Preserve separate product and qualification histories and the original production defaults. [Verification](docs/verification/v06-final-candidate.md)

- V06 adds effect-time identity rechecks, optional Windows CMS archive rotation and a synthetic HTTPS named-group check. Five V06 implementation requirements and native qualification remain open. [Overnight verification](docs/verification/v06-overnight.md)

- V06 adds supervised trusted Git and artifact recovery, qualified late provider settlement, branch-only draft continuation and stronger Docker receipt custody. V11 becomes mandatory independent cybersecurity assurance before public V1. [Recovery and verification](docs/verification/v06-execution-recovery-completion.md)

- V06 focused recovery adds pre-start Docker ownership, exact guest outcome replay, bounded engineering drain on polling failure and canonical draft receipt disclosure. [Evidence and open gates](docs/verification/v06-focused-recovery.md)

## V06 residual implementation

- Retry exact draft reconciliation after an uncertain database acknowledgement. Keep the one durable create fence and retain observed receipts across caller withdrawal.
- Recheck current identity at engineering, source, clarification, workspace and accounting effects. Atomically fence new work and allow a bounded engineering drain on Worker shutdown.
- Resume POSIX CMS recipient migration with separately pinned custody inputs and confirmed historical data recovery. Retain the existing strict transport refusal while evaluating connection-bound hybrid evidence.
- Reconcile completed Mac Batch 3 lifecycles and the Windows native hosting contract. Preserve unapplied protected fixture corrections and the existing mandatory inventory.

## V06 Batch 3 development

- Reconcile independently supplied post-cutoff workspace history before recovered access. Keep withdrawal, effect fences and approved cutoff digests independently enforced.
- Recheck durable authority immediately before dispatch and work-source reads. Add focused tests for journal refusal and uncertain commit acknowledgement.
- Add a synthetic loopback funded pilot spanning import, settlement, exact approval and draft reconciliation, plus bounded distribution provenance evidence. Record exact unapplied launchd proposals and the remaining native gates.


## V06 Batch 2 continuation

- Compose optional isolated executable checks for the Windows Worker using a pinned SSH guest policy and a dedicated rootless Hyper-V execution boundary.
- Bind and verify Windows recovery cutoffs across encrypted database and durable runtime state plus the exact release artifact. Restore candidate and queue state into fresh private NTFS staging.
- Select GUI and explicit user-domain Background launchd sessions in the native verification wrapper. Record the independently passing original installed reporting journey and retain both protected corrections as unapplied proposals.

- V06 guardrail restoration and expiry share a workspace lock. The mandatory archive retains duplicate-key denials, and authority requires a durable append.
- V06 candidate artifacts can be checked on private Windows NTFS through verified file handles. Stock Windows engineering and recovery remain pending.
- Added a native focused receipt runner and an SDK-resolved managed cryptographic inventory collector.

## V06 in development

- Count accepted local Builds using terminal candidate settlements and preserve separate engine, review and publication outcomes. Restore the discarded-response error message for existing portal consumers.
- Use private NTFS Git scratch and candidate storage in the stock Windows Worker. Fence engineering admission, dispatch and publication on supervisor stop. Add a native Windows adapter for the existing authenticated CMS profile and retain the independent restore authority. [Batch 2 evidence](docs/verification/v06-product-batch2.md)

- Preserve complete qualified HTTPS responses during macOS .NET 10 peer shutdown and announce discarded portal responses within the current sign-in session. Add a bounded owner-native regression runner.

- Select .NET 10 Network.framework for outbound macOS TLS and expose TLS policy and public CA selection per portable database purpose.
- Verify the supervisor-supplied current revocation digest before restored management access opens. Retain that withdrawal floor for the life of the recovered Worker.
- Discard superseded portal membership results and prevent late requests from repopulating or replacing signed-out workspace state.

- Recorded both corrected native authority bodies at `35081cf` and verified an unapplied proposal for eight cumulative registrations with exact Python body accounting. [V06 closure evidence](docs/verification/v06-implementation-closure.md#corrected-native-authority-evidence-at-35081cf)

- V06 adds early owner restoration for the isolated guardrail diagnostic. The append-only record fences the exact grant and invalidates prior previews.
- V06 pins verified Windows credential handles, rejects hard-linked archive key material, reconciles independent launcher attempts and captures observed PostgreSQL backend turnover. The owner’s native Mac batches verified the installed prepaid and joined pilot journeys at `8dad2175` and recorded two guardrail authority failures. [Receipts and proposals](docs/verification/v06-implementation-closure.md#owner-executed-mac-evidence-at-8dad2175)
Added a purpose-bound private NTFS reader for unattended Windows Worker PostgreSQL credentials. Native use still needs qualification. Reconciled all 39 V06 rows and staged the Intel macOS qualification workload with pinned Intel Chromium assets. [V06 dispositions](docs/audit/v06-requirement-dispositions.md) · [Intel qualification](docs/verification/v06-native-platforms.md#intel-macos-one-host-execution-package)

Recorded native Windows ARM64 management qualification. The stock harness and fresh SCM, NTFS grant and synthetic certificate provisioning passed on the pinned revision. [Windows ARM64 evidence](docs/verification/v06-windows-arm64.md)

Recorded native Windows x64 management lifecycle, loopback TLS, ACL denial, queue recovery and standalone CLI evidence at the pinned candidate. The corrected stock verifier passed using restricted SCM queries and an explicit private fixture ACL. [Windows x64 evidence](docs/verification/v06-windows-x64.md)

Added governance decision retention, purpose-bound database mounts, transport policy, protected cryptographic discovery, authenticated archive recovery and installed cross-client verification. Scoped member listing reduced SQL rows at 10,000 historical jobs from 70,198 to 179. [V06 development evidence](docs/implementation/milestone-v06.md)

Added a private TLS ingress overlay, durable workspace access-denial records, and a redacted PostgreSQL governance export for independent encrypted custody. The Linux P.2 verifier recognizes the single macOS-only ACL skip by exact test name.

Added shared route refusal attribution and scoped evidence for provisioning controls, connector reads, prerequisites, provider preparation, financial conflicts and operator reconciliation. Kept the optional immutable custody configuration outside the runtime. [Governance event coverage](docs/audit/v06-governance-event-coverage.md) · [Synthetic custody setup](docs/deployment/v06-s3-custody-verification.md)

Recorded provider and financial limit refusals, invocation withdrawal and uncertain effects against the trusted dispatch. Added scoped refusal evidence for the enabled repository read guards and provider credential and transport outcomes. [V06 governance qualification](docs/audit/v06-governance-event-coverage.md)

Recorded the optional single-account S3 custody harness and its 13 conclusive successes, including exact-version integrity and encrypted recovery. Both Object Lock attributions remain inconclusive. Definitive Object Lock attribution and independent organizational custody remain public-release blockers. [S3 custody evidence](docs/deployment/v06-s3-custody-verification.md#recorded-single-account-outcomes)

## V1 qualification planning

Registered 21 obligations and transferred the original four final release rows to V10. V09 now owns subtractive engineering, documentation parity and artifact provenance. Added permanent proportional development verification and a bounded private-integration performance disposition. [Versioned qualification contracts](docs/audit/v1-qualification-contracts.md)

## V05 private integration

V04.1 and V05 are integrated for private development. Mandatory performance qualification and complete exact-revision V05 cumulative qualification remain outstanding before public release. [Private integration decision and release blockers](docs/verification/overnight-performance.md#v05-private-integration-decision)

- Verify portable V05 migration stages during pooled runtime checkout. [Compatibility and evidence](docs/verification/v05-runtime-checkouts.md)

- Add versioned identity withdrawal, current membership reads, receipt-bound operator reconciliation, period-aware dispatch, durable security classifications, exact draft lookup and bounded synthetic containment checks. [Implementation and evidence](docs/implementation/milestone-v05.md)

## V04.1 in development

- Read workspace run status and open questions from scoped PostgreSQL projections with current membership and source authority.

- Share one verified PostgreSQL checkout between expiry and eligibility discovery on an empty engineering poll. Recheck eligibility after recovery.

- Register nine scheduling and persistence scalability requirements between V04 and V05. [Scope and acceptance](docs/implementation/milestone-v04-1.md)

## V04 integrated

V04 passed all 59 mandatory native suites on `c80903ea4e4c30c9cb37896f344d09450667bdac` and integrated into private main at `008cf2482a19a285f591667ead21a1d1c29afc4f`. Six separately gated categories remain excluded. Both ordered benchmarks passed all eight original thresholds with 100 measured workflows per arm and 60-second idle windows.

- Capture committed scheduler, financial and review evidence in both PostgreSQL migration lineages. Expose workspace-scoped engineering investigation and instance diagnostics through the management service.
- Add BCL tracing, scoped OTLP export, bounded process history, financial and quality projections, versioned drift baselines and durable incident delivery. Preserve separate T08 outcome semantics.
- Avoid repeated interface configuration discovery on macOS and repeated encoding of retained samples and spans while writing every bounded history snapshot.
- Reduce empty outbox polls to one scoped read on the existing PostgreSQL adapter. Check native IPC headroom once before database verification, retain fixture failure evidence and gate the paired benchmark in both orders.
- Register deterministic signal checks and a paired installed-runtime load gate. [Implementation and evidence](docs/implementation/milestone-v04.md)


V03 corrects the stage graph’s funding attribution for unexecuted revision roles. [Financial evidence](docs/verification/v03-runtime-acceptance.md#workspace-funding-graph-correction)

V03 adds role-specific provider grants, concurrency controls, scoped context receipts and a durable engineering stage graph. Native vendor registration and external acceptance are tracked per route. [Implementation and evidence](docs/implementation/milestone-v03.md)

V02 adds a unified regression inventory, isolated Codex child environments and an opt-in engineering rehearsal through the management worker. See [V02 verification](docs/verification/v02-runtime-acceptance.md).

CORE draft adds revision-bound prerequisites, durable clarification in both
database lineages, scoped management identity and synthetic checks.
Durable workflow and identity integration remain open.


## Unreleased

- Match the stored personal subscription flag at the restricted PostgreSQL sender fence.

- Permit pinned, expired unresolved author holds in personal subscription capacity admission while preserving original reservations and authority checks.

- Allow qualified personal Build routes to use larger revisioned deployment and workspace input limits. Recheck sealed input budgets at both PostgreSQL launch fences.


- Give `run capture-source` a bounded response deadline that covers remote source acquisition. Add a synthetic transport regression for delayed headers and caller cancellation.

- Add v2 source proposals, independent review with bounded revision, qualified local/commercial/prepaid inference, scoped funding contracts, reproducible browser verification and safe milestone branch retirement. Real-model acceptance and native regression remain open. [V02.8](docs/implementation/milestone-v02-8.md)

- Add optional T08 reporting over existing execution/accounting receipts with a
  separate retained evidence journal (additive migrations 10/1010), explicit reviewed
  outcomes/corrections, run-bound follow-up, scoped API/CLI/portal views and three
  deterministic coaching families. Freeze safe weekly aggregate releases and deny
  sparse or changed disclosures; no external telemetry or execution authority.
  [Evidence and limits](docs/verification/t08-outcomes.md)

- Add the T07 review-only pilot package, public-settings validator, monotonic admission,
  dispatch/provider and publication stops, and real disposable PostgreSQL recovery
  rehearsal. Preserve uncertain claims/holds and all runtime authorization. Repair
  source revision serialization with byte-compatible generated metadata. Live
  deployment gates remain open. [Evidence](docs/verification/t07-pilot.md)

- Complete scoped local T05 acceptance: isolate Git configuration from publication,
  fence again after durable claim acquisition, require an open draft on creation,
  correct the portable migration 1009 schema count, and verify direct API publication
  plus both-lineage persistence/restart/grants. Hosted operation remains gated.

- Establish the owner-authorized standing private V1 development profile,
  profile-aware local checks and mandatory strict-governance restoration before
  public release. Preserve strict tooling and product runtime controls.

- Repair reflection-dependent T05 review/publisher serialization, candidate metadata,
  T04 policy binding and scheduling JSON with generated metadata. Preserve v1
  bytes and digests. [Verification](docs/verification/t05-serialization.md)

- Draft T04 authenticated workflow submission and continuation, Docker Build
  checks with fenced candidate evidence, and a transport-injected Bedrock
  Converse adapter. [Open integration gates](docs/implementation/milestone-t04.md)

- Draft requester-only pilot allowances in the B ledger, scoped credit
  administration and UTC activity reporting. Add isolated fixture cases
  and additive migrations. [Open acceptance gates](docs/implementation/milestone-t03.md)

- Draft optional Jira, GitHub and synthetic work sources, durable sync cursors,
  verified account mappings, task ownership history and API backlog views.
  Existing scheduler checks now bind imported work to its current backlog
  revision. Offline integration and live pilot verification are pending.

- Draft T01 workspace membership with revisioned audit, scoped administration,
  revocation checks for admitted work, issuer client allowlists and browser
  PKCE sign-in. [Implementation and open gates](docs/implementation/milestone-t01.md)

- Document the planned team platform and Builvero pilot, including shared
  owner clarification, exact-draft publishing and the optional T08 reporting
  foundation. Design-only revision. Existing acceptance evidence retains its scope.

- Draft Milestone I's scoped G task observations, provider-independent typed
  evidence, accounting, quality, drift and alert evaluation. Backend selection
  and execution evidence are pending. [I draft receipt](docs/verification/milestone-i.md)

- Draft Milestone H offline release evidence guard, synthetic queue benchmarks,
  recovery procedures, cryptographic inventory and private enforcement gates.
  [H draft receipt](docs/verification/milestone-h.md)

- Draft Milestone G opt-in loopback HTTPS management, role-gated task status
  and submission, and restartable local queue checks.
  [G draft receipt](docs/verification/milestone-g.md)

- Draft Milestone F advisory routing over policy-eligible model variants and
  versioned synthetic comparisons, plus bounded author and reviewer checks.
  [F draft receipt](docs/verification/milestone-f.md)

- Draft Milestone E managed operation grants for read-only repository text
  snapshots and fixed synthetic execution. Codex remains gated before strict
  coordinated acquisition. [E draft receipt](docs/verification/milestone-e.md)

- Draft Milestone D's scoped local repository and reviewed history retrieval,
  explicit knowledge promotion, deterministic ranking and output limits.
  Synthetic acceptance and protected merge review remain pending.
  [D draft receipt](docs/verification/milestone-d.md)

- Record P and B as landed on main. Draft Milestone C's optional loopback
  chat adapter, explicit host invocation, B scheduling composition and
  synthetic provider contract checks. All C execution evidence and protected
  review are pending. [C draft receipt](docs/verification/milestone-c.md)

- Verify the exact published P closure tip `bda2994` with 656 hosted passes,
  zero failures and 12 scoped skips; preserve the private, unmerged PR.
- Implement Milestone B: atomic typed resource reservations, durable queue,
  fenced leases, deferral/recovery, append-only settlement and coordinator handoff.
  Add immutable migrations 3/1003 without changing prior SQL or enabling paid
  invocation. Exact protected catalog approval is applied; 507 offline tests, 18 local
  database groups and 890 hosted executions pass with 12 documented platform skips.
  Accept B in its documented scope and publish its private branch; C has not started. [B evidence](docs/verification/milestone-b.md)


- Accept Milestone P's documented implementation scope after six native hosted
  targets, full reference regression and independent checks: 656 passes, zero
  failures, 12 platform-specific skips. Preserve local deployment evidence,
  exact approvals and raw historical audit exit 1. Publish closure on the private
  P branch; verify its own tip before B. Remote integrity App activation remains
  H work. [Closure](docs/verification/milestone-p-closure.md)


- Publish the reviewed P source candidate on the private
  `milestone/p-acceptance-20261203` branch after exact protected admission.
  Hosted checks await verified included Actions capacity; P remains open and
  B is not started. No merge, release or visibility change occurred.

- Verify both interactive test-purpose .NET Keychain reads with unchanged source;
  revalidate retained receipt hashes and source inputs without repeating completed
  builds or suites. Record the operator’s exact approval of four initial protected
  files and reconcile all ten historical differences without rebaselining.
  Hosted acceptance still needs verified Actions capacity; B remains unstarted. [Evidence](docs/verification/milestone-p-publication-readiness.md)

- Reconcile current documentation with the planned end state and add the canonical
  [project context](docs/project-context.md), complete documentation coverage and
  scoped recovery evidence. Record applied approved recovery and governance work
  without resetting historical acceptance or closing unverified P gates.
- Add planned final Milestone I for integrated cost, quality, drift and operational
  observability after H. Keep technology selection open and preserve G, H and
  ADR 0020 obligations. This reconciliation changes documentation only.

- Add the explicit PostgreSQL 17 portable lineage, purpose-bound mounted
  secrets for supported macOS/Linux filesystems, and isolated test
  provisioning. The legacy migration resources and defaults are preserved.
  P.2 verifies the new paths offline and records the remaining live and
  cross-platform gates. [P.2 evidence](docs/verification/milestone-p2.md)

- Add typed deployment profiles, static provider composition, purpose-bound
  credentials and an independently verified tool-free inference fixture.
- Centralise PostgreSQL deployment identities and preserve the legacy
  migration boundary. Add a portable configuration probe and a candidate
  container smoke deployment. [Milestone P](docs/implementation/milestone-p.md)

- At the foundation checkpoint, adopt Orchestrix for the product and propose the
  coordinated mechanical rebrand. The subsequently approved source rename is
  present in commit `1365ce3`; legacy persisted and credential identifiers remain
  governed by the [transition plan](docs/deployment/orchestrix-identifier-transition.md).
- Add a Git-based protected-test gate, standalone governance tests and candidate GitHub workflows and ruleset. Activation remains operator-controlled.
- Put reference worker startup on the landing page and preserve detailed diagrams, capabilities and operational guidance in the technical documentation.

- Document the original default profile and provider-independent composition. ADR 0016 and the expanded Milestone P define the retrospective foundation and Milestone A audit and future independence acceptance criteria. [Alignment evidence](docs/verification/product-direction-alignment.md)

- Adopt Apache-2.0 for Engineering Orchestrator. Add copyright and attribution records, a resolved NuGet licence inventory and default licence metadata for the solution projects. [Licence](LICENSE) · [Third-party notices](THIRD-PARTY-NOTICES.md)
- Establish hardware and platform independence as an architectural requirement and schedule Milestone P before B. Document portable deployment, inference and infrastructure boundaries while retaining the verified macOS and PostgreSQL test scope. [Portability ADR](docs/adr/0015-hardware-and-platform-independence.md) · [Foundation evidence](docs/verification/foundation-update.md)

- Rebuild the project README, architecture diagrams and developer onboarding for the accepted Milestone A test checkpoint. Add offline and non-installing bootstrap profiles and offline diagnostics. [Verification](docs/verification/readme-onboarding.md)

- Record final Milestone A test acceptance with 392 offline tests, 48 live security assertions and 11 live persistence groups passed. Production remains unmigrated. [Final evidence](docs/verification/milestone-a-final.md)

- Bind the provider ID in the PostgreSQL execution insert and share the six typed parameters with replay. Add offline command contract regressions for scoped creation and unscoped replay. Operator live acceptance remains pending. [Verification](docs/verification/milestone-a.md#execution-creation-binding-correction)

- Record 48 of 48 operator-reported operational security checks, migration 2 applied to test only and the failed live repository round trip. Add sanitised operation diagnostics, preserve commit uncertainty across concurrent fixture writes, and require all acceptance groups and the expected rollback SQLSTATE. Correct quota reference classification when a matching execution becomes visible between statements. Verify both immutable migrations in the offline and live entry points. Live persistence acceptance remains pending. [Verification](docs/verification/milestone-a.md)

- Correct Milestone A native Keychain retrieval to match the operator's argument order and 20-second timeout. Preserve ASCII hexadecimal case through PostgreSQL credential consumers and report fixed retrieval failure classifications. The consolidated live run passed 29 of 48 security assertions and stopped before migration 2 and persistence tests. Later independent retrieval and authentication checks succeeded for all four credentials. Live acceptance remains pending. [Verification](docs/verification/milestone-a.md)

- Milestone A adds migration 2, PostgreSQL repositories, atomic lifecycle and resource persistence, and opt-in durable coordinator execution. The test-only live harness provides migration and repository acceptance, effective privilege checks, scoped fixture cleanup and read-only production metadata comparison. Native macOS credential retrieval is an explicit backend for existing credentials. Live acceptance remains pending. [Implementation](docs/implementation/08-milestone-a.md) · [Verification](docs/verification/milestone-a.md)

- Fix PostgreSQL 17.12 password-file compatibility by giving administrative SQL and libpq probes a shared, protected empty regular file for the duration of the command. The previous `/dev/null` warning stopped the live operational verifier before its assertions. The live rerun reached 48 assertions after this correction. It passed 15 and failed 33, beginning with the Swift-backed credential retrieval checks. [Verification evidence](docs/verification/phase-08.3-live.md)

- Phase 8.3.4.9.2 adds offline-verified operational PostgreSQL security checks for populated databases and keeps the 46-check empty-database provisioning default. Records 175 operator-reported live migration assertions and the final production inspection. Migration 1 was applied to test only. Operational live acceptance is pending. [Evidence](docs/verification/phase-08.3-live.md)
- Phase 8.3.4.1.1 enforces owner-only metadata at migration preflight, checks effective runtime history privileges, and reports uncertain lock cleanup when an acknowledgement is lost. Migration pools disable ambient transaction enlistment to protect connector discard. Migration 1 was unapplied at this checkpoint. [Offline verification](docs/verification/phase-08.3.4.1.1.md)
- Phase 8.3.3 embeds migration 1 for the `orchestration`, `accounting` and `observability` schemas, with matching environment ownership and runtime access limited to schema usage. The migration was unapplied at this checkpoint. [Verification](docs/verification/phase-08.3.3.md)
- Phase 8.3.2 adds an explicit PostgreSQL migrator, exact-byte SHA-256 catalog validation, transactional history and advisory locking. Live migration behaviour remains unverified. [Verification](docs/verification/phase-08.3.2.md)
- Phase 8.3.1 pins Npgsql 10.0.4 and adds purpose-bound PostgreSQL options and a composition-owned connection pool. Subsequent operator verification passed the full offline suite and dependency audit. [Verification](docs/verification/phase-08.3.1.md)
- Phase 8.2.8 adds explicit PostgreSQL 17 security setup, recovery, Keychain provisioning and verification procedures. Offline fixture coverage is separate from the 46 prior manual checks. [Verification](docs/verification/phase-08.2.md)
- Phase 8.1 defines optional persistence contracts for project and task metadata, execution history, lifecycle and policy evidence, observed consumption and sanitised quota. It records the proposed PostgreSQL design and crash consistency limits. [Offline verification](docs/verification/phase-08.1.md)

- Phase 7 final verification passed with 213 offline tests, zero build warnings and errors, and successful production policy rejection before provider acquisition. Successful coordinated Codex inference remains blocked pending verified runtime enforcement.

- Phase 7.7.2 clarifies execution mechanisms and inference transport authorisation, records the sanitised security audit, and adds independent regressions for nine missing Codex preventive controls. Strict and proposed bounded requests remain ineligible for production coordinated Codex execution. [Offline verification](docs/verification/phase-07.7.2.md)

- Phase 7.6 moves Codex smoke `execute` into the coordinator with local quota receipt provenance, live catalogue validation for eligible requests and sanitised acceptance and accounting evidence. Static policy denies the current production smoke request before acquisition because Codex lacks confirmed preventive controls. [Offline verification](docs/verification/phase-07.6.md)

- Phase 7.5 adds an execution coordinator with static authorisation, runtime evidence checks, bounded waits, single-attempt dispatch and sanitised acceptance and accounting evidence. Monetary dispatch stays disabled. The CLI migration follows in Phase 7.6. [Offline verification](docs/verification/phase-07.5.md)

- Phase 7.4 adds deterministic subscription, spending and resource budget preflight, scoped monetary limits and future reservation contracts. Atomic accounting remains planned. [Offline verification](docs/verification/phase-07.4.md)

- Phase 7.3 adds static execution policy evaluation, explicit grants, preventive enforcement checks, machine-readable decisions and reusable task profiles. [Offline verification](docs/verification/phase-07.3.md)

- Phase 7.2 adds a provider registry with explicit enablement, static capability filtering and shared lazy initialisation. The registry owns provider disposal. The Codex smoke CLI acquires its agent-only provider through the registry. [Offline verification](docs/verification/phase-07.2.md)

- Phase 7.1 adds provider-independent execution modes and capability descriptors. Existing execution requests default to agent execution. Codex rejects pure inference before starting login or execution subprocesses and declares tool telemetry separately from isolation. Offline verification passed all 32 cases.

- Phase 6.14 verifies live subscription-backed Codex agent execution through the production adapter. The controlled smoke test succeeded in 3.049 seconds with 9886 total tokens, zero observed tool items and zero observed Codex credit deduction. Complete tool isolation remains unverified.

- Phase 6.12 requests ephemeral Codex agent execution with user config skipped and selected integrations and native web search disabled. Adds structured observed tool item counts and coverage to execution results. The smoke test rejects observed tool activity and incomplete or unavailable event evidence. Adapter hardening is offline verified. Production inference and complete tool isolation remain unverified.

- Phase 6.2 adds the Codex smoke-test CLI with sanitised discovery and quota-gated subscription execution. The build and offline command-line guards are verified. Live execution remains unverified.
- Phase 5 documents setup, configuration, troubleshooting, architecture, contribution and security practices, and Phases 1–4 verification history. Seven ADRs record decisions and their current implementation status.
- Added checkout-safe dependency bootstrap, read-only environment diagnostics and solution-wide offline verification scripts. Expanded Git exclusions for private data and generated artifacts.
- Phase 4 implemented the Codex provider contracts, app-server discovery, subscription CLI execution, and offline fixture suite. Live adapter inference remains pending.
- Phases 1–3 established the Apple Silicon macOS environment, verified CLI subscription inference and JSONL telemetry, and exercised live discovery through a separate probe.

- Verified live production Codex health, model catalogue
  discovery and subscription quota retrieval.
- Added repository-wide line ending and editor conventions.
- Resolved the observed NuGet vulnerability feed warning
  through a successful forced restore.
- Recorded explicit tool authorisation, context orchestration
  and separate execution modes in ADRs 0008-0010.
- Inspected standard and experimental Codex protocol schemas.
  Experimental execution capabilities remain unverified.

<!-- milestone-a-final-acceptance -->

## Milestone A final acceptance - 2026-12-02

- Completed PostgreSQL persistence integration.
- Passed 392 offline regression tests.
- Passed all 48 live security assertions.
- Passed all 11 live persistence verification groups.
- Verified migration integrity and fixture cleanup.
- Preserved production metadata.
- Corrected positional parameter binding in CreateExecutionAsync.

## Private T06 local acceptance — 4 December 2026

- T05 integrated privately at `70c5eff`, preserving the tested tree and history.
- Added optional workspace portal and independently packaged engineer CLI under
  the existing shared API; local client/API and cumulative gates passed.
- Added bounded scoped client read projections and versioned credit adjustment
  receipts. Corrected the existing credit route's body binding under the host's
  zero-body request limit, retaining server authority and ledger semantics.
- Bound displayed review evidence to the exact publication manifest before human approval; added unchanged v1 report digest as review metadata.
- Added ADR 0032 and client configuration/verification documentation.

Registered native verification now resumes witnessed suites on the same revision, reports progress and preserves structured failures. [Verification contract](docs/verification/native-closure.md)

### Historical conditional V11 plan

The current mandatory pre-publication V11 decision supersedes the plan
recorded below. [Current V11 specification](docs/implementation/milestone-v11.md)

- Record the owner-approved conditional extended cybersecurity
  assurance milestone.
- Preserve all existing V1 requirements and release gates.
- Treat Daybreak as optional assessment tooling, subject to access
  approval, rather than a mandatory product dependency.

### Personal pilot compatibility

- Request identity encoding on the personal subscription transport and separate
  event-stream media and encoding failures in redacted dispatch diagnostics.
- Read larger pinned personal launch settings through the existing protected file
  reader when opening the portal. Preserve the fourth quarantined dispatch.

- Validate strictly framed Responses streams with no declared media type on the
  pinned personal transport and preserve the fifth unresolved qualification.
