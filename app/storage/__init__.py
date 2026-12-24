"""Fábrica del backend de almacenamiento según la configuración activa."""
from flask import current_app

from app.storage.base import StorageBackend, StorageError
from app.storage.local import LocalFilesystemStorage
from app.storage.s3_compatible import S3CompatibleStorage


def get_storage_backend(app=None) -> StorageBackend:
    target = app or current_app
    backend_name = target.config.get("STORAGE_BACKEND", "local").lower()
    if backend_name == "local":
        return LocalFilesystemStorage(target.config["LOCAL_UPLOAD_DIR"])
    if backend_name == "s3":
        return S3CompatibleStorage(
            bucket_name=target.config.get("S3_BUCKET_NAME", ""),
            region=target.config.get("S3_REGION", "auto"),
            endpoint_url=target.config.get("S3_ENDPOINT_URL", ""),
            access_key_id=target.config.get("S3_ACCESS_KEY_ID", ""),
            secret_access_key=target.config.get("S3_SECRET_ACCESS_KEY", ""),
            public_base_url=target.config.get("S3_PUBLIC_BASE_URL", ""),
        )
    raise StorageError(f"STORAGE_BACKEND no soportado: {backend_name!r}")


__all__ = ["StorageBackend", "StorageError", "LocalFilesystemStorage", "S3CompatibleStorage", "get_storage_backend"]
