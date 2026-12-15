# %%
import html
import json

import requests

from bs4 import BeautifulSoup

from taskrunner.consts import settings

BASE_URL = 'https://www.amd.com/en/products/specifications/processors.html'
# AMD Webpage detects bots so headers are required as a workaround to mimic 'human' behaviour
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:127.0) Gecko/20100101 Firefox/127.0',
    'X-Requested-With': 'XMLHttpRequest',
}


def collect_amd_cpu_fields(url):
    print('Started collecting AMD CPU data...')

    try:
        all_cpu_data = json.loads((settings.output_path / 'amd_data.json').read_text())
        print('Using existing local data "amd_source.html"')
    except FileNotFoundError:
        print(f'No existing local data found, retrieving: {url}')
        session = requests.Session()
        response = session.get(url, headers=HEADERS, timeout=100)
        response.raise_for_status()
        html_source = response.text
        soup = BeautifulSoup(html_source, 'html.parser')
        all_cpu_data = json.loads(soup.select('[id^=product-specs-table-]')[0]['data-json'])['items']
        (settings.output_path / 'amd_data.json').write_text(json.dumps(all_cpu_data, indent=4))

    product_info = [
        {
            'base_speed': cpu['elements']['baseClock'].get('formatValue'),
            'family': html.unescape(cpu['elements']['family'].get('formatValue')),
            'manufacturer': 'amd',
            'model': html.unescape(cpu['elements']['name']['formatValue']),
            'number_of_cores': cpu['elements']['numOfCpuCores'].get('value'),
            'number_of_threads': cpu['elements']['numOfThreads'].get('value'),
        }
        for cpu in all_cpu_data
    ]

    print(f'AMD CPU data collection completed, got {len(product_info)} CPUs.')
    return product_info


def generate_amd_cpu_raw_data():
    return collect_amd_cpu_fields(BASE_URL)
