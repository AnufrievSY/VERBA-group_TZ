async def get_id(**kwargs):
    value = kwargs.get('id')
    if value:
        return value
    value = kwargs.get("nm_id")
    if value:
        return value
    return None

async def get_link(**kwargs):
    value = await get_id(**kwargs)
    if value:
        return f'https://www.wildberries.ru/catalog/{value}/detail.aspx'
    return None

async def get_name(**kwargs):
    value = kwargs.get('name')
    if value:
        return value
    return None

async def get_price(**kwargs):
    value = kwargs.get('sizes')
    if not value:
        return None

    prices = [
        {
        "basic": s.get('price', {}).get('basic', 0) / 100,
        "product": s.get('price', {}).get('product', 0) / 100,
    }
        for s in value
    ]

    prices = [str(p) for p in prices]
    prices = list(set(prices))
    prices = [eval(p) for p in prices]
    return prices

async def get_description(**kwargs):
    value = kwargs.get('description')
    if value:
        return value
    return None

async def get_chars(**kwargs):
    value = kwargs.get('options')
    if value:
        return value
    return None

async def get_supplier_name(**kwargs):
    value = kwargs.get('supplier')
    if value:
        return value
    return None

async def get_supplier_url(**kwargs):
    value = kwargs.get('supplierId')
    if value:
        return f'https://www.wildberries.ru/seller/{value}'
    return None

async def get_sizes(**kwargs):
    values = kwargs.get('sizes')
    if not values:
        return None
    values = [v.get('name', f"ParseError: {v}") for v in values]
    values = list(set(values))
    return ','.join(values)

async def get_quantity(**kwargs):
    value = kwargs.get('totalQuantity')
    if value:
        return value
    return None

async def get_rating(**kwargs):
    value = kwargs.get('nmReviewRating')
    if value:
        return value
    return None

async def get_feedback_count(**kwargs):
    value = kwargs.get('nmFeedbacks')
    if value:
        return value
    return None

async def get_images_count(**kwargs):
    value = kwargs.get('pics')
    if value:
        return int(value)
    return None

