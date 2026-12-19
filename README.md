# RestoreProof

**Laboratório de backup e restauração verificável | Verified file-backup and restoration lab**

RestoreProof é um protótipo de laboratório para comprovar a restauração de arquivos sintéticos em ambiente isolado. Uma cópia sozinha não prova capacidade de recuperação: o sistema cria um inventário SHA-256, detecta alterações e restaura somente após uma verificação bem-sucedida.

RestoreProof is an offline laboratory for verifying recovery of synthetic files. It creates a SHA-256 manifest, detects drift and restores the data into a separate, previously nonexistent directory.

## Run / Executar

Python 3.10+, without third-party dependencies. Execute from the repository root. All examples use fictitious data. For a repeat run, choose new destination names; the program never overwrites an existing directory.

```sh
python -m restoreproof backup examples/synthetic-source demo-backup
python -m restoreproof verify demo-backup
python -m restoreproof restore demo-backup demo-restored
python -m unittest discover -s tests -v
```

No Windows, execute com `py -3` em vez de `python`, se necessário. Não precisa instalar dependências nem usar serviços externos.

On Windows, use `py -3` if Python is installed with the launcher. No external service is required.

### Try an integrity failure / Experimente uma falha de integridade

After the first demo, edit **only** the synthetic copy `demo-backup/data/config.txt`, then run verification again. A modified-file issue is returned, and restoration to another new directory is refused. Never modify a real backup for a test.

Altere somente a cópia fictícia e repita a verificação. O programa identifica a divergência de hash e impede a restauração. Nunca faça esse teste em cópias de produção.

| Command | Role |
| --- | --- |
| `backup SOURCE NEW_DIR` | Creates a separate file copy, validates copied bytes and writes a manifest |
| `verify BACKUP` | Compares actual inventory, sizes and hashes against the manifest |
| `restore BACKUP NEW_DIR` | Validates the backup before copying, then verifies each restored file |

JSON results include counts and byte totals, elapsed time for backup/restore, and file-level verification issues. A zero exit code means success; 1 means integrity failure, and 2 means an invalid operation or filesystem failure.

## Architecture / Arquitetura

```mermaid
flowchart LR
    A[Source directory] --> B[Validated file inventory]
    B --> C[Stream copy + SHA-256]
    C --> D[Backup data]
    C --> E[Versioned JSON manifest]
    D --> F[Verify manifest against bytes]
    E --> F
    F -->|Valid| G[Separate restore directory]
    F -->|Mismatch| H[Report missing modified unexpected files]
    G --> I[Post-copy hash verification]
```

- `restoreproof/core.py`: portable-path validation, inventory, streaming hashes, backup verification and restore.
- `restoreproof/__main__.py`: CLI and machine-readable exit codes.
- `tests/`: unit and integration tests.
- `examples/`: entirely synthetic sample files.
- `docs/ARCHITECTURE.md`: design, business scenario and roadmap.
- `SECURITY.md`: threat model, operating constraints and risk analysis.
- `INTERVIEW_GUIDE.md`: practice and key technical questions.
- `AI_USAGE.md`: development provenance.

## Design choices / Decisões

- Python stdlib: lightweight on modest hardware, offline, no package download.
- SHA-256 streaming: 1 MiB read buffers, supports files larger than RAM.
- Strict manifest validation: portable paths; rejects traversal, symbolic links, duplicate case-insensitive names and file-path conflicts.
- Refuse overwrite/nested restore: prevents common operator mistakes; no deletion or rollback.
- All data is fictional; no real judicial records, credentials, clients or machine secrets.

## Boundaries / Limitações

**No production or forensic guarantee.** This prototype tests file content against a local unsigned manifest. An attacker with write access to both data and manifest can replace both. It is not immutable storage, a disk image, a signature, a chain-of-custody platform, or a disaster recovery service. It does not preserve ACLs, ownership, empty subdirectories, timestamps, hard-link relationships, sparse layouts or other filesystem metadata. No incremental backup, encryption, scheduling, snapshots, multi-user authorization or network transfer. Run on stable local files and trusted, isolated directories; concurrent malicious filesystem mutation is out of scope.

**Sem garantia de produção/pericial.** O manifesto não é assinado; o protótipo não comprova autoria, integridade histórica ou conformidade legal. Não preserva metadados completos do sistema de arquivos e não substitui backups profissionais. Se uma operação falhar após começar a escrita, pode deixar um diretório parcial que deve ser inspecionado por uma pessoa.

## Tests and reproducibility / Testes e reprodutibilidade

Run the command above on a clean checkout. Automated tests cover successful restore, changed/missing/unexpected files, unsafe names, duplicate manifest keys, invalid manifests, symbolic links, collision handling, multi-megabyte binary files and CLI behavior. A GitHub Actions workflow is supplied for Linux/Windows and Python 3.10/3.12; workflow success and Windows/Docker validation must be confirmed separately.

Optional container (build may fetch a public base image; no paid service is required):

```sh
docker build -t restoreproof .
docker run --rm restoreproof --help
```

Bind mounts and target directory permissions must be configured by the operator; the image runs under UID 10001. Docker was not validated in this lab environment.

## License

MIT. See [LICENSE](LICENSE).
