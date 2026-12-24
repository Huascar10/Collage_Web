"""Interfaz abstracta para almacenamiento de fotografías (desacoplada del disco local)."""
from abc import ABC, abstractmethod
from typing import BinaryIO


class StorageError(Exception):
    """Error genérico en la capa de almacenamiento de archivos."""


class StorageBackend(ABC):
    """Contrato común para almacenamiento local (dev) y almacenamiento externo (producción)."""

    @abstractmethod
    def save(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        """Guarda un archivo binario bajo la clave lógica `key` y devuelve la clave guardada."""

    @abstractmethod
    def read_bytes(self, key: str) -> bytes:
        """Lee y devuelve los bytes del archivo identificado por `key`."""

    @abstractmethod
    def open_stream(self, key: str) -> BinaryIO:
        """Abre un flujo binario legible del archivo."""

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Elimina el archivo si existe. Devuelve True si se eliminó."""

    @abstractmethod
    def exists(self, key: str) -> bool:
        """Comprueba si el archivo existe en el backend."""

    def get_public_url(self, key: str) -> str | None:
        """Devuelve URL externa directa solo si el backend expone URL pública directa."""
        return None
