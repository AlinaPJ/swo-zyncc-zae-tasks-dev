# ZAE Data Models Package Management

This directory contains tools for managing the `zae_data_models` package installation, including support for **editable mode** to enable local development and testing.

## Quick Start

```bash
# Check current installation
python manage_zae_data_models.py --status

# Install in editable mode (uses /models by default)
python manage_zae_data_models.py --editable

# Restore to released version
python manage_zae_data_models.py --restore

# Install specific version
python manage_zae_data_models.py --version 1.2.3
```

## What's New

The package management tool now supports:

- ✨ **Editable mode installation** - Test local changes without releasing
- 📊 **Status checking** - See current installation mode and version
- 🔄 **Easy switching** - Toggle between editable and released versions

## Common Use Cases

### Testing Local Changes

```bash
# 1. Repository is already at /models (no cloning needed!)

# 2. Install in editable mode
python manage_zae_data_models.py --editable

# 3. Make changes and test (changes are immediately active)

# 4. Restore when done
python manage_zae_data_models.py --restore
```

### Updating to Latest Version

```bash
python manage_zae_data_models.py --restore
```

### Installing Specific Version

```bash
python manage_zae_data_models.py --version 1.2.3
```

## Technical Details

The `manage_zae_data_models.py` script:

1. Manages installation from private Artifactory repository OR local editable mode
2. Uses `/models` as the default repository location (no path needed!)
3. Tracks installation status (version, location, mode)
4. Handles switching between modes safely
5. Provides clear feedback and error messages
6. Uses `uv pip` for fast and reliable package management

## Command Reference

```bash
python manage_zae_data_models.py --help          # Show help
python manage_zae_data_models.py --status        # Show current installation
python manage_zae_data_models.py --editable      # Install in editable mode (uses /models)
python manage_zae_data_models.py --restore [version]  # Restore to released version
python manage_zae_data_models.py --version <version>  # Install specific version
```
