# %%
import itertools
import json

from datetime import datetime

import requests

from bs4 import BeautifulSoup

from taskrunner.consts import settings

BASE_URL = (
    'https://www.intel.com/libs/apps/intel/support/ark/advancedFilterSearch'
    '?productType=873&0_StatusCodeText1=6&forwardPath=/content/www/us/en/ark/featurefilter.html&pageNo={page_number}'
)
BASE_COMPARE_URL = 'https://ark.intel.com/content/www/us/en/ark/compare.html?productIds={product_ids}'
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:127.0) Gecko/20100101 Firefox/127.0',
}


def collect_intel_cpu_id_data(url):
    print(f'Source: {url}')
    session = requests.Session()
    response = session.get(url, headers=HEADERS, timeout=100)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, 'html.parser')
    table = soup.find('table', attrs={'id': 'product-table'})

    products = []

    if table:
        rows = table.find_all('tr')
        for row in rows:
            product_name_column = row.find('td', attrs={'class': 'ark-product-name'})
            if product_name_column:
                product_name = (
                    product_name_column.find('div', attrs={'class': 'add-compare-wrap'}).find('a').get_text(strip=True)
                )
                product_id = row.get('data-product-id')
                products.append({'name': product_name, 'id': product_id})

    return products


def collect_and_store_intel_cpu_id_data():
    print('Start collecting Intel CPU Product ID data...')
    intel_cpu_data = {}
    intel_cpu_data['intel_cpu_data'] = []
    page_number = 1
    products = True

    while products:
        page_url = BASE_URL.format(page_number=page_number)
        products = collect_intel_cpu_id_data(page_url)

        intel_cpu_data['intel_cpu_data'].extend(products)
        print(f'Page {page_number} collected... {len(products)} products')
        page_number += 1

    return intel_cpu_data


def collect_intel_cpu_fields(comparison_data):
    comparison_data_ids = [cpu['id'] for cpu in comparison_data]
    comparison_data_names = [cpu['name'] for cpu in comparison_data]
    comparison_string = ','.join(comparison_data_ids)
    url = BASE_COMPARE_URL.format(product_ids=comparison_string)

    print(datetime.now().strftime('%H:%M:%S'))
    print(f'Retrieving: {url}')
    session = requests.Session()
    response = session.get(url, headers=HEADERS, timeout=100)
    response.raise_for_status()
    print(f'Response status: {response.status_code}\nStarting parsing...')

    product_info = []

    soup = BeautifulSoup(response.text, 'html.parser')

    core_counts_tr = soup.select('tr[class="CoreCount"] span[class="tablesaw-cell-content"][data-key="CoreCount"]')
    core_counts = {tr.get('data-product-id'): tr.text.strip() for tr in core_counts_tr}
    thread_counts_tr = soup.select(
        'tr[class="ThreadCount"] span[class="tablesaw-cell-content"][data-key="ThreadCount"]',
    )
    thread_counts = {tr.get('data-product-id'): tr.text.strip() for tr in thread_counts_tr}
    clock_speed_tr = soup.select('tr[class="ClockSpeed"] span[class="tablesaw-cell-content"][data-key="ClockSpeed"]')
    clock_speeds = {tr.get('data-product-id'): tr.text.strip() for tr in clock_speed_tr}
    family_tr = soup.select('tr[class="ProductGroup"] span[class="tablesaw-cell-content"][data-key="ProductGroup"]')
    families = {tr.get('data-product-id'): tr.text.strip() for tr in family_tr}

    for cpu_id, name in zip(comparison_data_ids, comparison_data_names, strict=True):
        product_info.append(
            {
                'base_speed': clock_speeds.get(cpu_id),
                'family': families.get(cpu_id),
                'manufacturer': 'intel',
                'model': name,
                'number_of_cores': core_counts.get(cpu_id),
                'number_of_threads': thread_counts.get(cpu_id),
            },
        )
    return product_info


def compare_intel_cpu_id_data(data, batch_size):
    result = {}
    print(f'{len(data)} records found')
    print('Start collecting Intel CPU data...')
    for comparison_data in itertools.batched(data, batch_size):
        result.update(collect_intel_cpu_fields(comparison_data))
    print('Intel CPU data collection completed.')
    return result


def generate_intel_cpu_raw_data():
    try:
        intel_data = json.loads((settings.output_path / 'intel_data.json').read_text())
        print('Using existing local data "intel_data.json"')
    except FileNotFoundError:
        cpu_id_data = collect_and_store_intel_cpu_id_data()
        intel_data = compare_intel_cpu_id_data(cpu_id_data['intel_cpu_data'], 50)
        (settings.output_path / 'intel_data.json').write_text(json.dumps(intel_data, ensure_ascii=False, indent=4))
    print(f'Intel CPU data collection completed, got {len(intel_data)} CPUs.')
    return intel_data
