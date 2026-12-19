"""RestoreProof — local file-level backup integrity laboratory."""

from .core import BackupError, create_backup, restore_backup, verify_backup

__all__ = ["BackupError", "create_backup", "restore_backup", "verify_backup"]
