# Local test execution / Execução local

Command: `python3 -m unittest discover -s tests -v`

Python 3.12.16

Exit code: 0

```text
test_backup_hashes_count_bytes (test_restoreproof.RestoreProofTests.test_backup_hashes_count_bytes) ... ok
test_cli_end_to_end_and_return_codes (test_restoreproof.RestoreProofTests.test_cli_end_to_end_and_return_codes) ... ok
test_corrupted_backup_not_restored (test_restoreproof.RestoreProofTests.test_corrupted_backup_not_restored) ... ok
test_empty_directory (test_restoreproof.RestoreProofTests.test_empty_directory) ... ok
test_manifest_case_collision (test_restoreproof.RestoreProofTests.test_manifest_case_collision) ... ok
test_manifest_duplicate_json_key (test_restoreproof.RestoreProofTests.test_manifest_duplicate_json_key) ... ok
test_manifest_file_parent_conflict (test_restoreproof.RestoreProofTests.test_manifest_file_parent_conflict) ... ok
test_manifest_invalid_hash_and_size (test_restoreproof.RestoreProofTests.test_manifest_invalid_hash_and_size) ... ok
test_manifest_traversal_and_windows_paths (test_restoreproof.RestoreProofTests.test_manifest_traversal_and_windows_paths) ... ok
test_missing_and_unexpected (test_restoreproof.RestoreProofTests.test_missing_and_unexpected) ... ok
test_modified_same_size (test_restoreproof.RestoreProofTests.test_modified_same_size) ... ok
test_refuse_existing_destination (test_restoreproof.RestoreProofTests.test_refuse_existing_destination) ... ok
test_refuse_nested_paths (test_restoreproof.RestoreProofTests.test_refuse_nested_paths) ... ok
test_restore_does_not_change_source (test_restoreproof.RestoreProofTests.test_restore_does_not_change_source) ... ok
test_symlink_inside_backup_rejected (test_restoreproof.RestoreProofTests.test_symlink_inside_backup_rejected) ... ok
test_symlink_rejected (test_restoreproof.RestoreProofTests.test_symlink_rejected) ... ok
test_verify_clean (test_restoreproof.RestoreProofTests.test_verify_clean) ... ok

----------------------------------------------------------------------
Ran 17 tests in 0.413s

OK
```

CI and Docker files are configured but had not been run in this environment. A passing suite does not certify the system for production or forensic use.
