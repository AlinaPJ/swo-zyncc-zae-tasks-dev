#!/usr/bin/env python3
"""Oracle Database Multitenant Summary CSV Processor (No Backup Version).

This script processes Oracle Database CSV output files to generate missing
Multitenant/PDB sections in summary.csv files using data from options.csv files.
"""

import logging
import os

from pathlib import Path

from taskrunner.consts import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)


class MultitenantDataExtractor:
    """Extracts Multitenant data from Oracle options.csv files."""

    def is_multitenant_database(self, options_csv_path: str) -> tuple[bool, str]:
        """Determine if the database uses Multitenant architecture.

        Returns: (is_multitenant, reason).
        """
        try:
            with open(options_csv_path, encoding='utf-8', errors='ignore') as file:
                lines = file.readlines()

            v_containers_lines = []

            # Look for MULTITENANT V$CONTAINERS lines
            for line in lines:
                line = line.strip()
                if 'GREPME>>' in line and 'MULTITENANT,V$CONTAINERS,' in line and '~HEADER' not in line:
                    v_containers_lines.append(line)

            if not v_containers_lines:
                return False, 'No V$CONTAINERS data found'

            # Check if this is a non-Multitenant database
            if len(v_containers_lines) == 1:
                # Single container - check CDB flag
                line = v_containers_lines[0]
                parts = line.split(',')

                # Find the CDB flag after MULTITENANT,V$CONTAINERS
                multitenant_index = -1
                for i, part in enumerate(parts):
                    if part == 'MULTITENANT' and i + 1 < len(parts) and parts[i + 1] == 'V$CONTAINERS':
                        multitenant_index = i + 2
                        break

                if multitenant_index != -1 and multitenant_index + 2 < len(parts):
                    data_start = multitenant_index + 2  # Skip count fields
                    if data_start < len(parts):
                        cdb_flag = parts[data_start].strip('"')

                        # Check for non-Multitenant indicators
                        if cdb_flag == 'NO':
                            # Additional validation - check container type if available
                            if data_start + 5 < len(parts):
                                container_type = parts[data_start + 5].strip('"').strip(',')
                                if 'entire CDB or non-CDB' in container_type:
                                    return (False, f"Non-Multitenant database (CDB=NO, container='{container_type}')")
                            return False, 'Non-Multitenant database (CDB=NO)'
                        elif cdb_flag == 'YES':
                            return (True, f'Multitenant database (CDB=YES, {len(v_containers_lines)} containers)')
            else:
                # Multiple containers = Multitenant
                return True, f'Multitenant database (multiple containers: {len(v_containers_lines)})'

        except Exception as e:
            logger.error(f'Error checking Multitenant status for {options_csv_path}: {e}')
            return False, f'Error checking file: {e}'

        else:
            return False, 'Unable to determine Multitenant status'

    def extract_multitenant_data(self, options_csv_path: str) -> dict:
        """Extract PDB data from the MULTITENANT section of options.csv."""
        pdb_data = []

        try:
            with open(options_csv_path, encoding='utf-8', errors='ignore') as file:
                lines = file.readlines()

            # Look for GREPME lines with MULTITENANT data
            for line in lines:
                line = line.strip()

                # Look for MULTITENANT V$CONTAINERS lines (skip header)
                if 'GREPME>>' in line and 'MULTITENANT,V$CONTAINERS,' in line and '~HEADER' not in line:
                    logger.info(f'Found MULTITENANT line: {line}')
                    pdb_info = self._parse_grepme_pdb_line(line)
                    if pdb_info:
                        pdb_data.append(pdb_info)

            logger.info(f'Extracted {len(pdb_data)} PDB entries')
            return {'pdbs': pdb_data}

        except Exception as e:
            logger.error(f'Error processing {options_csv_path}: {e}')
            return {'pdbs': []}

    def _parse_grepme_pdb_line(self, line: str) -> dict | None:
        """Parse a GREPME line containing PDB information."""
        try:
            # Split by comma, but handle quoted fields
            parts = line.split(',')

            # Find the relevant parts for MULTITENANT V$CONTAINERS data
            # Expected format: GREPME>>,server,database,timestamp,server,db,MULTITENANT,V$CONTAINERS,count,count,CDB,CON_ID,NAME,OPEN_MODE,OPEN_TIME,CONTAINER

            # Look for the parts after MULTITENANT,V$CONTAINERS
            multitenant_index = -1
            for i, part in enumerate(parts):
                if part == 'MULTITENANT' and i + 1 < len(parts) and parts[i + 1] == 'V$CONTAINERS':
                    multitenant_index = i + 2  # Start after V$CONTAINERS
                    break

            if multitenant_index == -1 or multitenant_index + 5 >= len(parts):
                return None

            # Extract PDB information
            # Skip the count fields and get to the actual data
            data_start = multitenant_index + 2  # Skip the count fields

            if data_start + 5 >= len(parts):
                return None

            cdb = parts[data_start].strip('"')
            con_id = parts[data_start + 1].strip('"')
            name = parts[data_start + 2].strip('"')
            open_mode = parts[data_start + 3].strip('"')
            open_time = parts[data_start + 4].strip('"')
            container = parts[data_start + 5].strip('"') if data_start + 5 < len(parts) else 'PDB'

            # Clean up empty fields
            if not open_time:
                open_time = 'N/A'
            if not container:
                container = 'PDB'

            pdb_info = {
                'cdb': cdb,
                'con_id': con_id,
                'name': name,
                'open_mode': open_mode,
                'open_time': open_time,
                'container': container,
            }

            logger.info(f'Successfully parsed PDB: {name} ({container})')
            return pdb_info

        except Exception as e:
            logger.error(f'Error parsing GREPME line: {e}')
            return None


class SummaryFileGenerator:
    """Generates Multitenant sections for summary.csv files."""

    def generate_multitenant_sections(self, multitenant_data: dict, summary_file_path: str = '') -> list[str]:
        """Generate the Multitenant sections for summary.csv."""
        sections = []
        pdbs = multitenant_data.get('pdbs', [])

        if not pdbs:
            logger.warning('No PDB data found to generate sections')
            return sections

        # Extract instance name from file path
        instance_name = self._extract_instance_name(summary_file_path)

        # V$CONTAINERS section
        sections.extend(self._generate_containers_section(pdbs))
        sections.append('')  # Blank line

        # DBA_PDBS section
        sections.extend(self._generate_dba_pdbs_section(pdbs))
        sections.append('')  # Blank line

        # SYS_CONTEXT section
        sections.extend(self._generate_sys_context_section(pdbs, instance_name))
        sections.append('')  # Blank line

        # SHOW PDBS section
        sections.extend(self._generate_show_pdbs_section(pdbs))
        sections.append('')  # Blank line

        return sections

    def _extract_instance_name(self, file_path: str) -> str:
        """Extract database instance name from file path."""
        try:
            # Get the filename from the path
            filename = os.path.basename(file_path)
            # Look for pattern: _INSTANCENAME~
            if '_' in filename and '~' in filename:
                # Find the first underscore and extract everything until the tilde
                first_underscore = filename.find('_')
                tilde_pos = filename.find('~')
                if first_underscore != -1 and tilde_pos != -1 and first_underscore < tilde_pos:
                    # Extract from after the first underscore to before the tilde
                    instance_name = filename[first_underscore + 1 : tilde_pos]
                    return instance_name
            return 'ORCL12345'  # Default fallback
        except Exception as e:
            logger.warning(f'Could not extract instance name from {file_path}: {e}')
            return 'ORCL12345'  # Default fallback

    def _generate_containers_section(self, pdbs: list[dict]) -> list[str]:
        """Generate V$CONTAINERS section in proper Oracle SQL*Plus format."""
        lines = [
            'V$CONTAINERS',
            '==========================================================',
            '',
            '    CON_ID       DBID    CON_UID GUID                             NAME                                                                                                                             OPEN_MODE  RES OPEN_TIME                                                                   CREATE_SCN TOTAL_SIZE BLOCK_SIZE RECOVERY SNAPSHOT_PARENT_CON_ID APP APP APP APPLICATION_ROOT_CON_ID APP PRO LOCAL_UNDO   UNDO_SCN UNDO_TIMESTAMP      CREATION_TIME        PDB_COUNT AUDIT_FILES_SIZE   MAX_SIZE MAX_DIAGNOSTICS_SIZE MAX_AUDIT_SIZE LAST_CHANGE MEM TENANT_ID                                                                                                                                                                                                                                                        UPGRADE_LEVEL GUID_BASE64',
            '---------- ---------- ---------- -------------------------------- -------------------------------------------------------------------------------------------------------------------------------- ---------- --- --------------------------------------------------------------------------- ---------- ---------- ---------- -------- ---------------------- --- --- --- ----------------------- --- --- ---------- ---------- ------------------- ------------------- ---------- ---------------- ---------- -------------------- -------------- ----------- --- ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- ------------- ------------------------------',
        ]

        # Add data rows
        for pdb in pdbs:
            # Generate realistic DBID and other values
            dbid = '1234567890'  # 10-digit integer DBID
            con_uid = '9876543210'  # 10-digit integer CON_UID
            guid = '################################'

            # Format the data row with proper spacing
            name_padded = f'{pdb["name"]:<128}'  # NAME field is very wide
            open_mode_padded = f'{pdb["open_mode"]:<10}'
            open_time_padded = f'{pdb["open_time"]:<75}'

            line = f'         {pdb["con_id"]} {dbid} {con_uid} {guid} {name_padded} {open_mode_padded} NO  {open_time_padded} {dbid} {dbid}       8192 ENABLED                         NO  NO  NO                          NO  NO           1        295                     2023-05-12_14:24:47          0                0          0                    0              0 COMMON USER NO                                                                                                                                                                                                                                                                               1 ################################A='
            lines.append(line)

        # Add row count
        lines.append('')
        lines.append(f'{len(pdbs)} rows selected.')
        lines.append('')

        return lines

    def _generate_dba_pdbs_section(self, pdbs: list[dict]) -> list[str]:
        """Generate DBA_PDBS section in proper Oracle SQL*Plus format."""
        lines = [
            'DBA_PDBS',
            '==========================================================',
            '',
            '    PDB_ID PDB_NAME                                                                                                                               DBID    CON_UID GUID                             STATUS     CREATION_SCN        VSN LOGGING   FORCE_LOGGING                           FOR APP APP APP APPLICATION_ROOT_CON_ID IS_     CON_ID UPGRADE_PRIORITY APP FOREIGN_CDB_DBID UNPLUG_SCN FOREIGN_PDB_ID CREATION_TIME       REFRES REFRESH_INTERVAL TEM LAST_REFRESH_SCN TENANT_ID                                                                                                                                                                                                                                                       SNAPSH SNAPSHOT_INTERVAL',
            '---------- -------------------------------------------------------------------------------------------------------------------------------- ---------- ---------- -------------------------------- ---------- ------------ ---------- --------- --------------------------------------- --- --- --- --- ----------------------- --- ---------- ---------------- --- ---------------- ---------- -------------- ------------------- ------ ---------------- --- ---------------- --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- ------ -----------------',
            'CREDENTIAL_NAME',
            '----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------',
        ]

        # Add data rows for non-ROOT containers
        pdb_count = 0
        for pdb in pdbs:
            if pdb['container'] != 'ROOT':  # DBA_PDBS typically doesn't include CDB$ROOT
                dbid = '1234567890'  # 10-digit integer DBID
                con_uid = '9876543210'  # 10-digit integer CON_UID
                guid = '################################'
                name_padded = f'{pdb["name"]:<128}'

                line = f'         {pdb["con_id"]} {name_padded} {dbid} {con_uid} {guid} NORMAL          3099621  318767104 LOGGING   NO                                      NO  NO  NO  NO                          NO           {pdb["con_id"]}                  NO         478604765    3099613              2 2023-05-12_14:24:47 NONE                    NO                                                                                                                                                                                                                                                                                   MANUAL'
                lines.append(line)
                pdb_count += 1

        # Add empty line and row count
        lines.append('')
        lines.append('')
        lines.append('')
        lines.append(f'{pdb_count} rows selected.')
        lines.append('')

        return lines

    def _generate_sys_context_section(self, pdbs: list[dict], instance_name: str = 'ORCL12345') -> list[str]:
        """Generate SYS_CONTEXT INFO ABOUT CDB AND PDB section in proper Oracle SQL*Plus format."""
        lines = [
            'SYS_CONTEXT INFO ABOUT CDB AND PDB',
            '==========================================================',
            '',
            'CDB_NAME                       CON_ID     CON_NAME',
            '------------------------------ ---------- ------------------------------',
        ]

        # Find current PDB context (use first non-ROOT PDB if available)
        current_pdb = next((pdb for pdb in pdbs if pdb['container'] == 'PDB'), None)
        if current_pdb:
            # Format to match the exact header spacing:
            # CDB_NAME field: left-aligned in 30 chars, then 1 space
            # CON_ID field: right-aligned in 10 chars, then 5 spaces
            # CON_NAME field: left-aligned
            cdb_name_padded = f'{instance_name:<30}'
            con_id_padded = f'{current_pdb["con_id"]:>10}'
            line = f'{cdb_name_padded} {con_id_padded}     {current_pdb["name"]}'
            lines.append(line)

        lines.append('')
        lines.append('1 rows selected.')
        lines.append('')

        return lines

    def _generate_show_pdbs_section(self, pdbs: list[dict]) -> list[str]:
        """Generate SHOW PDBS section in proper Oracle SQL*Plus format."""
        lines = [
            'SHOW PDBS',
            '==========================================================',
            '',
            '    CON_ID CON_NAME                       OPEN MODE  RESTRICTED',
            '---------- ------------------------------ ---------- ----------',
        ]

        # Add data for all PDBs
        for pdb in pdbs:
            # Skip CDB$ROOT for SHOW PDBS (it typically only shows PDBs)
            if pdb['container'] != 'ROOT':
                con_name_padded = f'{pdb["name"]:<30}'
                open_mode_padded = f'{pdb["open_mode"]:<10}'
                line = f'         {pdb["con_id"]} {con_name_padded} {open_mode_padded} NO'
                lines.append(line)

        return lines


class HeaderValidator:
    """Validates and generates summary.csv file headers."""

    def is_header_missing(self, summary_file_path: str) -> bool:
        """Check if summary file is missing the header section.

        Args:
            summary_file_path: Path to the summary.csv file

        Returns:
            True if header is missing (first line doesn't start with 'HOST_NAME:')
        """
        try:
            with open(summary_file_path, encoding='utf-8', errors='ignore') as file:
                first_line = file.readline().strip()
                return not first_line.startswith('HOST_NAME:')
        except Exception as e:
            logger.error(f'Error checking header in {summary_file_path}: {e}')
            return False

    def extract_names_from_path(self, file_path: str) -> tuple[str, str] | None:
        """Extract hostname and instance name from file path.

        Expected patterns:
        - hostname_instance/hostname_instance_summary.csv
        - hostname_instance/hostname_instance~pdbname/hostname_instance~pdbname_summary.csv

        Args:
            file_path: Full path to the summary.csv file

        Returns:
            (hostname, instance_name) tuple or None if parsing fails
        """
        try:
            # Get the filename without extension
            filename = os.path.basename(file_path)
            if not filename.endswith('_summary.csv'):
                return None

            # Remove _summary.csv to get the base name
            base_name = filename.replace('_summary.csv', '')

            # Split by first underscore to get hostname and instance~pdb
            if '_' not in base_name:
                logger.warning(f'Could not extract names from {file_path}: no underscore in base name')
                return None

            # Split on first underscore only
            first_underscore = base_name.find('_')
            hostname = base_name[:first_underscore]
            instance_name = base_name[first_underscore + 1 :]

            return (hostname, instance_name)

        except Exception as e:
            logger.error(f'Error extracting names from {file_path}: {e}')
            return None

    def generate_header_section(self, host_name: str, instance_name: str, file_timestamp: str) -> list[str]:
        """Generate the header section for a summary.csv file.

        Args:
            host_name: The hostname
            instance_name: The instance name (may include ~PDB_NAME)
            file_timestamp: Timestamp string in format YYYY-MM-DD_HH:MM:SS

        Returns:
            List of header lines (without trailing newlines)
        """
        header_lines = [
            f'HOST_NAME: {host_name}',
            f'INSTANCE_NAME(~PDB_NAME): {instance_name}',
            'USER is "SYS"',
            '',  # Blank line
            f'Script 4.3 output file created at {file_timestamp}',
            '',  # Blank line after header
        ]
        return header_lines


class SummaryProcessor:
    """Main processor for updating summary.csv files."""

    def __init__(self):
        self.extractor = MultitenantDataExtractor()
        self.generator = SummaryFileGenerator()
        self.header_validator = HeaderValidator()

    def get_file_pairs(self, root_dir: str) -> list[tuple]:
        """Find all options.csv and summary.csv file pairs."""
        file_pairs = []

        for root, _, files in os.walk(root_dir):
            # Group files by their base name
            base_names = set()
            for file in files:
                if file.endswith(('_options.csv', '_summary.csv')):
                    base_name = file.replace('_options.csv', '').replace('_summary.csv', '')
                    base_names.add(base_name)

            # Check for pairs
            for base_name in base_names:
                options_file = os.path.join(root, f'{base_name}_options.csv')
                summary_file = os.path.join(root, f'{base_name}_summary.csv')

                if os.path.exists(options_file) and os.path.exists(summary_file):
                    file_pairs.append((options_file, summary_file))

        return file_pairs

    def is_summary_incomplete(self, summary_file_path: str) -> tuple[bool, list[str]]:
        """Check if summary.csv file is missing Multitenant sections."""
        required_sections = [
            'V$CONTAINERS',
            'DBA_PDBS',
            'SYS_CONTEXT INFO ABOUT CDB AND PDB',
            'SHOW PDBS',
        ]

        try:
            with open(summary_file_path, encoding='utf-8', errors='ignore') as file:
                content = file.read()

            missing_sections = [section for section in required_sections if section not in content]

            return len(missing_sections) > 0, missing_sections

        except Exception as e:
            logger.error(f'Error checking summary file {summary_file_path}: {e}')
            return False, []

    def update_summary_file(self, summary_file_path: str, multitenant_data: dict) -> bool:
        """Update summary.csv file with Multitenant sections (no backup)."""
        try:
            logger.info(f'Updating {summary_file_path} (no backup created)')

            # Read existing content
            with open(summary_file_path, encoding='utf-8', errors='ignore') as file:
                existing_lines = file.readlines()

            # Generate new Multitenant sections
            new_sections = self.generator.generate_multitenant_sections(multitenant_data, summary_file_path)

            # Find insertion point (before SQL*Plus SETTINGS if it exists, otherwise at the end)
            insertion_point = len(existing_lines)
            for i, line in enumerate(existing_lines):
                if 'SQL*Plus SETTINGS' in line:
                    insertion_point = i
                    break

            # Combine content
            updated_lines = existing_lines[:insertion_point]
            updated_lines.extend([line + '\n' for line in new_sections])
            updated_lines.extend(existing_lines[insertion_point:])

            # Write updated content
            with open(summary_file_path, 'w', encoding='utf-8') as file:
                file.writelines(updated_lines)

            logger.info(f'Successfully updated: {summary_file_path}')
            return True

        except Exception as e:
            logger.error(f'Error updating summary file {summary_file_path}: {e}')
            return False

    def update_summary_header(self, summary_file_path: str) -> bool:
        """Update summary.csv file with missing header section.

        Args:
            summary_file_path: Path to the summary.csv file

        Returns:
            True if header was successfully added, False otherwise
        """
        try:
            logger.info(f'Adding header to {summary_file_path}')

            # Extract hostname and instance name from path
            names = self.header_validator.extract_names_from_path(summary_file_path)
            if not names:
                logger.error(f'Could not extract hostname/instance from path: {summary_file_path}')
                return False

            host_name, instance_name = names

            # Get file modification time for timestamp
            from datetime import datetime

            file_mtime = Path(summary_file_path).stat().st_mtime
            timestamp = datetime.fromtimestamp(file_mtime).strftime('%Y-%m-%d_%H:%M:%S')

            # Read existing content
            with open(summary_file_path, encoding='utf-8', errors='ignore') as file:
                existing_content = file.read()

            # Generate header lines
            header_lines = self.header_validator.generate_header_section(host_name, instance_name, timestamp)

            # Write header followed by existing content
            with open(summary_file_path, 'w', encoding='utf-8') as file:
                file.writelines(line + '\n' for line in header_lines)
                file.write(existing_content)

            logger.info(f'Successfully added header to: {summary_file_path}')
            return True

        except Exception as e:
            logger.error(f'Error adding header to {summary_file_path}: {e}')
            return False

    def process_files(self, root_dir: str) -> dict[str, int]:
        """Process all file pairs in the directory structure."""
        stats = {
            'processed': 0,
            'updated': 0,
            'skipped': 0,
            'non_multitenant_skipped': 0,
            'headers_added': 0,
            'errors': 0,
        }

        file_pairs = self.get_file_pairs(root_dir)
        logger.info(f'Found {len(file_pairs)} options/summary file pairs')

        for i, (options_file, summary_file) in enumerate(file_pairs, 1):
            summary_name = os.path.basename(summary_file)
            logger.info(f'Processing pair {i}: {summary_name}')

            try:
                # Skip Reference Files (they should already be complete)
                if 'Reference Files' in summary_file:
                    logger.info(f'Summary file appears complete, skipping: {summary_file}')
                    stats['skipped'] += 1
                    continue

                # Check and add missing header if needed
                if self.header_validator.is_header_missing(summary_file):
                    logger.info(f'Header missing in {summary_file}, adding it')
                    if self.update_summary_header(summary_file):
                        stats['headers_added'] += 1
                    else:
                        logger.error(f'Failed to add header to {summary_file}')
                        stats['errors'] += 1

                # Check if database uses Multitenant architecture
                is_multitenant, reason = self.extractor.is_multitenant_database(options_file)
                logger.info(f'Multitenant check: {reason}')

                if not is_multitenant:
                    logger.info(f'Skipping non-Multitenant database: {summary_file}')
                    stats['non_multitenant_skipped'] += 1
                    continue

                # Check if summary file needs updating
                is_incomplete, missing_sections = self.is_summary_incomplete(summary_file)

                if not is_incomplete:
                    logger.info(f'Summary file appears complete, skipping: {summary_file}')
                    stats['skipped'] += 1
                    continue

                logger.info(f'Summary file incomplete: {summary_file} - Missing: {missing_sections}')

                # Extract data from options file
                logger.info(f'Extracting Multitenant data from: {options_file}')
                multitenant_data = self.extractor.extract_multitenant_data(options_file)

                if not multitenant_data.get('pdbs'):
                    logger.warning(f'No PDB data found in {options_file}')
                    stats['errors'] += 1
                    continue

                # Update summary file
                if self.update_summary_file(summary_file, multitenant_data):
                    stats['updated'] += 1
                else:
                    stats['errors'] += 1

            except Exception as e:
                logger.error(f'Error processing pair {i}: {e}')
                stats['errors'] += 1

            stats['processed'] += 1

        return stats


def test_mode():
    """Test mode - check how many files would be updated without making changes."""
    logger.info('Starting Multitenant Summary CSV Processor (TEST MODE - No Changes Made)')

    # Get input directory from settings
    root_dir = settings.input_path
    logger.info(f'Root directory: {root_dir}')

    # Create processor and get file pairs
    processor = SummaryProcessor()
    file_pairs = processor.get_file_pairs(root_dir)
    logger.info(f'Found {len(file_pairs)} options/summary file pairs')

    stats = {
        'total_pairs': len(file_pairs),
        'would_update': 0,
        'would_add_header': 0,
        'would_add_both': 0,
        'already_complete': 0,
        'reference_files': 0,
        'non_multitenant_skipped': 0,
        'no_pdb_data': 0,
        'errors': 0,
    }

    files_to_update = []
    files_needing_header = []
    files_needing_both = []
    non_multitenant_files = []

    for i, (options_file, summary_file) in enumerate(file_pairs, 1):
        summary_name = os.path.basename(summary_file)
        logger.info(f'Checking pair {i}: {summary_name}')

        try:
            # Skip Reference Files (they should already be complete)
            if 'Reference Files' in summary_file:
                logger.info(f'Reference file, skipping: {summary_file}')
                stats['reference_files'] += 1
                continue

            # Check if header is missing
            needs_header = processor.header_validator.is_header_missing(summary_file)

            # Check if database uses Multitenant architecture
            is_multitenant, reason = processor.extractor.is_multitenant_database(options_file)
            logger.info(f'Multitenant check: {reason}')

            # For non-multitenant databases, we still might need to add header
            if not is_multitenant:
                if needs_header:
                    logger.info(f'Non-Multitenant database needs header: {summary_file}')
                    stats['would_add_header'] += 1
                    files_needing_header.append(summary_file)
                else:
                    logger.info(f'Non-Multitenant database, skipping: {summary_file}')
                    stats['non_multitenant_skipped'] += 1
                    non_multitenant_files.append((summary_file, reason))
                continue

            # Check if summary file needs PDB sections
            is_incomplete, missing_sections = processor.is_summary_incomplete(summary_file)

            # Determine what this file needs
            if not is_incomplete and not needs_header:
                logger.info(f'Summary file appears complete: {summary_file}')
                stats['already_complete'] += 1
                continue

            if is_incomplete:
                logger.info(f'Summary file incomplete: {summary_file} - Missing: {missing_sections}')

                # Extract data from options file to verify PDB data exists
                logger.info(f'Checking for PDB data in: {options_file}')
                multitenant_data = processor.extractor.extract_multitenant_data(options_file)

                if not multitenant_data.get('pdbs'):
                    logger.warning(f'No PDB data found in {options_file}')
                    stats['no_pdb_data'] += 1
                    continue

                # Check if needs both or just PDB sections
                if needs_header:
                    stats['would_add_both'] += 1
                    stats['would_update'] += 1
                    files_needing_both.append(summary_file)
                    logger.info(f'WOULD ADD HEADER AND PDB SECTIONS: {summary_file}')
                else:
                    stats['would_update'] += 1
                    files_to_update.append(summary_file)
                    logger.info(f'WOULD UPDATE PDB SECTIONS: {summary_file}')
            elif needs_header:
                # Only needs header
                stats['would_add_header'] += 1
                files_needing_header.append(summary_file)
                logger.info(f'WOULD ADD HEADER: {summary_file}')

        except Exception as e:
            logger.error(f'Error checking pair {i}: {e}')
            stats['errors'] += 1

    # Print test results
    logger.info('Test mode completed!')
    logger.info(f'Total file pairs found: {stats["total_pairs"]}')
    logger.info(f'Files that would get PDB sections: {stats["would_update"]}')
    logger.info(f'Files that would get headers only: {stats["would_add_header"]}')
    logger.info(f'Files that would get both: {stats["would_add_both"]}')
    logger.info(f'Files already complete: {stats["already_complete"]}')
    logger.info(f'Reference files (skipped): {stats["reference_files"]}')
    logger.info(f'Non-Multitenant databases (skipped): {stats["non_multitenant_skipped"]}')
    logger.info(f'Files with no PDB data: {stats["no_pdb_data"]}')
    logger.info(f'Errors encountered: {stats["errors"]}')

    print('\n' + '=' * 70)
    print('SUMMARY CSV PROCESSOR - TEST MODE RESULTS')
    print('=' * 70)
    print(f'Total file pairs found: {stats["total_pairs"]}')
    print(f'Files that WOULD GET PDB SECTIONS: {stats["would_update"]}')
    print(f'Files that WOULD GET HEADER ONLY: {stats["would_add_header"]}')
    print(f'Files that WOULD GET BOTH: {stats["would_add_both"]}')
    print(f'Files already complete: {stats["already_complete"]}')
    print(f'Reference files (skipped): {stats["reference_files"]}')
    print(f'Non-Multitenant databases (skipped): {stats["non_multitenant_skipped"]}')
    print(f'Files with no PDB data: {stats["no_pdb_data"]}')
    print(f'Errors encountered: {stats["errors"]}')
    print('=' * 70)

    if stats['would_update'] > 0:
        print(f'\n📋 FILES THAT WOULD GET PDB SECTIONS ({stats["would_update"]}):')
        print('-' * 70)
        for file_path in files_to_update:
            relative_path = os.path.relpath(file_path, root_dir)
            print(f'  • {relative_path}')
        print('-' * 70)

    if stats['would_add_header'] > 0:
        print(f'\n📄 FILES THAT WOULD GET HEADER ONLY ({stats["would_add_header"]}):')
        print('-' * 70)
        for file_path in files_needing_header:
            relative_path = os.path.relpath(file_path, root_dir)
            print(f'  • {relative_path}')
        print('-' * 70)

    if stats['would_add_both'] > 0:
        print(f'\n📋📄 FILES THAT WOULD GET BOTH HEADER AND PDB SECTIONS ({stats["would_add_both"]}):')
        print('-' * 70)
        for file_path in files_needing_both:
            relative_path = os.path.relpath(file_path, root_dir)
            print(f'  • {relative_path}')
        print('-' * 70)

    if stats['non_multitenant_skipped'] > 0:
        print(f'\n🚫 NON-MULTITENANT DATABASES SKIPPED ({stats["non_multitenant_skipped"]}):')
        print('-' * 70)
        for file_path, reason in non_multitenant_files:
            relative_path = os.path.relpath(file_path, root_dir)
            print(f'  • {relative_path}')
            print(f'    Reason: {reason}')
        print('-' * 70)

    if stats['errors'] > 0:
        print(f'\n⚠ {stats["errors"]} errors occurred. Check the log output above for details.')

    print('\n✅ TEST COMPLETE - No files were modified.')
    print('To actually update the files, comment out test_mode() and uncomment main() below.')


def main():
    """Main entry point."""
    logger.info('Starting Summary CSV Processor (Header + PDB Sections)')

    # Get input directory from settings
    root_dir = settings.input_path
    logger.info(f'Root directory: {root_dir}')

    # Process files
    processor = SummaryProcessor()
    stats = processor.process_files(root_dir)

    # Print results
    logger.info('Processing completed!')
    logger.info(f'Files processed: {stats["processed"]}')
    logger.info(f'Files updated (PDB sections): {stats["updated"]}')
    logger.info(f'Headers added: {stats["headers_added"]}')
    logger.info(f'Files skipped: {stats["skipped"]}')
    logger.info(f'Non-Multitenant databases skipped: {stats["non_multitenant_skipped"]}')
    logger.info(f'Errors: {stats["errors"]}')

    print('\n' + '=' * 60)
    print('MULTITENANT SUMMARY CSV PROCESSOR - RESULTS')
    print('=' * 60)
    print(f'Files processed: {stats["processed"]}')
    print(f'Files updated: {stats["updated"]}')
    print(f'Files skipped (already complete): {stats["skipped"]}')
    print(f'Non-Multitenant databases skipped: {stats["non_multitenant_skipped"]}')
    print(f'Errors encountered: {stats["errors"]}')
    print('=' * 60)

    if stats['errors'] > 0:
        print(f'⚠ {stats["errors"]} errors occurred. Check the log output above for details.')


if __name__ == '__main__':
    # TEST MODE - Comment out the line below and uncomment main() to actually update files
    test_mode()

    # ACTUAL PROCESSING MODE - Uncomment the line below to run the actual updates
    # main()
