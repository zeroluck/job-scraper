# Repository-scoped unattended operations identity

## Recommended setup

Use a dedicated private GitHub App **owned by `zeroluck`**, installed only on
`zeroluck/job-scraper`. Generate short-lived installation tokens on the always-on
operations host. Keep the GitHub App key separate from CT337's existing database
token signer; neither key belongs in this repository or workflow logs.

This supplies unattended workflow dispatch and runner-secret installation without
depending on a developer's interactive `gh` login. It does not increase LinkedIn
request capacity; shared source pacing and all current recovery limits still apply.

Verified December13: the repository owner is a personal account, `zeroluck`;
repository ID is `1161996872`. Current CLI identity `thomasmaerz` has push access
but **not repository administration**. It cannot stand in for the owner when
registering/installing a private owner-only App.

## Owner registration

Sign in as `zeroluck`, then use this pre-filled registration link:

<https://github.com/settings/apps/new?name=zeroluck-job-scraper-ops&description=Bounded%20workflow%20dispatch%20and%20runner%20credential%20renewal&url=https%3A%2F%2Fgithub.com%2Fzeroluck%2Fjob-scraper&public=false&webhook_active=false&request_oauth_on_install=false&actions=write&contents=read&secrets=write&variables=write>

Review these repository permissions:

| Permission | Level | Purpose |
| --- | --- | --- |
| Actions | Read and write | Dispatch bounded workflows and reconcile actual runs/jobs |
| Contents | Read-only | Resolve and verify the reviewed release SHA |
| Secrets | Read and write | Install `JOB_DATA_API_TOKEN` through GitHub's encrypted-secret API |
| Variables | Read and write | Keep `JOB_DATA_API_TOKEN_EXPIRES_AT` metadata synchronized |
| Metadata | Read-only, implicit | Repository identity |

Select **Only on this account**; disable webhooks and user OAuth authorization.
No organization/account permissions or repository-content write access are needed.
If the name is already taken, choose a unique name without broadening permissions.

After registration:

1. Install on **Only select repositories → `job-scraper`**.
2. Generate the App private key and place it in the protected operations-host
   credential store. Never paste its bytes into chat or print it in a command.
3. Record the non-secret App ID, installation ID and protected key-file path for
   the installer integration. Client ID is not the installation ID.

The Secrets permission is repository-wide, not restricted by GitHub to a single
secret name. The renewal adapter must enforce its own exact repository and
secret/variable allowlists. The dispatcher should receive a reduced-permission
installation token with only Actions write and Contents read, not the App key or
a secret-writing token. Installation tokens expire after one hour and must be
refreshed; do not infer a fixed token length.

## Activation and acceptance

Registering an App alone does not install a production scheduler or renewal hook.
Once the owner-provided installation is available:

1. Verify the installation belongs to the approved App/account, targets repository
   `1161996872`, and has exactly the reviewed permissions. Explicitly scope token
   issuance to this repository and the operation's required permissions.
2. Integrate the constrained CT337 issuer with the existing renewal installer and
   verifier hooks. Database identity remains `jobs` / OID299919 / cluster
   `7701229561420400865`; the existing issuer's role/claim checks remain mandatory.
3. Install only the runner secret and its expiry metadata. Verify by a real
   read-only SDK/health workflow using the repository's installed secret. Record
   success only after that consumer workflow passes; staging/direct-token reads
   alone are insufficient.
4. Exercise installation-token expiration/refresh, failed consumer installation,
   failed readback and alert delivery before enabling durable renewal scheduling.
5. Activate the bounded dispatcher on the always-on host with exact cycle/release
   guards, persistent counters/deadline and duplicate-dispatch reconciliation.
   Coordinate with any live local controller before starting another writer.
6. Verify delivered slots, actual start delay and fixed-cohort progress over24hours.
   Retain independent off-host missing-heartbeat detection as a separate deployment
   gate; a second workflow on GitHub is not a separate provider failure domain.

Current runner credential expiry is `2027-01-04T05:53:45Z`. Existing CT335 stage-only
renewal timers are active; production runner-renewal units are absent. This guide
does not claim App registration, production renewal or always-on dispatcher
activation has occurred.

## Documentation checked

- [Registration URL parameters](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-using-url-parameters)
- [App registration and ownership](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app)
- [Installation-token issuance, scoping and expiry](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app)
- [Repository secret API](https://docs.github.com/en/rest/actions/secrets#create-or-update-a-repository-secret)
