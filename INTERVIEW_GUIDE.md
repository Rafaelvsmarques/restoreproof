# Interview and learning guide / Guia de entrevista e aprendizagem

## What the prototype demonstrates / Competências demonstradas

- IT support and infrastructure: backup validation, restore procedures, troubleshooting and exit codes.
- Software engineering: file IO, structured JSON, error handling, path validation, test design.
- Digital integrity: streaming SHA-256, distinction between inventory and authenticity, traceable validation.
- Suitable discussions: technical support N1/N2, junior automation, infrastructure/operations and digital integrity roles.

These are features in AI-assisted portfolio code, not evidence of personal independent mastery. Reproduce and explain them before using this project in an interview.

## Questions / Perguntas

1. **Why hash each file?** A manifest maps logical paths to bytes. Comparing sizes alone misses same-length corruption; hashes help detect content mismatch.
2. **Why is this not proof of authenticity?** Someone with access to both files and manifest may rewrite both. Independent signed records and trusted custody are additional controls.
3. **Why stream files?** A 1 MiB buffer keeps read memory bounded. The inventory still consumes memory proportional to the number of files.
4. **What is the difference between RTO and RPO?** Recovery time objective concerns downtime target; recovery point objective concerns acceptable data loss/time window. One local restore duration cannot establish both.
5. **What if the backup is corrupted?** Verification reports files as missing, changed or unexpected and refuses to create a restoration directory.
6. **Why reject symbolic links and '..'?** Following links or traversal can escape a trusted root; a portable manifest must not address unrelated directories.
7. **What is still missing?** Authentication, signed manifests, immutable storage, snapshots, permissions/metadata preservation, encryption, concurrent-write defenses, network and operational monitoring.

## Practical exercises

- Predict each command's exit code, run the demo, and compare file hashes using a system utility.
- Add a new isolated test case for a missing file, then explain why it fails before fixing any behavior.
- Read the manifest schema and explain the 16 MiB cap and 100,000-file limit.
- Propose atomic staging and describe a partial-copy recovery strategy before coding.
- For a fictional enterprise, define an RPO/RTO with assumptions and design a realistic restore exercise.

## Truthful profile description

"RestoreProof: AI-assisted Python portfolio prototype for local backup verification, streaming SHA-256 manifests, no-overwrite restoration, structured results and automated tests on synthetic files."

"RestoreProof: protótipo de portfólio Python desenvolvido com assistência de IA, para verificação de backup local, manifesto SHA-256, restauração sem sobrescrita, resultados estruturados e testes automatizados com arquivos fictícios."
