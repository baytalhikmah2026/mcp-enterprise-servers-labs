"""Terraform's memory in our file store: make the bucket, look at old versions, bring one back.

Run from the project folder:
  uv run python scripts/state_store.py setup               the bucket, with every version kept
  uv run python scripts/state_store.py history             which versions there are, the newest first
  uv run python scripts/state_store.py restore <version>   make an old version the current one again
  uv run python scripts/state_store.py lose                for practice: delete the memory
"""
import sys
from pathlib import Path

import boto3
from dotenv import dotenv_values

BUCKET, KEY = "terraform-state", "eu/cluster.tfstate"
keys = dotenv_values(Path.home() / ".config/larkspur/terraform.env")
store = boto3.client(
    "s3",
    endpoint_url="http://127.0.0.1:8333",
    region_name="eu-central-1",
    aws_access_key_id=keys["AWS_ACCESS_KEY_ID"],
    aws_secret_access_key=keys["AWS_SECRET_ACCESS_KEY"],
)


def setup() -> None:
    if BUCKET not in [bucket["Name"] for bucket in store.list_buckets()["Buckets"]]:
        store.create_bucket(Bucket=BUCKET)
    store.put_bucket_versioning(Bucket=BUCKET, VersioningConfiguration={"Status": "Enabled"})
    print(f"{BUCKET}: ready, versions are", store.get_bucket_versioning(Bucket=BUCKET)["Status"])


def history() -> None:
    found = store.list_object_versions(Bucket=BUCKET, Prefix=KEY)
    for one in found.get("Versions", []):
        if one["Key"] == KEY:  # not the lock next to it
            now = "<- current" if one["IsLatest"] else ""
            print(one["VersionId"], f"{one['LastModified']:%d %b %H:%M:%S}", f"{one['Size']:>7} bytes", now)


def restore(version: str) -> None:
    store.copy_object(Bucket=BUCKET, Key=KEY, CopySource={"Bucket": BUCKET, "Key": KEY, "VersionId": version})
    print("back again:", version)


def lose() -> None:
    store.delete_object(Bucket=BUCKET, Key=KEY)
    print("gone:", KEY)


{"setup": setup, "history": history, "restore": restore, "lose": lose}[sys.argv[1]](*sys.argv[2:])
