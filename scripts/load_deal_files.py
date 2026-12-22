"""Put the files from deal-files/ into the store, and make one very large file on the way.

Run from the project folder:  uv run python scripts/load_deal_files.py
"""
import re
from pathlib import Path

from larkspur.settings import SECRETS_FILE, Settings
from larkspur.stores.files import FileStore

FOLDER = Path("deal-files")

secret = re.search(r"LOADER_SECRET=(\w+)", SECRETS_FILE.with_name("s3-loader.env").read_text())[1]
store = FileStore(Settings(s3_key_id="loader", s3_secret=secret))  # the one key that may write
if store.bucket not in [bucket["Name"] for bucket in store.client.list_buckets()["Buckets"]]:
    store.client.create_bucket(Bucket=store.bucket)

files = {path.relative_to(FOLDER).as_posix(): path.read_bytes() for path in sorted(FOLDER.rglob("*.*"))}
rows = (f"{second},{20 + second % 15},{1.8 + second % 7 / 10:.1f}" for second in range(400_000))
files["halvenwick/inspections/HV-0417-pressure.csv"] = "\n".join(["second,degrees,bar", *rows]).encode()

for key, data in files.items():
    store.client.put_object(Bucket=store.bucket, Key=key, Body=data)
    print(f"{len(data):>10,}  {key}")
