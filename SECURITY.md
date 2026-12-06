# Security policy

## Report a vulnerability

Write to guillaume.meyer@outlook.com. Do not open a public issue.

Include the commit or version, the steps to reproduce, and the impact. I answer
within seven days. A fix ships in the next release tag.

## Scope

In scope: the Python package, the CLI, the search and evaluation harness, the
configuration files, and the workflows in this repository.

Out of scope: the measured robustness of any watermark scheme. The paper studies
whether a mark survives a rewrite. A rewrite that removes a mark is a research
result, not a vulnerability in this repository. Report it to the scheme owner.

Out of scope: [`watermarks-remover`](https://github.com/guillaumemeyer/watermarks-remover),
which carries its own policy.

## Supported versions

The latest release tag gets fixes. Older tags do not.
