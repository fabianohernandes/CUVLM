# CUVLM v0.2.0 Research Preview

**Release candidate; not published.** The authorized modern CUVLM Python
software and original supporting files are licensed under BSD-3-Clause.
CUVLM reproduces selected calculations from published compressible
unsteady aerodynamics. It is
not an experimentally validated or certification-ready tool.

## Release notes

- Six 2D thin-airfoil examples: incidence step, sharp-edged gust,
  one-minus-cosine gust, minus-sine gust, harmonic heave and airfoil–vortex interaction.
- Independently implemented subsonic 3D wing incidence step, with
  transient loads, panel pressures and a separate steady lattice solution.
- Local interactive 2D and 3D laboratory, with conservative interactive
  presets, actual lattice and pressure plots, and CSV and JSON downloads.
- [Verification evidence](validation.md), [solver benchmarks](performance.md),
  and offline examples, including the original 25×25-per-semispan rectangular wing.
- Release preparation adds reproducible lab requirements, isolated server
  workers, and a manual Pages workflow. The aerodynamic methods are unchanged.

The original 2D formulations and historical CUALP development are by
Fabiano Hernandes and Paulo Afonso de Oliveira Soviero. The original 3D
subsonic formulation is by Isaac Figueira Miranda and Soviero. Fabiano
Hernandes created and maintains CUVLM. The research was conducted at the
Instituto Tecnológico de Aeronáutica (ITA), Brazil, under the academic
supervision of Professor Paulo Afonso de Oliveira Soviero. CUVLM is
independent personal research software, not an official project of ITA or ANAC.
Cite version 0.2.0 via the
[software citation metadata](https://github.com/fabianohernandes/CUVLM/blob/main/CITATION.cff)
and the [original publications](references.md) for the method used.

## Server resource limits

Grid, Mach and duration preflight limits in the [laboratory guide](laboratory.md)
remain in force. Independently, each Streamlit server process admits at
most **two active simulations**. Excess requests are rejected immediately
without queueing. Each solve runs in a separate single-threaded BLAS
worker with a **12 s wall-time limit**, a **256 MiB sampled process-tree
RSS limit**, and on Linux a **512 MiB hard worker address-space limit**.
The watchdog stops the worker and any launcher descendants. Sampled RSS
does not bound sub-sample spikes. The server caps each returned worker
payload at 8 MiB and admits one export preparation at a time; each
download is capped at 16 MiB. The lab accepts no uploaded datasets.
These limits do not bound aggregate memory of idle sessions, plot
rendering, downloads already in progress, or multiple server replicas.

## Repository and verification review

- Milestone 14B checked all seven commits reachable from the local branch,
  remote-tracking branch and tag, matching the advertised origin refs.
  The audit covered 69 historical paths and 110 distinct blobs, with no
  paths present only in earlier commits. No archived source, private PDF
  or dataset was identified by path, file signature, or exact private-source
  blob comparison. No matches were found for the credential patterns
  checked. This does not certify external copies, unadvertised refs, or
  licensing rights. The earlier preparation also screened local reflog objects.
- Reviewed the [theory](theory.md), [3D source mapping](wing-source-review.md),
  [tutorials](tutorials.md), [verification record](validation.md),
  [laboratory guide](laboratory.md), and [scientific references](references.md).
  Verification against numerical references is not experimental validation.
  Published comparisons and locally generated screenshots are included;
  the private datasets behind comparisons are not.
- Validated the software citation metadata against CFF 1.2.0. Built the
  package and strict documentation from a checkout containing no private
  source or data directories. Confirmed the offline rectangular reference
  from the installed wheel: initial lift slope 8, final transient
  4.350229, and separate steady result 4.692872 per radian.
- The pinned Python 3.13 clean checkout passed 92 tests on both Windows
  and Ubuntu under WSL; three private reference-data checks skipped as
  expected. The full Windows run with private regressions passed 111
  tests. The Linux Python 3.10 core-only run passed 70 tests, with five
  skips for lab extras or private data.
- Checked the candidate workflow structure and generated Pages artifact
  locally. The GitHub Actions run on the release commit is the remote CI
  gate; the manual Pages deployment is not part of that check.
- The [14B provenance record](cualp-source-review.md#recovered-python-baseline)
  documents the owner's rights confirmation for the modern 2D package.
  No replacement was needed, and archived originals remain excluded.
  The unchanged 3D solver was written independently from the published
  formulation. No third-party copyright/license notice was identified in
  the reviewed project source history; dependencies and external sources
  keep their own terms.
- Milestone 14B reran all 111 regression tests, including the six
  Streamlit 2D workflows and private numerical regressions. Complete
  serialized results from the candidate wheel and pre-license `HEAD`
  were byte-identical for the six 2D cases at Mach 0.5 and 2, and the
  Fig. 4.9 rectangular and Fig. 4.30 swept wing cases. All eight Miranda
  traces again passed the existing digitization envelopes. This changes
  no validation claim. The installed wheel and source distribution carry
  `License-Expression: BSD-3-Clause` and the identical `LICENSE` file;
  neither contains the private materials.

## Local browser and concurrency measurements

Three trials per row on Windows 11/Ryzen 5 5600GT, using headless Edge
against the pinned Python 3.13 lab on loopback. Independent Streamlit
sessions opened the presets in separate tabs and clicked Run together.
Wall time is measured from the first click through the last admitted
session's first rendered load plot. Peak RSS is the maximum sum for
the Streamlit server and its descendants, sampled about every 20 ms
during that interval; it excludes Edge and subsequent export preparation.

| Concurrent sessions | Workload | Admitted / refused per trial | Median wall time (range) | Peak RSS |
|---:|---|---:|---:|---:|
| 1 | Swept wing | 1 / 0 | 2.17 s (1.76–3.24 s) | 212 MiB |
| 2 | Rectangular wing and 2D airfoil–vortex interaction | 2 / 0 | 2.55 s (2.41–3.19 s) | 290 MiB |
| 4 | Both wings, airfoil–vortex interaction and 2D incidence step | 2 / 2 | 2.13 s (1.56–2.21 s) | 285 MiB |

With four sessions, refused requests displayed the busy message in
0.22–0.25 s; a refused session retried successfully after the admitted
jobs finished in every trial. The four-session batch contains only two
completed solves, and which two finish varies; it is not a speedup
measurement. For the swept preset, opening pressure took a median
113 ms; selecting the final time through the updated pressure plot took
391 ms. CSV preparation and complete download took median **297 ms**
and **126 ms** (2.17–2.18 MB); JSON took **240 ms** and **94 ms**
(0.214 MB). Downloads were checked for the expected CSV row count and
JSON time and panel dimensions. The slowest CSV download took 1.15 s.

These are local measurements, not Cloud throughput or memory guarantees.
Repeat the same presets, synchronized submissions, pressure slider change
and verified downloads in approved staging. Measure idle sessions and
downloads as well as running workers before setting host-level quotas.

## Final pre-publication checklist

- [x] Record the owner's decision to preserve existing Git author metadata.
  Do not rewrite history. This decision is not authorization to change visibility.
- [x] Verify the ITA acknowledgment, academic supervision and distinct software
  and scientific credits across the README, docs, lab and citation metadata.
- [x] Record authorization for the modern 2D and 3D packages, app and
  original supporting files. Apply BSD-3-Clause with a 2026 Fabiano
  Hernandes copyright notice and leave excluded materials unlicensed by it.
- [ ] Confirm authorization for the existing Git history before exposing
  it. No excluded archived material was identified in the reachable
  audit, but redistribution rights for each earlier revision have not
  been confirmed. Unless they are confirmed, publish only a reviewed
  snapshot from a separate public repository and keep this development
  history private. Do not rewrite history or force-push.
- [x] Run clean tests, build strict MkDocs, and inspect the local Pages
  artifact. Reuse these results if solver source and inputs are unchanged.
- [ ] Confirm the test workflow on the release commit.
- [ ] Before opening the lab, verify host memory and ingress limits,
  simulations, downloads and concurrent-session behavior in approved
  private staging. This is separate from releasing the software.
- [ ] Obtain explicit final owner approval before changing visibility,
  publishing a GitHub release or deploying externally.

### License scope

The [BSD-3-Clause](https://spdx.org/licenses/BSD-3-Clause.html) grant covers
the current modern Python package (2D, 3D and shared code), Streamlit lab,
original documentation and project-generated illustrations, examples,
tests, reproduction utilities, and original packaging and deployment
configuration that Fabiano Hernandes is authorized to license. The
copyright notice is **Copyright (c) 2026, Fabiano Hernandes**. Software
authorship and institutional acknowledgment are distinct from this grant.

The grant does **not** cover original CUALP Fortran, the archived 2D or 3D
Python scripts, academic papers and dissertations, private source material
or datasets, or any third-party code or content without established rights.
Public links and citations do not change the terms of external materials.
Dependencies are not relicensed and retain their own notices. The grant
does not imply ITA or ANAC ownership, endorsement or sponsorship. INPI
registration is not a release prerequisite at this stage.

## Publish documentation with GitHub Pages

Only after explicit approval:

1. Review, commit and push the approved release files to `main`.
2. In [repository settings](https://github.com/fabianohernandes/CUVLM/settings/pages),
   go to **Pages → Build and deployment → Source → GitHub Actions**.
   If available, require reviewer approval and restrict the `github-pages`
   environment to `main`. A Pages site can be public even when its
   source repository is private; do not dispatch the workflow early.
3. In **Actions → Publish research documentation → Run workflow** select
   `main`. Build uses strict MkDocs and uploads only the generated site.
   The workflow is manual; ordinary pushes do not publish Pages.
4. Open `https://fabianohernandes.github.io/CUVLM/`. Check navigation,
   deep links, PNGs, equation rendering, and the absence of private
   assets. CDN access is needed for MathJax in the visitor's browser.

## Deploy the lab with Streamlit Community Cloud

Only after explicit approval:

1. At [Streamlit Community Cloud](https://share.streamlit.io/), authorize
   the intended GitHub repository and select **Create app**. Choose
   `fabianohernandes/CUVLM`, branch `main`, and `app/laboratory.py` as the
   entry point. Do not select any workflow or script inside a private directory.
2. In **Advanced settings**, choose **Python 3.13** to match the pinned
   root `requirements.txt`. No secrets or external data access is needed.
   Use the desired unique app subdomain. Click **Deploy** only when
   authorized; check the resulting visibility in app settings.
3. In the approved staging environment, submit a 2D case and both wing
   presets, switch pressure times, and download CSV and JSON. Submit
   concurrent requests as separate sessions: verify that extra work is
   refused gracefully, that admitted work completes, and that rejected
   and timed-out work does not leave workers alive.
4. Check RSS, connection limits and logs on the host. The lab's worker
   limits are per server process, not a deployment-wide traffic limit.
   If the host cannot provide enough headroom or control ingress, keep the
   service restricted or use a host with explicit quotas and rate limits.

## Publish the software preview on GitHub

In **Releases → Draft a new release**, set the proposed tag to `v0.2.0`
and target the reviewed commit. Title the draft **CUVLM v0.2.0 Research
Preview**, use the release notes above, and select **Set as a pre-release**.
Keep the draft unpublished until owner approval. If publishing from a
separate snapshot repository, recreate the draft there against its
approved snapshot commit. No PyPI upload is part of this milestone.
