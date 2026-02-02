import numpy as np
from config import ROOT
import pandas as pd
import asyncio
from src.core import executors, parser

async def extract(query: str):
    #NOTE: Ограничил количество страниц тк как это лишь демонстрационный вариант
    return await executors.get_products(query=query, pages=1)

async def transform(products: list[dict]) -> pd.DataFrame:
    data = [{
            "Ссылка на товар": await parser.get_link(**p),
            "Артикул": await parser.get_id(**p),
            "Название": await parser.get_name(**p),
            "Цена": await parser.get_price(**p),
            "Описание": await parser.get_description(**p),
            "Ссылки на изображения через запятую": ','.join(p['images']),
            "Все характеристики с сохранением их структуры": await parser.get_chars(**p),
            "Название селлера": await parser.get_supplier_name(**p),
            "Ссылка на селлера": await parser.get_supplier_url(**p),
            "Размеры товара через запятую ": await parser.get_sizes(**p),
            "Остатки по товару (число)": await parser.get_quantity(**p),
            "Рейтинг": await parser.get_rating(**p),
            "Количество отзывов": await parser.get_feedback_count(**p),
        }
            for p in products
        ]

    df = pd.DataFrame(data)

    is_russia = lambda chars: any([c['value'] == "Россия" and c['name'] == 'Страна производства' for c in chars])
    df = df[df['Все характеристики с сохранением их структуры'].apply(is_russia)].copy()

    is_price_less_then_10000 = lambda price: price[0].get('product', np.inf) < 10000 if len(price) > 0 else False
    df = df[df['Цена'].apply(is_price_less_then_10000)].copy()

    is_rating_more_then_4_5 = lambda rating: rating >= 4.5 if rating is not None else False
    df = df[df['Рейтинг'].apply(is_rating_more_then_4_5)].copy()

    return df


async def run(query: str):
    raw_products = await extract(query=query)
    transformed_products = await transform(products=raw_products)
    transformed_products.to_excel(str(ROOT / 'output.xlsx'), index=False)

if __name__ == "__main__":
    asyncio.run(run(query="пальто из натуральной шерсти"))