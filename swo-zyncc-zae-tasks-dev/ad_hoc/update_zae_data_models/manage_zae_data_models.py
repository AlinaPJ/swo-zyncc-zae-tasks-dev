# %%
"""Manage zae_data_models package installation - regular or editable mode.

The zae_data_models repository is always available at /models in the container.
This script makes it easy to switch between editable mode (for development)
and released versions (for production use).
"""

import importlib.metadata
import os
import subprocess
import sys

from pathlib import Path

# Default repository location in container
DEFAULT_REPO_PATH = Path('/models')


def get_current_installation_info() -> dict:
    """Get information about the currently installed zae_data_models package.

    Returns:
        Dictionary with version and location information.
    """
    try:
        version = importlib.metadata.version('zae_data_models')
        distribution = importlib.metadata.distribution('zae_data_models')

        # Check if it's an editable installation
        direct_url_file = Path(distribution._path) / 'direct_url.json'
        is_editable = direct_url_file.exists() or 'editable' in str(distribution._path)

        # For editable installations, get the actual source location
        location = str(distribution._path.parent)
        if is_editable:
            try:
                # Import the package to get the actual source location
                import zae_data_models

                # Get the directory containing the package
                location = str(Path(zae_data_models.__file__).parent.parent)
            except (ImportError, AttributeError):
                # Fall back to distribution path if import fails
                pass

        return {
            'version': version,
            'location': location,
            'editable': is_editable,
        }
    except importlib.metadata.PackageNotFoundError:
        return {
            'version': None,
            'location': None,
            'editable': False,
        }


def install_editable(repo_path: str | Path) -> None:
    """Install zae_data_models in editable mode from a local repository.

    Args:
        repo_path: Path to the local zae_data_models repository.
    """
    repo_path = Path(repo_path).expanduser().resolve()

    if not repo_path.exists():
        print(f'Error: Repository path does not exist: {repo_path}')
        sys.exit(1)

    if not (repo_path / 'pyproject.toml').exists() and not (repo_path / 'setup.py').exists():
        print(f'Error: {repo_path} does not appear to be a valid Python package.')
        print('Expected to find pyproject.toml or setup.py')
        sys.exit(1)

    print(f'Installing zae_data_models in editable mode from: {repo_path}')
    print('This will allow you to modify the package and see changes immediately.')

    try:
        # Uninstall the existing package first
        print('Uninstalling existing zae_data_models package...')
        uninstall_result = subprocess.run(
            ['uv', 'pip', 'uninstall', '--system', '-y', 'zae_data_models'],
            capture_output=True,
            text=True,
            check=False,  # Don't fail if package is not installed
        )
        if uninstall_result.stdout:
            print(uninstall_result.stdout)

        # Install in editable mode with force reinstall
        result = subprocess.run(
            ['uv', 'pip', 'install', '--system', '--force-reinstall', '--no-deps', '-e', str(repo_path)],
            capture_output=True,
            text=True,
            check=True,
        )

        # Install dependencies separately
        print('Installing dependencies...')
        deps_result = subprocess.run(
            ['uv', 'pip', 'install', '--system', '-e', str(repo_path)],
            capture_output=True,
            text=True,
            check=True,
        )

        print('✓ Editable installation successful!')
        if result.stdout:
            print(result.stdout)
        if deps_result.stdout:
            print(deps_result.stdout)

        info = get_current_installation_info()
        print(f'\nInstalled from: {info["location"]}')
        print(f'Version: {info["version"]}')
        print('\n⚠️  Changes to the source code will now be reflected immediately.')
        print('⚠️  Remember to switch back to the released version when done testing!')

    except subprocess.CalledProcessError as e:
        print(f'Error installing in editable mode: {e}')
        print(f'STDOUT: {e.stdout}')
        print(f'STDERR: {e.stderr}')
        sys.exit(1)
    except FileNotFoundError:
        print("Error: 'uv' command not found. Please install uv first:")
        print('  pip install uv')
        sys.exit(1)


def install_from_registry(version: str | None = None) -> None:
    """Install zae_data_models from the private pip repository.

    Args:
        version: Specific version to install. If None, installs the latest version.
    """
    pip_index_url = os.getenv('PIP_INDEX_URL')

    if not pip_index_url:
        print('Error: PIP_INDEX_URL environment variable is not set.')
        print('This should be available in the container environment.')
        sys.exit(1)

    # Construct the package specifier
    package = 'zae_data_models' if version is None else f'zae_data_models=={version}'

    print(f'Installing {package} from private registry...')

    try:
        # Uninstall any existing installation (including editable)
        print('Uninstalling existing zae_data_models package...')
        uninstall_result = subprocess.run(
            ['uv', 'pip', 'uninstall', '--system', '-y', 'zae_data_models'],
            capture_output=True,
            text=True,
            check=False,  # Don't fail if package is not installed
        )
        if uninstall_result.stdout:
            print(uninstall_result.stdout)

        # Run uv pip install with the index URL and force reinstall
        result = subprocess.run(
            [
                'uv',
                'pip',
                'install',
                '--system',
                '--force-reinstall',
                '--index-url',
                pip_index_url,
                package,
            ],
            capture_output=True,
            text=True,
            check=True,
        )

        print('✓ Installation successful!')
        print(result.stdout)

        info = get_current_installation_info()
        print(f'\nInstalled version: {info["version"]}')
        print(f'Location: {info["location"]}')

    except subprocess.CalledProcessError as e:
        print(f'Error installing zae_data_models: {e}')
        print(f'STDOUT: {e.stdout}')
        print(f'STDERR: {e.stderr}')
        sys.exit(1)
    except FileNotFoundError:
        print("Error: 'uv' command not found. Please install uv first:")
        print('  pip install uv')
        sys.exit(1)


def show_status() -> None:
    """Show the current installation status of zae_data_models."""
    info = get_current_installation_info()

    if info['version'] is None:
        print('❌ zae_data_models is not installed')
        return

    print('Current zae_data_models installation:')
    print(f'  Version: {info["version"]}')
    print(f'  Location: {info["location"]}')
    print(f'  Mode: {"🔧 EDITABLE (development)" if info["editable"] else "📦 REGULAR (production)"}')

    if info['editable']:
        print('\n⚠️  You are using an editable installation.')
        print('   Any changes to the source code will be reflected immediately.')
        print('   Run with --restore to switch back to the released version.')


def print_usage() -> None:
    """Print usage information."""
    print('Usage: python manage_zae_data_models.py [OPTIONS]')
    print('\nOptions:')
    print('  --status              Show current installation status')
    print('  --editable [path]     Install in editable mode (default: /models)')
    print('  --restore [version]   Restore to released version (latest if not specified)')
    print('  --version <version>   Install specific version from registry')
    print('  --help                Show this help message')
    print('\nExamples:')
    print('  # Check current status')
    print('  python manage_zae_data_models.py --status')
    print()
    print('  # Install in editable mode (uses /models by default)')
    print('  python manage_zae_data_models.py --editable')
    print()
    print('  # Install in editable mode from custom path')
    print('  python manage_zae_data_models.py --editable /path/to/repo')
    print()
    print('  # Restore to latest released version')
    print('  python manage_zae_data_models.py --restore')
    print()
    print('  # Install specific version')
    print('  python manage_zae_data_models.py --version 1.0.0')


def main() -> None:
    """Main entry point for the script."""
    if len(sys.argv) < 2 or sys.argv[1] == '--help':
        print_usage()
        sys.exit(0)

    command = sys.argv[1]

    if command == '--status':
        show_status()

    elif command == '--editable':
        # Use default path if not provided
        repo_path = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_REPO_PATH
        install_editable(repo_path)

    elif command == '--restore':
        version = sys.argv[2] if len(sys.argv) > 2 else None
        install_from_registry(version)

    elif command == '--version':
        if len(sys.argv) < 3:
            print('Error: --version requires a version argument')
            print_usage()
            sys.exit(1)
        install_from_registry(sys.argv[2])

    else:
        # Backward compatibility: if no flag, treat as version
        if command.startswith('--'):
            print(f'Error: Unknown option: {command}')
            print_usage()
            sys.exit(1)
        install_from_registry(command)


if __name__ == '__main__':
    main()
