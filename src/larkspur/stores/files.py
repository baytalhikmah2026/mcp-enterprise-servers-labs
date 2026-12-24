"""The deal's files: contracts, scans, measurements. They live in an object store that speaks Amazon's S3 language."""
import mimetypes
from typing import Any

import anyio
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from pydantic import BaseModel, Field

from larkspur.settings import Settings
from larkspur.stores.vectors import visible


def folders(side: str) -> list[str]:
    """The folders this side may ask about. The sealed one belongs to nobody; what opens it is the judge's business."""
    return visible(side) + (["sealed"] if side == "advisor" else [])


class FileCard(BaseModel):
    """What there is to know about a file without opening it."""

    key: str = Field(description="the file's name in the store, folders included")
    size: int = Field(description="in bytes")
    type: str = Field(description="for example application/pdf")


class NoSuchFile(Exception):
    """There is no such file, or it belongs to the other side. The caller can't tell which."""


class FileStore:
    def __init__(self, settings: Settings) -> None:
        self.bucket = settings.s3_bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.s3_url,
            region_name="us-east-1",  # the library insists on one; our store doesn't care
            aws_access_key_id=settings.s3_key_id,  # always given, or boto3 would look for an AWS account of yours
            aws_secret_access_key=settings.s3_secret.get_secret_value(),
            config=Config(
                signature_version="s3v4", s3={"addressing_style": "path"}, connect_timeout=3, read_timeout=10
            ),
        )

    async def list(self, side: str) -> list[FileCard]:
        """Every file this side may see. The first folder of a key says whose file it is."""
        cards = []
        for folder in folders(side):
            page = await self.call("list_objects_v2", Prefix=f"{folder}/", MaxKeys=200)
            cards += [self.card(entry["Key"], entry["Size"]) for entry in page.get("Contents", [])]
        return cards

    async def look(self, side: str, key: str) -> FileCard:
        """The card of one file, without fetching the file."""
        if key.split("/")[0] not in folders(side):
            raise NoSuchFile(key)
        try:
            head = await self.call("head_object", Key=key)
        except ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
                raise NoSuchFile(key) from None
            raise
        return self.card(key, head["ContentLength"])

    async def read(self, card: FileCard, start: int, length: int) -> bytes:
        """Some bytes from the middle of a file. The rest never leaves the store."""
        if card.size == 0:
            return b""

        def fetch() -> bytes:
            answer = self.client.get_object(Bucket=self.bucket, Key=card.key, Range=f"bytes={start}-{start + length - 1}")
            return answer["Body"].read()

        return await anyio.to_thread.run_sync(fetch)

    async def call(self, name: str, **arguments: Any) -> dict:
        """boto3 can't wait politely like the rest of our code, so its calls run in a thread of their own."""
        return await anyio.to_thread.run_sync(lambda: getattr(self.client, name)(Bucket=self.bucket, **arguments))

    @staticmethod
    def card(key: str, size: int) -> FileCard:
        return FileCard(key=key, size=size, type=mimetypes.guess_type(key)[0] or "application/octet-stream")
