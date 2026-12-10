# Hermes Path Guard

Prevent loose home-directory writes and request approval for sensitive file-tool edits in Hermes Agent.

## Purpose and use cases

Promote organized workspaces and native operator approval for sensitive file edits. The plugin covers native file tools and recognizable shell targets; it is not a filesystem sandbox or a complete shell policy.

Typical use cases:

- Redirect new scripts and repositories away from the home directory root.
- Ask before editing recognized credential files or service configuration through file tools.
- Keep temporary project artifacts inside dedicated working directories.

## Installation

Requires [Hermes Agent](https://github.com/NousResearch/hermes-agent) 1.0 with the native plugin manager.

```bash
hermes plugins install isyuricunha/hermes-path-guard --enable
hermes plugins doctor path-guard --ci
```

## Update and removal

```bash
hermes plugins update path-guard
hermes plugins disable path-guard
```

Use the activation information printed by Hermes. Start a new session when required; restart an existing gateway only when idle if Hermes reports that it is necessary.

## Verification

Run `hermes --run-module unittest discover -s . -p test_compat.py` with Hermes 1.0 installed. Review the plugin and its permissions before enabling it.

## Releases

[![CI](https://github.com/isyuricunha/hermes-path-guard/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/isyuricunha/hermes-path-guard/actions/workflows/test.yml) [![Release](https://img.shields.io/github/v/release/isyuricunha/hermes-path-guard)](https://github.com/isyuricunha/hermes-path-guard/releases)

CI runs offline regression tests against a pinned Hermes runtime. Semantic Release maintains version stamps and the changelog after successful tests on `main`. Releases do not deploy to a running agent.
