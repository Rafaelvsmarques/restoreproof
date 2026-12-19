# Security and privacy / Segurança e privacidade

Do not run the demo against production backup, files under judicial proceedings, personal information, secret keys or customer data. Only synthetic samples are included. This program is a learning prototype, not a security product.

| Risk | Implemented mitigation | Residual limitation |
| --- | --- | --- |
| Accidental overwrite | Absent, separate destinations; exclusive creation | Failure can leave partial new directories |
| Corrupt or missing file | File inventory, size and streamed SHA-256 before/after copy | Manifest is unsigned and may be tampered with |
| Path traversal | Canonical portable relative names, case-fold collisions and rejection of links | Trusted local workspace required; concurrent adversarial filesystem mutation not prevented |
| Special files and devices | Ordinary file checks; reject links/reparse points | Not sandboxed; not built for hostile source directories |
| Oversized manifest | 16 MiB and 100,000-entry limit | Local resource usage, disk capacity and very deep directory trees remain operator concerns |
| Sensitive content in output | Reports path and status, not file bytes | Filenames and manifest metadata can be sensitive; store locally |
| Data recovery requirements | Measured drill duration and byte checks | No guarantees of RPO/RTO, full system recovery or compliance |

Use least OS privilege and offline demo directories. Do not share logs or manifests containing sensitive names. Manage disk space in advance and treat failed destination directories as untrusted/incomplete until reviewed. Keep the backup and manifest on independent, access-controlled storage for any future research; consider signatures and immutable retention.

No authentication, remote server, encryption, file locking, secure retention policy, or external log service is implemented. Do not assume that SHA-256 proves author identity or that this lab meets legal evidentiary requirements.

Report suspected issues by creating a generic issue without confidential data or exploit details affecting a real system; coordinate disclosure privately with the repository maintainer if necessary.
