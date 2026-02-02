import datetime

from config import ROOT
from src.common.readers import read_json


def get_session_args():
    return {
        "headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json",
        },
        "cookies": read_json(ROOT / 'config' / 'cookies.json')
    }


async def _build_product_path(product_id: int) -> str:
    vol = product_id // 100_000
    part = product_id // 1_000
    return f"vol{vol}/part{part}/{product_id}"


async def host_list():
    return {
        'method': 'GET', "url": 'https://cdn.wbbasket.ru/api/v3/upstreams',
        "params": {'t': str(int(datetime.datetime.now().timestamp()))}
    }


async def product_list(query: str, page: int) -> dict:
    return {
        'method': 'GET',
        'url': "https://www.wildberries.ru/__internal/u-search/exactmatch/ru/common/v18/search",
        "params": {
            'ab_testing': 'false',
            'appType': '1',
            'curr': 'rub',
            'dest': '123589410',
            'hide_dtype': '9',
            'hide_vflags': '4294967296',
            'inheritFilters': 'false',
            'lang': 'ru',
            'query': query,
            'resultset': 'catalog',
            'sort': 'popular',
            "page": str(page),
            'spp': '30',
            'suppressSpellcheck': 'false'
        }
    }


async def product_info(host: str, product_id: int) -> dict:
    product_path = await _build_product_path(product_id)
    while host.endswith('/'):
        host = host[:-1]
    return {'method': 'GET', "url": f'https://{host}/{product_path}/info/ru/card.json'}

async def image(host: str, product_id: int, size: str, index: int) -> dict:
    product_path = await _build_product_path(product_id)
    while host.endswith('/'):
        host = host[:-1]
    return {'method': 'GET', "url": f'https://{host}/{product_path}/images/c{size}/{index}.webp'}
