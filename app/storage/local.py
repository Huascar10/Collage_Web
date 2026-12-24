"""Backend de almacenamiento en sistema de archivos local (solo desarrollo local)."""
from pathlib import Path
from typing import BinaryIO

from app.storage.base import StorageBackend, StorageError


class LocalFilesystemStorage(StorageBackend):
    """Almacena fotografías de forma segura bajo un directorio raíz configurado."""

    def __init__(self, root_dir: str | Path) -> None:
        self.root = Path(root_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, key: str) -> Path:
        normalized = key.replace("\\", "/").lstrip("/")
        if not normalized or ".." in Path(normalized).parts:
            raise StorageError("Clave de archivo inválida o potencialmente insegura.")
        candidate = (self.root / normalized).resolve()
        if self.root not in candidate.parents and candidate != self.root:
            raise StorageError("Intento de acceso fuera del directorio de almacenamiento.")
        return candidate

    def save(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        path = self._safe_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return key.replace("\\", "/").lstrip("/")

    def read_bytes(self, key: str) -> bytes:
        path = self._safe_path(key)
        if not path.is_file():
            raise FileNotFoundError(f"Archivo no encontrado: {key}")
        return path.read_bytes()

    def open_stream(self, key: str) -> BinaryIO:
        path = self._safe_path(key)
        if not path.is_file():
            raise FileNotFoundError(f"Archivo no encontrado: {key}")
        return path.open("rb")

    def delete(self, key: str) -> bool:
        path = self._safe_path(key)
        if path.is_file():
            path.unlink()
            return True
        return False

    def exists(self, key: str) -> bool:
        try:
            return self._safe_path(key).is_file()
        except StorageError:
            return False
