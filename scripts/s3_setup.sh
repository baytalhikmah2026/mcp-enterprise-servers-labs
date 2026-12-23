#!/usr/bin/env bash
# Keys for the file store: one for the script that fills it, and one for the server that only reads. Run it once.
set -euo pipefail
DIR="$HOME/.config/larkspur"
BUCKET=deal-files
umask 077
[ -f "$DIR/s3.json" ] && { echo "The keys exist already: $DIR/s3.json"; exit; }
loader=$(openssl rand -hex 20) reader=$(openssl rand -hex 20)

cat >"$DIR/s3.json" <<END
{"identities": [
  {"name": "loader", "credentials": [{"accessKey": "loader", "secretKey": "$loader"}],
   "actions": ["Admin:$BUCKET", "Read:$BUCKET", "List:$BUCKET", "Write:$BUCKET"]},
  {"name": "reader", "credentials": [{"accessKey": "reader", "secretKey": "$reader"}],
   "actions": ["Read:$BUCKET", "List:$BUCKET"]}
]}
END
echo "LOADER_SECRET=$loader" >"$DIR/s3-loader.env"
echo "LARKSPUR_S3_SECRET=$reader" >>"$DIR/larkspur.env"
echo "Two keys made: loader (reads and writes) and reader (reads)."
