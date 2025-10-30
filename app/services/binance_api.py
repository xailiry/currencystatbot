# запросы к Binance API
# ./app/services/binance_api.py

from urllib.parse import quote
import asyncio
import time

import aiohttp

from app.utils.logger import logger


class SimpleBinanceAPI:
    def __init__(self):
        self.base_url = "https://api.binance.com/api/v3"
        self._cache = {}
        self._cache_time = 5
        self._max_cache_size = 150

    async def get_json(self, symbol: str):
        current_time = time.time()

        # чекап кэша
        if symbol in self._cache:
            data, timestamp = self._cache[symbol]
            if current_time - timestamp < self._cache_time:
                logger.debug(f"Данные из кэша: {symbol}")
                return data
            else:
                logger.debug(f"Кэш устарел: {symbol}")

        # запрос к API
        url = f"{self.base_url}/ticker/price?symbol={quote(symbol)}"

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()

                        # сейвим в кэш
                        self._cache[symbol] = (data, current_time)
                        logger.debug(f"Данные сохранены в кэш: {symbol}")

                        # очистка кэша если нужно
                        if len(self._cache) > self._max_cache_size:
                            first_key = next(iter(self._cache))
                            del self._cache[first_key]
                            logger.debug(f"Удалена пара из кэша: {first_key}")

                        logger.info(f"Успешный запрос к API: {symbol}")
                        return data

                    else:
                        logger.warning(f"API вернуло ошибку {response.status} для {symbol}")
                        return None

        except asyncio.TimeoutError:
            logger.warning(f"Таймаут запроса для {symbol}")
            return None

        except Exception as e:
            logger.error(f"Ошибка сети для {symbol}: {e}")
            return None




# тестируем
if __name__ == '__main__':
    api = SimpleBinanceAPI()


    async def test():
        price = await api.get_json("BTCUSDT")
        print(round(float(price.get('price'))))
        print(f"BTC: {price}")


    asyncio.run(test())
