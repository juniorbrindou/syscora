"""Gestion du repository de fichiers par tenant."""
from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path

logger = logging.getLogger("syscora.files")

_TENANTS_ROOT = os.getenv("TENANTS_FILES_ROOT", "./tenants")

_SUBDIRS = ("pdfs", "exports", "uploads", "backups")


class TenantFileService:
    def __init__(self, tenants_root: str | None = None):
        self._root = Path(tenants_root or _TENANTS_ROOT).resolve()

    def get_tenant_root(self, slug: str) -> Path:
        return self._root / slug

    def get_pdfs_dir(self, slug: str) -> Path:
        return self.get_tenant_root(slug) / "pdfs"

    def get_exports_dir(self, slug: str) -> Path:
        return self.get_tenant_root(slug) / "exports"

    def get_uploads_dir(self, slug: str) -> Path:
        return self.get_tenant_root(slug) / "uploads"

    def get_current_logo_path(self, slug: str, prefix: str = "logo_societe") -> Path | None:
        """Retourne le fichier {prefix}.* le plus récent du tenant, s'il existe."""
        uploads_dir = self.get_uploads_dir(slug)
        if not uploads_dir.exists():
            return None
        matches = list(uploads_dir.glob(f"{prefix}.*"))
        if not matches:
            return None
        return max(matches, key=lambda p: p.stat().st_mtime)

    def get_backups_dir(self, slug: str) -> Path:
        return self.get_tenant_root(slug) / "backups"

    def init_tenant_dirs(self, slug: str) -> Path:
        """Crée la structure de répertoires pour un nouveau tenant."""
        root = self.get_tenant_root(slug)
        for sub in _SUBDIRS:
            (root / sub).mkdir(parents=True, exist_ok=True)
        logger.info("Répertoires tenant créés : %s", root)
        return root

    def cleanup_tenant_dirs(self, slug: str) -> None:
        """Supprime tous les fichiers d'un tenant (archivage définitif)."""
        root = self.get_tenant_root(slug)
        if root.exists():
            shutil.rmtree(root)
            logger.info("Répertoires tenant supprimés : %s", root)


# Instance singleton partagée
tenant_file_service = TenantFileService()
