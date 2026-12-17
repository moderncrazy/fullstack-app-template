# CI caches build layers, never test outcomes. Local Compose remains the fallback.
build_with_cache() (
    set -eu
    service=$1
    # GitHub runners use upstream registries. Keep tags and all other instructions intact.
    dockerfile=$(mktemp "$RUNNER_TEMP/$service.Dockerfile.XXXXXX")
    trap 'rm -f "$dockerfile"' EXIT
    sed -E \
        -e 's@^(FROM[[:space:]]+)docker[.]m[.]daocloud[.]io/@\1docker.io/@' \
        -e 's@^(FROM[[:space:]]+)ghcr[.]m[.]daocloud[.]io/@\1ghcr.io/@' \
        "$service/Dockerfile" > "$dockerfile"
    cache=$CI_BUILD_CACHE_DIR/$service
    new=$cache.next
    # The enclosing CI path is verified against RUNNER_TEMP before invocation.
    rm -rf "$new"
    set -- docker buildx build --load --pull \
        --build-arg "SOURCE_COMMIT=$SOURCE_COMMIT" \
        --file "$dockerfile" --tag "$project-$service" \
        --cache-to "type=local,dest=$new,mode=max"
    if [ -f "$cache/index.json" ]; then
        set -- "$@" --cache-from "type=local,src=$cache"
        printf 'BuildKit cache available: %s\n' "$service"
    else
        printf 'BuildKit cold cache: %s\n' "$service"
    fi
    start=$(date +%s)
    "$@" .
    rm -rf "$cache"
    mv "$new" "$cache"
    printf 'BuildKit build seconds: %s %s\n' "$service" "$(($(date +%s) - start))"
)

build_runtime_images() {
    if [ "${GITHUB_ACTIONS:-false}" != true ] || [ -z "${CI_BUILD_CACHE_DIR:-}" ]; then
        compose build
        return
    fi
    test "$engine" = docker
    test "$CI_BUILD_CACHE_DIR" = "$RUNNER_TEMP/buildkit-cache"
    mkdir -p "$CI_BUILD_CACHE_DIR"
    test ! -L "$CI_BUILD_CACHE_DIR"
    for service in backend frontend; do
        test ! -L "$CI_BUILD_CACHE_DIR/$service"
        test ! -L "$CI_BUILD_CACHE_DIR/$service.next"
    done
    build_with_cache backend &
    backend_pid=$!
    build_with_cache frontend &
    frontend_pid=$!
    status=0
    wait "$backend_pid" || status=1
    wait "$frontend_pid" || status=1
    test "$status" = 0
    # Trace evidence uses the same backend runtime Dockerfile, without a
    # second build. It mounts its test script read-only at runtime.
    docker image tag "$project-backend" "$project-trace-evidence"
    echo 'Built both production images; trace evidence reuses backend image'
}
