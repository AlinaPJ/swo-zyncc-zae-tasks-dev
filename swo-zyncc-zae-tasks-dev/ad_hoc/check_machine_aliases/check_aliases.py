# %%
import ipaddress
import re
import traceback

from pathlib import Path

from zae_data_models import xml_files

from taskrunner.consts import settings
from taskrunner.graphdb import db

from raw_data_loading import xml_utils


def extract_ip_addresses_from_info_txt(info_txt_path):
    """Extract all System IP Address entries from an info.txt file.

    Args:
        info_txt_path: Path to the info.txt file

    Returns:
        List of IP addresses found in the file
    """
    ip_addresses = []

    try:
        with open(info_txt_path, encoding='utf-8', errors='ignore') as f:
            content = f.read()

        # Match pattern: System IP Address 1=10.72.96.60
        # Can have multiple entries: System IP Address 2=127.0.0.1, etc.
        pattern = r'System IP Address \d+=(\S+)'
        matches = re.findall(pattern, content)

        for ip in matches:
            # Skip localhost/loopback addresses
            if ip in ['127.0.0.1', '::1', 'localhost']:
                continue

            # Skip "Ip" or "IP" which comes from "IP address report masked" message
            if ip.lower() == 'ip':
                continue

            # Validate that it's actually an IP address
            if not is_valid_ip(ip):
                continue

            ip_addresses.append(ip)

    except Exception as e:
        print(f'Error reading {info_txt_path}: {e}')

    return ip_addresses


def scan_input_directory(input_dir):
    """Scan input directory for info.txt files within mwcollection/collection directories.

    Performance optimized: stops at mwcollection/collection directories since each contains
    only one info.txt file, avoiding unnecessary deep recursion.

    Args:
        input_dir: Path to the input directory containing evidence sets

    Returns:
        Two dictionaries:
        - machine_ip_mapping: mapping machine names to lists of IP addresses
        - machine_names: set of all machine names found
        Example: {'machinea.domain.com': ['10.72.96.60'], ...}, {'machinea', ...}
    """
    machine_ip_mapping = {}
    machine_names = set()
    input_path = Path(input_dir)

    if not input_path.exists():
        print(f'Input directory does not exist: {input_dir}')
        return machine_ip_mapping, machine_names

    # Walk through directory tree, stopping at mwcollection/collection directories
    for root, dirs, _ in input_path.walk():
        # Check if current directory is a mwcollection or collection directory
        current_dir_name = Path(root).name.lower()
        if current_dir_name.startswith(('mwcollection', 'collection')):
            # Look for info.txt file in this directory or its subdirectories
            for info_txt_path in Path(root).rglob('*-info.txt'):
                if info_txt_path.is_file():
                    # Extract machine name from the filename (e.g., 'b2b01-phb2b-green.ph.infra-info.txt')
                    machine_name = info_txt_path.stem.replace('-info', '')
                    machine_names.add(machine_name)

                    ip_addresses = extract_ip_addresses_from_info_txt(info_txt_path)
                    if ip_addresses:
                        # If we already have this machine, merge the IPs (shouldn't happen, but handle it)
                        if machine_name in machine_ip_mapping:
                            existing_ips = set(machine_ip_mapping[machine_name])
                            new_ips = set(ip_addresses)
                            machine_ip_mapping[machine_name] = list(existing_ips | new_ips)
                        else:
                            machine_ip_mapping[machine_name] = ip_addresses
                        print(f'Found {len(ip_addresses)} IP(s) for {machine_name}: {", ".join(ip_addresses)}')

            # Don't recurse into subdirectories of mwcollection/collection
            dirs.clear()

    return machine_ip_mapping, machine_names


def is_valid_ip(value):
    """Check if a value is a valid IP address."""
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def get_listen_addresses_from_db(alias_name):
    """Query database for XpathMatched objects and extract listen-address values for machines matching the alias.

    This parses the config.xml <machine> elements to find the listen-address associated with the alias name.

    Args:
        alias_name: Name of the alias machine to look up (e.g., 'localmachine')

    Returns:
        List of tuples: [(listen_address_value, is_ip), ...] or empty list if no data found
    """
    try:
        # Get all XpathMatched objects for weblogic_machine
        xpath_matches = list(db.all_iter(xml_files.XpathMatched))
        weblogic_machines = [x for x in xpath_matches if x.code == 'weblogic_machine']

        if not weblogic_machines:
            return []

        listen_addresses = []

        # For each XpathMatched, parse the XML to extract machine name and listen-address
        for xpath_match in weblogic_machines:
            try:
                # Get the XML root
                root = xml_utils.get_root(xpath_match.evidence_file_path)
                # Perform the xpath to get the machine elements
                matched_elements = xml_utils.perform_xpath(root, xpath_match.xpath)

                for element in matched_elements:
                    # Extract machine name
                    name_xpath = './wl_dom:name/text()'
                    name_results = xml_utils.perform_xpath(element, name_xpath)
                    machine_name = name_results[0] if name_results else None

                    # Only process if this machine matches our alias
                    if machine_name != alias_name:
                        continue

                    # Extract listen-address
                    listen_address_xpath = './wl_dom:node-manager/wl_dom:listen-address/text()'
                    listen_results = xml_utils.perform_xpath(element, listen_address_xpath)
                    listen_address = listen_results[0] if listen_results else None

                    if listen_address:
                        # Skip masked values that provide no useful information
                        if listen_address.startswith('Ip Address or port masked'):
                            continue

                        listen_addresses.append((listen_address, is_valid_ip(listen_address)))

            except Exception as e:
                print(f'  Warning: Could not parse XML for {xpath_match.evidence_file_path}: {e}')
                continue

        # Remove duplicates
        listen_addresses = list(set(listen_addresses))

        return listen_addresses

    except Exception as e:
        print(f'Error querying database for listen-addresses of {alias_name}: {e}')

        traceback.print_exc()
        return []


def check_machine_aliases(input_dir, aliases_to_check):
    """Check if given aliases match actual machines based on listen-address values.

    Args:
        input_dir: Path to input directory containing info.txt files
        aliases_to_check: List of machine names (aliases) to check

    Returns:
        List of result messages for each alias
    """
    print('\n=== Scanning input directory for machine names and IP addresses ===')
    machine_ip_mapping, machine_names = scan_input_directory(input_dir)

    if not machine_ip_mapping and not machine_names:
        return ['No info.txt files found']

    print(f'\n=== Found {len(machine_names)} machines, {len(machine_ip_mapping)} with IP addresses ===\n')

    results = []

    print('=== Checking aliases against database ===\n')
    for alias in aliases_to_check:
        print(f'Checking alias: {alias}')

        # Get listen-address values from database
        listen_addresses = get_listen_addresses_from_db(alias)

        if not listen_addresses:
            result = f"Alias '{alias}' has no listen-address data. Please reach out to customer for clarification."
            print(f'  ❌ {result}')
            results.append(result)
            continue

        print(f'  Found {len(listen_addresses)} listen-address value(s) in database')

        match_found = False
        for listen_value, is_ip in listen_addresses:
            print(f'    Listen-address: {listen_value} (is_ip={is_ip})')

            if is_ip:
                # IP-based matching: search in machine_ip_mapping
                for machine_name, machine_ips in machine_ip_mapping.items():
                    if listen_value in machine_ips:
                        result = f"Alias '{alias}' (IP: {listen_value}) matches '{machine_name}' - This machine can be ignored"
                        print(f'  ✅ {result}')
                        results.append(result)
                        match_found = True
                        break
            else:
                # Hostname-based matching: compare directly with machine names from info.txt
                # Extract short hostname from listen_value (everything before first dot)
                listen_short = listen_value.split('.')[0]

                # Try exact match first
                if listen_value in machine_names:
                    result = f"Alias '{alias}' (hostname: {listen_value}) matches info.txt for '{listen_value}' - This machine can be ignored"
                    print(f'  ✅ {result}')
                    results.append(result)
                    match_found = True
                    break

                # Try matching by comparing short hostnames
                # This handles cases where listen_value or machine_name could be FQDN or short name
                for machine_name in machine_names:
                    machine_short = machine_name.split('.')[0]

                    # If short hostnames match, it's the same machine
                    if listen_short == machine_short:
                        result = f"Alias '{alias}' (hostname: {listen_value}) matches info.txt for '{machine_name}' - This machine can be ignored"
                        print(f'  ✅ {result}')
                        results.append(result)
                        match_found = True
                        break

            if match_found:
                break

        if not match_found:
            listen_summary = ', '.join([f'{val} ({"IP" if is_ip else "hostname"})' for val, is_ip in listen_addresses])
            result = f"No match found for alias '{alias}' with listen-address(es): {listen_summary} - Please cross check other data or reach out to customer for clarification.."
            print(f'  ⚠️  {result}')
            results.append(result)

    return results


def main():
    """Main function to run the alias checking script.

    Can be executed directly for testing.
    """
    # Configuration - uses settings to get input path dynamically
    input_dir = settings.input_path

    # List of additional machines to check
    # These would typically be the reference names from config.xml
    # Add all of the additional machines into the list below.
    aliases_to_check = [
        'machine1',  # Replace with actual alias names to check
        'machine2',
    ]

    print('=' * 80)
    print('MACHINE ALIAS CHECKER')
    print('=' * 80)
    print(f'\nInput Directory: {input_dir}')
    print(f'Aliases to Check: {", ".join(aliases_to_check)}')
    print()

    results = check_machine_aliases(input_dir, aliases_to_check)

    print('\n' + '=' * 80)
    print('SUMMARY')
    print('=' * 80)
    for result in results:
        print(f'  • {result}')
    print()


if __name__ == '__main__':
    main()
