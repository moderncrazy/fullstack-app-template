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
archive_cache=${SECURITY_DOWNLOAD_CACHE:-}
if [ -n "$archive_cache" ]; then
    mkdir -p "$archive_cache"
    archive_cache=$(cd "$archive_cache" && pwd)
fi
cd "$tmp"
fetch() {
    curl --fail --silent --show-error --location --retry 2 --output "$2" "$1"
}
fetch_archive() {
    url=$1
    archive=$2
    if [ -n "$archive_cache" ] && [ -f "$archive_cache/$archive" ]; then
        cp "$archive_cache/$archive" "$archive"
        printf 'Restored security archive: %s\n' "$archive"
    else
        fetch "$url" "$archive"
    fi
}
save_archive() {
    if [ -n "$archive_cache" ]; then
        cp "$1" "$archive_cache/$1"
    fi
}
gitleaks_version=8.30.1
gitleaks_archive="gitleaks_${gitleaks_version}_linux_x64.tar.gz"
gitleaks_url="https://github.com/gitleaks/gitleaks/releases/download/v${gitleaks_version}"
fetch_archive "$gitleaks_url/$gitleaks_archive" "$gitleaks_archive"
fetch "$gitleaks_url/gitleaks_${gitleaks_version}_checksums.txt" gitleaks-checksums.txt
grep -E "[[:space:]]+$gitleaks_archive$" gitleaks-checksums.txt > selected-checksum.txt
sha256sum -c selected-checksum.txt
save_archive "$gitleaks_archive"
tar -xzf "$gitleaks_archive" gitleaks
install -m 0755 gitleaks "$target/gitleaks"
trivy_version=0.76.2
trivy_archive="trivy_${trivy_version}_Linux-64bit.tar.gz"
trivy_url="https://github.com/aquasecurity/trivy/releases/download/v${trivy_version}"
trivy_checksums="trivy_${trivy_version}_checksums.txt"
fetch "$trivy_url/$trivy_checksums" "$trivy_checksums"
# Pin the official release checksum manifest, then select the exact architecture.
printf '%s  %s\n' '802e4ac1418ed967cd3c4b901f4f71ca00b7363ede67778665a22d9f13f58c83' "$trivy_checksums" | sha256sum -c -
fetch_archive "$trivy_url/$trivy_archive" "$trivy_archive"
awk -v archive="$trivy_archive" '$2 == archive || $2 == "*" archive { print $1 "  " archive; count++ } END { if (count != 1) exit 1 }' "$trivy_checksums" > trivy-selected-checksum.txt
sha256sum -c trivy-selected-checksum.txt
save_archive "$trivy_archive"
tar -xzf "$trivy_archive" trivy
install -m 0755 trivy "$target/trivy"
"$target/gitleaks" version
"$target/trivy" --version
