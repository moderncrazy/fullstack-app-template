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
trap 'rm -rf -- "$scratch"' EXIT
export BUILDKITD_FLAGS="${BUILDKITD_FLAGS:---oci-worker-no-process-sandbox} --config $CI_PROJECT_DIR/scripts/ci/buildkit.toml"

for service in frontend backend; do
    mkdir "$scratch/$service"
    buildctl-daemonless.sh build --frontend dockerfile.v0 \
        --local context=. --local dockerfile=. \
        --opt "filename=$service/Dockerfile" \
        --opt "build-arg:SOURCE_COMMIT=$CI_COMMIT_SHA" \
        --output "type=oci,tar=false,compression=gzip,dest=$scratch/$service"
done

python3 scripts/security/audit.py image-layouts "$scratch/frontend" "$scratch/backend"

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
