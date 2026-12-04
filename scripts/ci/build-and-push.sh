#!/bin/sh
set -eu
umask 077

: "${CI_COMMIT_SHA:?}"
publish=false
case "${CI_PIPELINE_SOURCE:?}" in
    push)
        case "${CI_COMMIT_BRANCH:-}" in
            dev|test|uat|main) ;;
            *) printf '%s\n' 'Image publishing requires a stage branch' >&2; exit 1 ;;
        esac
        if [ "${CI_COMMIT_REF_PROTECTED:-}" != true ]; then
            printf '%s\n' 'Image publishing requires a protected branch' >&2
            exit 1
        fi
        publish=true
        : "${CI_PROJECT_PATH_SLUG:?}" "${CI_PROJECT_ID:?}" "${HARBOR_REGISTRY:?}" "${HARBOR_PROJECT:?}"
        : "${LOOPFORGE_HARBOR_ROBOT_USER:?}" "${LOOPFORGE_HARBOR_ROBOT_TOKEN:?}"
        harbor_user=$LOOPFORGE_HARBOR_ROBOT_USER
        harbor_secret=$LOOPFORGE_HARBOR_ROBOT_TOKEN
        ;;
    merge_request_event|web) ;;
    *) printf '%s\n' 'Unsupported image build pipeline source' >&2; exit 1 ;;
esac
unset LOOPFORGE_HARBOR_ROBOT_USER LOOPFORGE_HARBOR_ROBOT_TOKEN HARBOR_ROBOT_USER HARBOR_ROBOT_TOKEN

scratch=$(mktemp -d)
# Snapshot files can be owned by subordinate UIDs. The job container owns their lifecycle.
state_root=$(mktemp -d)
cache_root="$CI_PROJECT_DIR/.buildkit-cache"
mkdir -p "$cache_root"
cache_stage=$(mktemp -d "$cache_root/.next-XXXXXX")
trap 'rm -rf -- "$scratch" "$cache_stage"' EXIT

build_service() (
    service=$1
    output="$scratch/$service"
    runtime="$scratch/$service-runtime"
    mkdir "$output" "$runtime"
    export XDG_RUNTIME_DIR="$runtime"
    export BUILDKITD_FLAGS="${BUILDKITD_FLAGS:---oci-worker-no-process-sandbox} --config $CI_PROJECT_DIR/scripts/ci/buildkit.toml --root $state_root/$service"
    set -- --export-cache "type=local,dest=$cache_stage/$service,mode=max,ignore-error=true"
    if [ -f "$cache_root/$service/index.json" ]; then
        printf '[%s] importing BuildKit cache\n' "$service"
        set -- "$@" --import-cache "type=local,src=$cache_root/$service"
    fi
    printf '[%s] starting image build\n' "$service"
    log="$scratch/$service.log"
    status=0
    buildctl-daemonless.sh build --frontend dockerfile.v0 --progress plain \
        --local context=. --local dockerfile=. \
        --opt "filename=$service/Dockerfile" \
        --opt "build-arg:SOURCE_COMMIT=$CI_COMMIT_SHA" \
        --output "type=oci,tar=false,compression=gzip,dest=$output" \
        "$@" > "$log" 2>&1 || status=$?
    cat "$log"
    printf '[%s] BuildKit cached steps: %s\n' "$service" "$(awk '/ CACHED$/{count++} END{print count+0}' "$log")"
    exit "$status"
)

build_service frontend &
frontend_pid=$!
build_service backend &
backend_pid=$!
status=0
wait "$frontend_pid" || status=1
wait "$backend_pid" || status=1
test "$status" -eq 0

python3 scripts/security/audit.py image-layouts "$scratch/frontend" "$scratch/backend"

for service in frontend backend; do
    if [ -f "$cache_stage/$service/index.json" ]; then
        if [ -d "$cache_root/$service" ]; then
            mv "$cache_root/$service" "$cache_stage/$service.previous"
        fi
        mv "$cache_stage/$service" "$cache_root/$service"
    fi
done

if [ "$publish" = false ]; then
    printf '%s\n' 'Image build and scan passed. This pipeline does not publish images.'
    exit 0
fi

image_prefix="$HARBOR_REGISTRY/$HARBOR_PROJECT/$CI_PROJECT_PATH_SLUG-$CI_PROJECT_ID"

printf '%s\n' "$harbor_secret" | skopeo login --authfile "$scratch/harbor.json" \
    --username "$harbor_user" --password-stdin "$HARBOR_REGISTRY"
unset harbor_secret

mkdir -p .security-reports
for service in frontend backend; do
    image="$image_prefix-$service:$CI_COMMIT_SHA"
    skopeo copy --preserve-digests --dest-authfile "$scratch/harbor.json" \
        --digestfile ".security-reports/$service.digest" \
        "oci:$scratch/$service" "docker://$image"
    printf '%s@%s\n' "$image" "$(cat ".security-reports/$service.digest")"
done
