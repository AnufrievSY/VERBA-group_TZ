import tqdm
from typing import Optional
import asyncio
import httpx
from src.core import client, parser
from config import log
from itertools import chain


async def _fetch(_client: httpx.AsyncClient, sem: asyncio.Semaphore, retries: int = 1, **kwargs):
    for attempt in range(retries):
        try:
            async with sem:
                resp = await _client.request(**kwargs)
            resp.raise_for_status()
            if resp.headers.get('Content-Type') in ['application/json', 'text/plain; charset=UTF-8']:
                return resp.json()
            return resp

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                log.warning(f"Rate limit exceeded, retrying in {2 ** attempt} seconds")
                await asyncio.sleep(2 ** attempt)
            else:
                raise
        except httpx.ConnectTimeout:
            log.warning(f"Connection timeout, retrying in {2 ** attempt} seconds")
            await asyncio.sleep(2 ** attempt)

    raise RuntimeError("Failed to fetch data")


async def get_total_products(query: str) -> Optional[int]:
    log.info(f'Get Total Products Count: {query}')
    session_args = client.get_session_args()
    request_args = await client.product_list(query=query, page=1)
    async with httpx.AsyncClient(**session_args, timeout=15.0) as _client:
        answer = await _fetch(client=_client, sem=asyncio.Semaphore(10), retries=3, **request_args)

    total = answer.get('total')
    if total is None:
        raise Exception('Failed to get total products count')
    return int(total)


async def get_product_info(_client: httpx.AsyncClient, hosts: list[str], product_id: int, sem=None) -> Optional[dict]:
    for h in hosts:
        request_args = await client.product_info(host=h, product_id=product_id)
        try:
            return await _fetch(_client, sem=sem or asyncio.Semaphore(10), retries=3, **request_args)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                continue
            raise
        except httpx.ConnectError:
            continue
    return None


async def get_images(_client: httpx.AsyncClient, hosts: list[str], product_id: int, total_count: int, sem=None) -> dict[
    int, list[str]]:
    images_links = []
    for i in range(1, total_count + 1):
        url = None
        for h in hosts:
            request_args = await client.image(host=h, product_id=product_id, size='516x688', index=i)
            try:
                await _fetch(_client, sem=sem or asyncio.Semaphore(10), retries=3, **request_args)
                url = request_args['url']
                break
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 404:
                    continue
                raise
            except httpx.ConnectError:
                continue
        if url:
            images_links.append(url)
    return {product_id: images_links}


async def get_products(query: str, pages: Optional[int] = None):
    log.info(f'Get Products: {query}')
    sem = asyncio.Semaphore(10)
    if pages is None:
        total = await get_total_products(query)
        if total is None or total == 0:
            log.warning(f'No products found for query: {query}')
            return None
        log.info(f'Total Products Count: {total}')
        total = total // 100
    else:
        total = pages

    session_args = client.get_session_args()
    request_args = [await client.product_list(query=query, page=p) for p in range(1, total + 1)]
    async with httpx.AsyncClient(**session_args, timeout=15.0) as _client:
        tasks = [_fetch(client=_client, sem=sem, retries=3, **r) for r in request_args]
        results = []
        for coro in tqdm.tqdm(asyncio.as_completed(tasks), total=len(tasks), desc='Fetching Products'):
            response_data = await coro
            results += response_data.get('products')

    products = {
        await parser.get_id(**p): p
        for p in results
        if p is not None
    }

    request_args = await client.host_list()
    async with httpx.AsyncClient(**session_args, timeout=15.0) as _client:
        hosts = await _fetch(client=_client, sem=sem, retries=3, **request_args)
    hosts = [h['host'] for h in hosts['origin']['mediabasket_route_map'][0]['hosts']]
    hosts = list(chain.from_iterable(zip(hosts, reversed(hosts))))[:len(hosts)]

    async with httpx.AsyncClient(**session_args, timeout=15.0) as _client:
        tasks = [get_product_info(_client=_client, sem=sem, hosts=hosts, product_id=pid) for pid in products.keys()]
        results = []
        for coro in tqdm.tqdm(asyncio.as_completed(tasks), total=len(tasks), desc='Fetching Products Info'):
            response_data = await coro
            results.append(response_data)
    for r in results:
        pid = await parser.get_id(**r)
        products[pid] = {**products[pid], **r}

    request_args = await client.host_list()
    async with httpx.AsyncClient(**session_args, timeout=15.0) as _client:
        hosts = await _fetch(client=_client, sem=sem, retries=3, **request_args)
    hosts = [v for h in hosts['recommend']['mediabasket_route_map'][0]['hosts'] for v in h.values()]
    hosts = list(chain.from_iterable(zip(hosts, reversed(hosts))))[:len(hosts)]

    async with httpx.AsyncClient(**session_args, timeout=15.0) as _client:
        tasks = [get_images(_client=_client, sem=sem, hosts=hosts, product_id=pid,
                            total_count=await parser.get_images_count(**info))
                 for pid, info in products.items()]
        results = []
        for coro in tqdm.tqdm(asyncio.as_completed(tasks), total=len(tasks), desc='Fetching Products Images'):
            response_data = await coro
            results.append(response_data)
    for r in results:
        pid = list(r.keys())[0]
        products[pid] = {**products[pid], 'images': r[pid] or []}


    return list(products.values())


if __name__ == '__main__':
    get_total_products(query='пальто из натуральной шерсти')
