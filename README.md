# Multi-Agent Workflow Toolkit

A small, vendor-neutral, local-first Python toolkit for verifiable file handoffs between AI agents, automation scripts, and human reviewers.

**Status:** v0.1.0 prototype. No adoption, downloads, or external integration are claimed.

## 60-second demo

From the repository root, run this with Python 3.10 or later. No install, API key, or network access is required after checkout.

```sh
python examples/quick_demo.py
```

Expected output:

```text
PASS: research -> build -> review -> ready
BLOCKED: report.txt changed after review
```

The demo creates a synthetic report, validates the handoffs and required check, then changes one byte without changing the file size. The second line shows that verification rejected the edit. The demo exits successfully only if both outcomes match. It uses a temporary directory and leaves the checkout unchanged.

All roles and pass statuses are simulated. A matching manifest verifies file integrity against the recorded digest, not the identity of the reviewer or permission to publish.

## Why this exists

Multi-agent workflows often rely on prose messages such as “done” without a portable record of what was delivered, what checks were performed, or whether reviewed files changed. This toolkit provides a shared JSON manifest, artifact integrity checks, and explicit review gates. It can be used alongside Claude Code, ChatGPT, other assistants, or ordinary scripts that can read and write local files. It does not connect to these services or run agents itself.

## Features

- Run identifiers, agent labels, workflow stages, notes, and UTC timestamps.
- SHA-256 and byte-count verification for each listed artifact.
- Explicit pass/fail/pending check records and required-check gates.
- Sequential research → build → review → ready handoff validation.
- Ready transitions require a different agent label and identical reviewed artifact lists.
- Refuses missing artifacts, unsafe paths, symlinks, duplicate paths, and manifest overwrite.
- No runtime dependencies beyond Python 3.10+.

## Quick start

From the repository root, run the following commands (no API key or install needed):

```sh
python -m agentflow create --root examples --run-id demo-001 --agent reviewer --stage review --artifact report.txt --check accuracy=pass --check format=pass --output review.json
python -m agentflow verify --root examples review.json
python -m agentflow gate --root examples --require accuracy --require format review.json
python -m agentflow create --root examples --run-id demo-001 --agent final-checker --stage ready --artifact report.txt --check accuracy=pass --check format=pass --output ready.json
python -m agentflow transition --root examples review.json ready.json
```

The example uses synthetic data and illustrative manually supplied check results. Choose a new run identifier and output filenames for another run. A failed validation exits with status 1. On failure, correct the underlying output or checks and create a new manifest; do not edit old records to disguise failures.

Optional installation: `python -m pip install .` then use `agentflow` instead of `python -m agentflow`.

## Agent integration

1. Give each worker a unique agent label and a shared run ID.
2. Each worker writes its deliverables to a run-specific folder, keeping previous files immutable.
3. Workers create a manifest listing their own files and honestly recorded checks.
4. The next worker verifies the manifest and independently reviews the artifacts.
5. Use `transition` to validate adjacent stages; use `gate` with mandatory check names defined by the workflow owner.
6. Obtain human approval before publishing, spending money, or changing external systems.

## Limitations and trust model

This is a validation utility, not an orchestration server. It does not execute agents, retry tasks automatically, authenticate agent identities, verify semantic accuracy, or prove that declared checks actually ran. A manifest and its files can be changed together by anyone with write access; hashes alone are not signatures. Use trusted, access-controlled storage. Validation is not atomic against concurrent writes and should be run on stable files. A successful gate is not authorization for an external action. The CLI checks each supplied transition; it does not enforce a persistent state machine or require a full historical chain.

## Tests

```sh
python -m unittest discover -s tests -v
```

The included GitHub Actions workflow is configured to run the tests on Python 3.10–3.13 when hosted on GitHub.

## Roadmap

Potential contributions: JSON Schema interoperability, signed manifests, policy files, independent verification adapters, structured failure reports, and a retry coordinator. These features are not implemented yet.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please use synthetic examples and avoid sharing customer data, credentials, proprietary prompts, or other private material.

## License

MIT (see [LICENSE](LICENSE)).
