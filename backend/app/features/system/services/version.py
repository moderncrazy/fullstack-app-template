from app.infrastructure.build_info import read_build_info


def get_application_version() -> tuple[str, str]:
    return read_build_info()
