# Talos Audit Service

![CI Status](https://github.com/talosprotocol/talos-audit-service/actions/workflows/ci.yml/badge.svg)

**Repo Role**: Immutable logging and compliance verification service for Talos messages.

## Abstract

The Audit Service provides a tamper-evident record of all message metadata routed through the managed gateway infrastructure. It anchors message hashes to a Merkle tree, enabling post-hoc verification of message existence and timing without revealing content.

## Introduction

Autonomous agents require accountability. The Audit Service ensures that even if an agent goes rogue, the record of its communications cannot be altered. This creates a "trust but verify" environment essential for finance and healthcare applications.

## System Architecture

```mermaid
graph TD
    GW[Gateway] -->|Log Metadata| AS[Audit Service]
    AS -->|Anchor| Merkle[Merkle Tree]
    AS -->|Persist| DB[Database]
```

## Technical Design

### Modules

- **logger**: Ingestion pipeline.
- **merkle**: Tree construction logic.
- **api**: Query interface.

### Data Formats

- **Log Entry**: `{ timestamp, sender_id, recipient_id, message_hash }`

## Evaluation

Evaluation: N/A for this repo.

## Usage

### Local Development

Prerequisites: Python 3.10, 3.11, or 3.12. (Note: `talos-sdk-py` is required and installed via `requirements.txt`).

```bash
# Setup virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies (including editable package)
pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt
pip install -e .

# Run the app
uvicorn src.adapters.http.main:app --reload --host 127.0.0.1 --port 8000

# Run tests & linting
pytest
ruff check .
ruff format .
```

### With Docker

**Port migration.** The standalone image now listens on 8001 by default.
If your deployment expects 8002, set `PORT=8002` as in the root Compose
configuration. The listener and the image health probe both use this setting.
Changing only the published host port leaves the internal listener unchanged.

Build from the Talos parent checkout with the SDK, contracts, config library
and audit service populated. Choose one of the two run commands.

```bash
docker build -f services/audit/Dockerfile -t talos-audit-service .
docker run --rm -p 127.0.0.1:8001:8001 talos-audit-service
# Alternatively, retain the previous port
docker run --rm -e PORT=8002 -p 127.0.0.1:8002:8002 talos-audit-service
```

Check `/health` on the published port. To test both modes without publishing
ports, run the following from the audit service directory after building.

```bash
TALOS_AUDIT_TEST_IMAGE=talos-audit-service python -m pytest -q tests/test_image_ports.py
```

## Operational Interface

- `make test`: Run tests.
- `scripts/test.sh`: CI entrypoint.

## Security Considerations

- **Threat Model**: Insider modification of logs.
- **Guarantees**:
  - **Immutability**: Log entries form a hash chain.

## References

1.  [Talos Wiki](https://github.com/talosprotocol/talos/wiki)
2.  [Audit Explorer](https://github.com/talosprotocol/talos/wiki/Audit-Explorer)

## License

Licensed under the Apache License 2.0. See [LICENSE](LICENSE).

Licensed under the Apache License 2.0. See [LICENSE](LICENSE).

Licensed under the Apache License 2.0. See [LICENSE](LICENSE).
