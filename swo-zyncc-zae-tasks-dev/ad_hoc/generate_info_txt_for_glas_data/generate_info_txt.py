# %%
from taskrunner.consts import settings
from taskrunner.util import Impact, report_result

# %%
INFO_FILE_CONTENTS = '[BEGIN SCRIPT INFO]\nScript Name=unknown.sh\n[END SCRIPT INFO]'


# %%
def find_glas_fmw_results_directories():
    """Find all GLAS_FMW_Results directories in the input folder."""
    input_path = settings.input_path
    glas_directories = list(input_path.rglob('GLAS_FMW_Results'))

    if not glas_directories:
        report_result(
            status=Impact.WARNING,
            message='No GLAS_FMW_Results directories found in input folder',
        )
    else:
        report_result(
            count=len(glas_directories),
            status=Impact.SUCCESS,
            message=f'Found {len(glas_directories)} GLAS_FMW_Results directory(ies)',
        )

    return glas_directories


# %%
def find_collections_without_info_txt(glas_directory):
    """Find Collection directories that don't have info.txt files."""
    collections_without_info = []
    collection_dirs = list(glas_directory.glob('Collection-*'))

    for collection_dir in collection_dirs:
        # Check if any info.txt file exists
        info_files = list(collection_dir.rglob('*-info.txt'))
        if not info_files:
            collections_without_info.append(collection_dir)

    return collections_without_info


# %%
def create_info_txt_files(collections, test_mode=True):
    """Create info.txt files for collections that don't have them.

    Args:
        collections: List of collection directories to process
        test_mode: If True, only show what would be created without creating files

    Returns:
        dict: Statistics about the operation
    """
    stats = {
        'total_collections': len(collections),
        'created': 0,
        'skipped': 0,
        'errors': 0,
    }

    for i, collection_dir in enumerate(collections, 1):
        # Extract machine name from directory name
        # Remove 'Collection-' prefix and any '_FMW' suffix variations
        machine_name = collection_dir.name.removeprefix('Collection-')
        machine_name = machine_name.removesuffix('_FMW').removesuffix('_FMW_FMW')

        # Determine where to place the info.txt file
        # Check if there's a logs directory
        logs_dir = collection_dir / 'logs'
        if logs_dir.exists() and logs_dir.is_dir():
            info_file_path = logs_dir / f'{machine_name}-info.txt'
        else:
            info_file_path = collection_dir / f'{machine_name}-info.txt'

        print(f'[{i}/{len(collections)}] Processing: {collection_dir.name}')

        if test_mode:
            print(f'  → Would create: {info_file_path.relative_to(settings.input_path)}')
            stats['created'] += 1
        else:
            try:
                # Ensure parent directory exists
                info_file_path.parent.mkdir(parents=True, exist_ok=True)
                info_file_path.write_text(INFO_FILE_CONTENTS)
                print(f'  ✓ Created: {info_file_path.relative_to(settings.input_path)}')
                stats['created'] += 1
            except Exception as e:
                print(f'  ✗ Error creating file: {e}')
                stats['errors'] += 1

    return stats


# %%
def run(test_mode=True):
    """Main function to generate info.txt files for GLAS data.

    Args:
        test_mode: If True (default), only show what would be created without creating files.
                   Set to False to actually create the files.
    """
    print('=' * 80)
    print('Generate info.txt files for GLAS FMW Results Collections')
    print('=' * 80)
    print()

    if test_mode:
        print('⚠ TEST MODE: No files will be created, only showing what would be done')
        print()
    else:
        print('✓ LIVE MODE: Files will be created')
        print()

    # Find all GLAS_FMW_Results directories
    glas_directories = find_glas_fmw_results_directories()

    if not glas_directories:
        return {'test_mode': test_mode, 'total_processed': 0, 'total_created': 0, 'total_errors': 0}

    total_stats = {
        'total_collections': 0,
        'created': 0,
        'skipped': 0,
        'errors': 0,
    }

    # Process each GLAS_FMW_Results directory
    for glas_dir in glas_directories:
        print(f'\nProcessing: {glas_dir.relative_to(settings.input_path)}')
        print('-' * 80)

        # Find collections without info.txt
        collections_without_info = find_collections_without_info_txt(glas_dir)

        if not collections_without_info:
            print('  ✓ All collections already have info.txt files')
            continue

        print(f'  Found {len(collections_without_info)} collection(s) without info.txt files')
        print()

        # Create info.txt files
        stats = create_info_txt_files(collections_without_info, test_mode=test_mode)

        # Update totals
        for key in total_stats:
            total_stats[key] += stats[key]

    # Print summary
    print()
    print('=' * 80)
    print('Summary')
    print('=' * 80)
    print(f'Total collections processed: {total_stats["total_collections"]}')
    print(f'Files {"that would be " if test_mode else ""}created: {total_stats["created"]}')
    if total_stats['errors'] > 0:
        print(f'Errors encountered: {total_stats["errors"]}')
    print()

    if test_mode:
        print('To actually create the files, run: run(test_mode=False)')
    else:
        report_result(
            count=total_stats['created'],
            status=Impact.SUCCESS,
            message=f'Created {total_stats["created"]} info.txt file(s)',
        )

    return {
        'test_mode': test_mode,
        'total_processed': total_stats['total_collections'],
        'total_created': total_stats['created'],
        'total_errors': total_stats['errors'],
    }


# %%
if __name__ == '__main__':
    # Run in test mode by default
    run(test_mode=True)
