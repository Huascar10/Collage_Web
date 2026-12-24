"""Adaptador preparado para almacenamiento externo compatible con S3 (Cloudflare R2, Backblaze B2, AWS S3, Supabase Storage)."""
from io import BytesIO
from typing import BinaryIO

from app.storage.base import StorageBackend, StorageError


class S3CompatibleStorage(StorageBackend):
    """Adaptador S3-compatible para despliegues sin disco persistente (Render).

    Requiere instalar `boto3` y definir las variables de entorno:
    `S3_BUCKET_NAME`, `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`.
    """

    def __init__(
        self,
        bucket_name: str,
        region: str = "auto",
        endpoint_url: str = "",
        access_key_id: str = "",
        secret_access_key: str = "",
        public_base_url: str = "",
    ) -> None:
        if not bucket_name:
            raise StorageError(
                "Falta configurar S3_BUCKET_NAME para usar STORAGE_BACKEND=s3. "
                "Consulta DEPLOYMENT_CHECKLIST.md."
            )
        self.bucket_name = bucket_name
        self.region = region
        self.endpoint_url = endpoint_url or None
        self.access_key_id = access_key_id
        self.secret_access_key = secret_access_key
        self.public_base_url = public_base_url.rstrip("/")
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                import boto3  # type: ignore
            except ImportError as exc:
                raise StorageError(
                    "Para activar STORAGE_BACKEND=s3 instala boto3 (`pip install boto3`)."
                ) from exc
            self._client = boto3.client(
                "s3",
                region_name=self.region,
                endpoint_url=self.endpoint_url,
                aws_access_key_id=self.access_key_id or None,
                aws_secret_access_key=self.secret_access_key or None,
            )
        return self._client

    def save(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        clean_key = key.replace("\\", "/").lstrip("/")
        client = self._get_client()
        client.put_object(
            Bucket=self.bucket_name,
            Key=clean_key,
            Body=data,
            ContentType=content_type,
        )
        return clean_key

    def read_bytes(self, key: str) -> bytes:
        clean_key = key.replace("\\", "/").lstrip("/")
        client = self._get_client()
        resp = client.get_object(Bucket=self.bucket_name, Key=clean_key)
        return resp["Body"].read()

    def open_stream(self, key: str) -> BinaryIO:
        return BytesIO(self.read_bytes(key))

    def delete(self, key: str) -> bool:
        clean_key = key.replace("\\", "/").lstrip("/")
        client = self._get_client()
        client.delete_object(Bucket=self.bucket_name, Key=clean_key)
        return True

    def exists(self, key: str) -> bool:
        clean_key = key.replace("\\", "/").lstrip("/")
        client = self._get_client()
        try:
            client.head_object(Bucket=self.bucket_name, Key=clean_key)
            return True
        except Exception:
            return False

    def get_public_url(self, key: str) -> str | None:
        if not self.public_base_url:
            return None
        return f"{self.public_base_url}/{key.lstrip('/')}"
