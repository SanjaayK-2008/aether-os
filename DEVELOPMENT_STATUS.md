# Development status

## Current phase
Compact AETHER OS terminal simulator.

## Completed
- `python main.py` terminal boot and interactive prompt.
- Isolated JSON-backed virtual filesystem with directory and file persistence.
- Basic shell commands: help, pwd, ls, cd, mkdir, touch, cat, echo, rm, cp, mv, tree, grep, wc, and edit.
- Basic pipeline and output redirection support.
- Small system information commands and README.

## Not included in this small build
Realistic scheduling, users and permissions, simulated networking, packages, full shell syntax, backups, and comprehensive tests.

## Known limits
- Compact parser supports simple pipelines, semicolon sequencing, and `>` / `>>` redirection.
- Directory copy/move and advanced editor operations are not implemented.
