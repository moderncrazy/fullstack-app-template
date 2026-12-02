#!/bin/sh
# Linux amd64 CI installer. Developer machines use equivalent pinned native binaries.
set -eu
test "$(uname -s)" = Linux
test "$(uname -m)" = x86_64
target=${1:?installation directory required}
mkdir -p "$target"
target=$(cd "$target" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
fetch() {
    curl --fail --silent --show-error --location --retry 2 --output "$2" "$1"
}
gitleaks_version=8.30.1
gitleaks_archive="gitleaks_${gitleaks_version}_linux_x64.tar.gz"
gitleaks_url="https://github.com/gitleaks/gitleaks/releases/download/v${gitleaks_version}"
fetch "$gitleaks_url/$gitleaks_archive" "$gitleaks_archive"
fetch "$gitleaks_url/gitleaks_${gitleaks_version}_checksums.txt" gitleaks-checksums.txt
grep -E "[[:space:]]+$gitleaks_archive$" gitleaks-checksums.txt > selected-checksum.txt
sha256sum -c selected-checksum.txt
tar -xzf "$gitleaks_archive" gitleaks
install -m 0755 gitleaks "$target/gitleaks"
trivy_version=0.76.2
trivy_archive="trivy_${trivy_version}_Linux-64bit.tar.gz"
fetch "https://github.com/aquasecurity/trivy/releases/download/v${trivy_version}/$trivy_archive" "$trivy_archive"
printf '%s  %s\n' '650ff1f35e4f32e8dedcca87800986d42b6cd3c04e842f6da448ff62bfd10830' "$trivy_archive" | sha256sum -c -
tar -xzf "$trivy_archive" trivy
install -m 0755 trivy "$target/trivy"
"$target/gitleaks" version
"$target/trivy" --version
