# Bug Report: `sessctl` CLI crashes with `ModuleNotFoundError: No module named 'web3'` on default `pip install openminion`

## Environment
- Package: `openminion==0.1.25` (installed via `pip install openminion` / `uv pip install openminion`, **without** the optional `[blockchain]` extra)
- Python: `3.12.10`
- OS: Windows 11 (reproduces identically on Linux/macOS in any clean venv without `web3`)

## Steps to Reproduce
1. Create a fresh virtual environment and install core `openminion`:
   ```bash
   python -m venv .venv
   .venv/bin/pip install openminion
   ```
2. Run the documented `sessctl` CLI entrypoint (listed in `API_COMPATIBILITY.md` under Public CLI/operator entrypoints):
   ```bash
   sessctl --help
   ```

## Expected Behavior
`sessctl --help` exits with code `0` and displays session management subcommands, since `web3` is an optional extra (`openminion[blockchain]`), not a core dependency in `pyproject.toml`.

## Actual Behavior
`sessctl` crashes immediately at import time before argument parsing:
```text
Traceback (most recent call last):
  File ".../openminion/modules/session/cli.py", line 32, in <module>
    from openminion.tools.blockchain.preparations import purge_blockchain_session_records
  File ".../openminion/tools/blockchain/__init__.py", line 1, in <module>
    from .registrar import REGISTRAR
  File ".../openminion/tools/blockchain/registrar.py", line 27, in <module>
    from .plugin import (
  File ".../openminion/tools/blockchain/plugin.py", line 17, in <module>
    from .resolution import resolve_contract
  File ".../openminion/tools/blockchain/resolution.py", line 10, in <module>
    from web3 import Web3
ModuleNotFoundError: No module named 'web3'
```

## Root Cause
`openminion/tools/blockchain/preparations.py` has **zero** `web3` imports (it only uses stdlib, `openminion.base.config`, and `transaction_schemas`). However, importing any submodule inside `openminion.tools.blockchain` first executes `src/openminion/tools/blockchain/__init__.py`, which eagerly runs `from .registrar import REGISTRAR` -> `plugin.py` -> `resolution.py` -> `from web3 import Web3`.

## Proposed Fix
Convert `src/openminion/tools/blockchain/__init__.py` to lazily export `REGISTRAR` via module-level `__getattr__` (matching the existing pattern in `src/openminion/__init__.py`), and add a unit test verifying `openminion.modules.session.cli` imports cleanly when `web3` is unavailable.

*(I have a minimal patch + regression test ready to submit as a PR once confirmed in scope!)*
