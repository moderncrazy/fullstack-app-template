#!/bin/sh
set -eu
umask 077

service=${1:?service is required}
manual_publish=${2:?manual publish choice is required}
case "$service" in
    frontend|backend) ;;
    *) printf '%s\n' 'Unsupported image build service' >&2; exit 1 ;;
esac

: "${CI_COMMIT_SHA:?}"
publish=false
case "${CI_PIPELINE_SOURCE:?}" in
    push) publish=true ;;
    web|api)
        if [ "$manual_publish" = yes ]; then
            publish=true
        fi
        ;;
    merge_request_event) ;;
    *) printf '%s\n' 'Unsupported image build pipeline source' >&2; exit 1 ;;
esac
if [ "$publish" = true ]; then
    case "${CI_COMMIT_BRANCH:-}" in
        dev|test|uat|main) ;;
        *) printf '%s\n' 'Image publishing requires a stage branch' >&2; exit 1 ;;
    esac
    if [ "${CI_COMMIT_REF_PROTECTED:-}" != true ]; then
        printf '%s\n' 'Image publishing requires a protected branch' >&2
        exit 1
    fi
    : "${CI_PROJECT_PATH_SLUG:?}" "${CI_PROJECT_ID:?}" "${LOOPFORGE_HARBOR_ROBOT_HOST:?}"
    : "${LOOPFORGE_HARBOR_ROBOT_USER:?}" "${LOOPFORGE_HARBOR_ROBOT_TOKEN:?}"
    harbor_host=${LOOPFORGE_HARBOR_ROBOT_HOST#https://}
    harbor_host=${harbor_host%/}
    harbor_user=$LOOPFORGE_HARBOR_ROBOT_USER
    harbor_secret=$LOOPFORGE_HARBOR_ROBOT_TOKEN
fi
unset LOOPFORGE_HARBOR_ROBOT_USER LOOPFORGE_HARBOR_ROBOT_TOKEN HARBOR_ROBOT_USER HARBOR_ROBOT_TOKEN

scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
output="$scratch/$service"
mkdir "$output"

buildkit_socket=${BUILDKIT_SOCKET:-/run/shared-buildkit/buildkitd.sock}
cache_stage=
if [ -S "$buildkit_socket" ]; then
    printf '[%s] using shared BuildKit on this Runner\n' "$service"
    set -- buildctl --addr "unix://$buildkit_socket" build
else
    printf '[%s] shared BuildKit socket missing, using daemonless BuildKit\n' "$service"
    # Snapshot files can be owned by subordinate UIDs. The job container owns their lifecycle.
    state_root=$(mktemp -d)
    cache_root="$CI_PROJECT_DIR/.buildkit-cache"
    mkdir -p "$cache_root"
    cache_stage=$(mktemp -d "$cache_root/.next-XXXXXX")
    trap 'rm -rf -- "$scratch" "$cache_stage"' EXIT

    XDG_RUNTIME_DIR="$scratch/runtime"
    mkdir "$XDG_RUNTIME_DIR"
    export XDG_RUNTIME_DIR
    export BUILDKITD_FLAGS="${BUILDKITD_FLAGS:---oci-worker-no-process-sandbox} --config $CI_PROJECT_DIR/scripts/ci/buildkit.toml --root $state_root/$service"
    set -- buildctl-daemonless.sh build --export-cache "type=local,dest=$cache_stage/$service,mode=max,ignore-error=true"
    if [ -f "$cache_root/$service/index.json" ]; then
        printf '[%s] importing BuildKit cache\n' "$service"
        set -- "$@" --import-cache "type=local,src=$cache_root/$service"
    fi
fi

printf '[%s] starting image build\n' "$service"
log="$scratch/$service.log"
status=0
"$@" --frontend dockerfile.v0 --progress plain \
    --local context=. --local dockerfile=. \
    --opt "filename=$service/Dockerfile" \
    --opt "build-arg:SOURCE_COMMIT=$CI_COMMIT_SHA" \
    --output "type=oci,tar=false,compression=gzip,dest=$output" > "$log" 2>&1 || status=$?
cat "$log"
printf '[%s] BuildKit cached steps: %s\n' "$service" "$(awk '/ CACHED$/{count++} END{print count+0}' "$log")"
test "$status" -eq 0

python3 scripts/security/audit.py image-layouts "$output"

if [ -n "$cache_stage" ] && [ -f "$cache_stage/$service/index.json" ]; then
    if [ -d "$cache_root/$service" ]; then
        mv "$cache_root/$service" "$cache_stage/$service.previous"
    fi
    mv "$cache_stage/$service" "$cache_root/$service"
fi

if [ "$publish" = false ]; then
    printf '[%s] Image build and scan passed\n' "$service"
    exit 0
fi

image="$harbor_host/loopforge-project/$CI_PROJECT_PATH_SLUG-$CI_PROJECT_ID-$service:$CI_COMMIT_SHA"
printf '%s\n' "$harbor_secret" | skopeo login --authfile "$scratch/harbor.json" \
    --username "$harbor_user" --password-stdin "$harbor_host"
unset harbor_secret

skopeo copy --preserve-digests --dest-authfile "$scratch/harbor.json" \
    --digestfile "$scratch/image.digest" \
    "oci:$output" "docker://$image"
mkdir -p .security-reports
cp "$scratch/image.digest" ".security-reports/$service.digest"
printf '%s@%s\n' "$image" "$(cat "$scratch/image.digest")"
