# Shared preparation for ordinary and isolated Compose resources.
# The caller supplies exact paths and its own compose() function.
create_runtime_dirs() {
    for directory in "$@"; do
        if [ -L "$directory" ] || { [ -e "$directory" ] && [ ! -d "$directory" ]; }; then
            echo "Unsafe runtime directory: $directory" >&2
            return 1
        fi
        (umask 027; mkdir -p "$directory")
    done
}

prepare_log_permissions() {
    # One-off administrative containers, not the normal application process.
    # Change only the mounted directory, not its existing contents.
    for service in backend frontend; do
        case "$service" in
            backend) owner=10001 ;;
            frontend) owner=1000 ;;
        esac
        compose run --rm --no-deps --user 0 --entrypoint sh "$service" -ec '
            test -d /app/logs
            chown "$1:$1" /app/logs
            chmod 0750 /app/logs
        ' sh "$owner"
        compose run --rm --no-deps --entrypoint sh "$service" -ec '
            test -w /app/logs
            if [ -e /app/logs/app.log ]; then test -w /app/logs/app.log; fi
        '
    done
}
