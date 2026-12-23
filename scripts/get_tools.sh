#!/usr/bin/env bash
# Downloads this phase's command line tools into ~/.local/bin, and compares each one with its maker's fingerprint.
# Run from the project folder:  scripts/get_tools.sh cosign syft grype
set -euo pipefail
os=$(uname -s | tr '[:upper:]' '[:lower:]') # linux or darwin (a Mac)
case "$(uname -m)" in x86_64 | amd64) arch=amd64 ;; *) arch=arm64 ;; esac
BIN="$HOME/.local/bin"
GITHUB=https://github.com
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$BIN"

get() { # name, address of the file, address of the list with the fingerprints
  local name=$1 file=${2##*/} hash
  echo "$name: downloading ..."
  curl -fsSL "$2" -o "$work/$file"
  curl -fsSL "$3" -o "$work/list"
  hash=$({ grep -F "$file" "$work/list" || cat "$work/list"; } | grep -Eo '[0-9a-f]{64}' | head -1)
  [ "$(openssl dgst -sha256 -r "$work/$file" | cut -c1-64)" = "$hash" ] || { echo "$name: wrong fingerprint!"; exit 1; }
  case "$file" in
  *.tar.gz) tar -xzf "$work/$file" -C "$work" ;;
  *.zip) unzip -qo "$work/$file" -d "$work" ;;
  *) [ "$file" = "$name" ] || mv "$work/$file" "$work/$name" ;;
  esac
  install -m 755 "$(find "$work" -type f -name "$name" | head -1)" "$BIN/$name"
  rm -rf "${work:?}"/*
  echo "$name: ready, and its fingerprint is right"
}

for tool in "$@"; do
  case "$tool" in
  cosign) at=$GITHUB/sigstore/cosign/releases/download/v3.1.7 && get cosign "$at/cosign-$os-$arch" $at/cosign_checksums.txt ;;
  syft) at=$GITHUB/anchore/syft/releases/download/v1.58.0 && get syft "$at/syft_1.58.0_${os}_$arch.tar.gz" $at/syft_1.58.0_checksums.txt ;;
  grype) at=$GITHUB/anchore/grype/releases/download/v0.124.0 && get grype "$at/grype_0.124.0_${os}_$arch.tar.gz" $at/grype_0.124.0_checksums.txt ;;
  terraform) at=https://releases.hashicorp.com/terraform/1.17.3 && get terraform "$at/terraform_1.17.3_${os}_$arch.zip" $at/terraform_1.17.3_SHA256SUMS ;;
  kubectl) at=https://dl.k8s.io/release/v1.36.4/bin/$os/$arch && get kubectl $at/kubectl $at/kubectl.sha256 ;;
  istioctl) at=$GITHUB/istio/istio/releases/download/1.32.2 && get istioctl "$at/istioctl-1.32.2-${os/darwin/osx}-$arch.tar.gz" "$at/istioctl-1.32.2-${os/darwin/osx}-$arch.tar.gz.sha256" ;;
  uv) at=$GITHUB/astral-sh/uv/releases/download/0.14.0 file=$(uname -m | sed s/arm64/aarch64/) && file=uv-$file-$([ $os = linux ] && echo unknown-linux-gnu || echo apple-darwin).tar.gz && get uv $at/$file $at/$file.sha256 ;;
  opa) at=$GITHUB/open-policy-agent/opa/releases/download/v1.23.3 file=opa_${os}_${arch}_static && file=${file/darwin_amd64_static/darwin_amd64} && get opa $at/$file $at/$file.sha256 ;;
  act) at=$GITHUB/nektos/act/releases/download/v0.2.99 && get act "$at/act_$(uname -s)_${arch/amd64/x86_64}.tar.gz" $at/checksums.txt ;;
  *) echo "I don't know a tool named $tool" && exit 1 ;;
  esac
done
