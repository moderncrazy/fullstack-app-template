#!/bin/sh
set -eu
umask 077

fail() {
    printf '%s\n' "$1" >&2
    exit 1
}

service=${1:?service is required}
environment=${2:?environment is required}
target=${3:?deployment target is required}
chart_version=${4:?common-service Chart version is required}
frontend_digest=${5-}
backend_digest=${6-}
case "$service" in
    frontend) image_digest=$frontend_digest ;;
    backend) image_digest=$backend_digest ;;
    *) fail 'Unsupported deployment service' ;;
esac
case "$target" in
    "$service"|all) ;;
    *) fail 'Deployment job does not match the selected service' ;;
esac

case "$environment" in
    dev|test|uat) branch=$environment ;;
    production) branch=main ;;
    *) fail 'Unsupported deployment environment' ;;
esac
case "${CI_PIPELINE_SOURCE:-}" in
    web|api) ;;
    *) fail 'Deployment requires a separately triggered CD pipeline' ;;
esac
if [ "${CI_COMMIT_REF_PROTECTED:-}" != true ] || [ "${CI_COMMIT_BRANCH:-}" != "$branch" ]; then
    fail "Deployment of $environment requires the protected $branch branch"
fi

valid_digest() {
    [ "${#1}" -eq 71 ] && printf '%s\n' "$1" | grep -Eq '^sha256:[a-f0-9]{64}$'
}
valid_digest "$image_digest" || fail "A valid published $service image digest is required"
if [ "$target" = all ]; then
    valid_digest "$frontend_digest" && valid_digest "$backend_digest" \
        || fail 'Deploying both services requires both published image digests'
fi
printf '%s\n' "$chart_version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' \
    || fail 'An exact common-service Chart version is required'

: "${CI_PROJECT_ID:?}" "${CI_PROJECT_PATH_SLUG:?}" "${HARBOR_REGISTRY:?}" "${HARBOR_PROJECT:?}"
chart_ref=${LOOPFORGE_HELM_CHART:-"oci://$HARBOR_REGISTRY/gitlab-ci/common-service"}
required_variable() {
    value=$(printenv "$1") && [ -n "$value" ] || fail "Set the GitLab instance variable $1"
    printf '%s' "$value"
}

environment_key=$(printf '%s' "$environment" | tr '[:lower:]' '[:upper:]')
service_key=$(printf '%s' "$service" | tr '[:lower:]' '[:upper:]')
kubeconfig=$(required_variable LOOPFORGE_KUBECONFIG)
context=$(required_variable "LOOPFORGE_KUBE_${environment_key}_CONTEXT")
namespace=$(required_variable "LOOPFORGE_KUBE_${environment_key}_NAMESPACE")
values=$(required_variable "LOOPFORGE_HELM_${CI_PROJECT_ID}_${environment_key}_${service_key}_VALUES")

test -f "$values" && test -r "$values" && test -s "$values" \
    || fail 'The Helm Values file must be readable and non-empty'
test -f "$kubeconfig" && test -r "$kubeconfig" \
    || fail 'The kubeconfig must be a readable GitLab file variable'
case "$chart_ref" in
    "oci://$HARBOR_REGISTRY/"*/common-service) ;;
    *) fail 'Chart must be common-service in the configured Harbor registry' ;;
esac

unset LOOPFORGE_HARBOR_ROBOT_USER LOOPFORGE_HARBOR_ROBOT_TOKEN
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
export HELM_REGISTRY_CONFIG="$scratch/registry.json"
export DOCKER_CONFIG="$scratch"
if [ -n "${LOOPFORGE_HELM_REGISTRY_USER:-}${LOOPFORGE_HELM_REGISTRY_TOKEN:-}" ]; then
    : "${LOOPFORGE_HELM_REGISTRY_USER:?}" "${LOOPFORGE_HELM_REGISTRY_TOKEN:?}"
    printf '%s\n' "$LOOPFORGE_HELM_REGISTRY_TOKEN" | helm registry login "$HARBOR_REGISTRY" \
        --username "$LOOPFORGE_HELM_REGISTRY_USER" --password-stdin
fi
unset LOOPFORGE_HELM_REGISTRY_USER LOOPFORGE_HELM_REGISTRY_TOKEN
helm pull "$chart_ref" --version "$chart_version" --destination "$scratch"
chart="$scratch/common-service-$chart_version.tgz"

repository="$HARBOR_REGISTRY/$HARBOR_PROJECT/$CI_PROJECT_PATH_SLUG-$CI_PROJECT_ID-$service"
release="lf-$CI_PROJECT_ID-$environment-$service"
set -- "$release" "$chart" --namespace "$namespace" --values "$values"
set -- "$@" --set-string "image.repository=$repository" --set-string "image.digest=$image_digest"

# Keep rendered manifests out of the job log, and fail if the shared Chart ignores the digest.
helm template "$@" > "$scratch/manifests.yaml"
if ! awk -v expected="$repository@$image_digest" '
    $1 == "image:" || ($1 == "-" && $2 == "image:") {
        image = ($1 == "image:" ? $2 : $3)
        gsub(/["\047]/, "", image)
        if (image == expected) found = 1
    }
    END { exit !found }
' "$scratch/manifests.yaml"; then
    fail "The Chart did not render the requested $service image digest"
fi

printf 'Deploying %s to %s using common-service %s\n' "$repository@$image_digest" "$environment" "$chart_version"
helm upgrade --install "$@" --kubeconfig "$kubeconfig" \
    --kube-context "$context" --wait --timeout 5m
