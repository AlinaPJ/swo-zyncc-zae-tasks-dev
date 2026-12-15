# %%
from taskrunner.consts import settings


def update_permissions(directory, file_permissions, directory_permissions):
    """Update permissions of all files and subdirectories."""
    for path in directory.rglob('*'):
        if path.is_file():
            path.chmod(file_permissions)
        if path.is_dir():
            path.chmod(directory_permissions)


def main():
    update_permissions(settings.input_path, 0o666, 0o777)


if __name__ == '__main__':
    main()
