# Лабораторная работа 8 «Хеш-таблица с отдельным цепочечным хешированием»

## Цель работы

Научиться реализовывать хеш-таблицу с отдельным цепочечным хешированием и исследовать влияние коэффициента загрузки и качества хеш-функции на её производительность.

---

# Задание

## 1. Реализовать класс `HashTable` с отдельными цепочками: операции `put`, `get`, `delete`, `__len__`; для строковых ключей использовать полиномиальную хеш-функцию.

Для строковых ключей реализована полиномиальная хеш-функция по схеме Горнера. Остаток от деления вычисляется на каждом шаге. Для сравнения также используется плохая функция, учитывающая только первый символ ключа.

```python
P = 31

def poly_hash(key: str, mod: int) -> int:
    h = 0
    for char in key:
        h = (h * P + ord(char)) % mod
    return h


def bad_hash(key: str, mod: int) -> int:
    return (ord(key[0]) if key else 0) % mod
```

Хеш-таблица хранит пары `(ключ, значение)` в списках-бакетах. Коллизии разрешаются добавлением элементов в одну цепочку.

```python
class HashTable:
    INITIAL_CAPACITY = 8

    def __init__(self, capacity: int = INITIAL_CAPACITY,
                 hash_fn=poly_hash,
                 max_load_factor: float = 0.75) -> None:
        if capacity <= 0:
            raise ValueError("capacity должна быть положительной")
        if max_load_factor <= 0:
            raise ValueError("max_load_factor должен быть положительным")

        self._buckets = [[] for _ in range(capacity)]
        self._size = 0
        self._hash_fn = hash_fn
        self._max_load_factor = max_load_factor

    def _bucket_index(self, key: str) -> int:
        return self._hash_fn(key, len(self._buckets))

    @property
    def load_factor(self) -> float:
        return self._size / len(self._buckets)

    def put(self, key: str, value: object) -> None:
        index = self._bucket_index(key)
        bucket = self._buckets[index]

        for i, (stored_key, _) in enumerate(bucket):
            if stored_key == key:
                bucket[i] = (key, value)
                return

        bucket.append((key, value))
        self._size += 1
        if self.load_factor > self._max_load_factor:
            self._rehash()

    def get(self, key: str, default: object = None) -> object:
        index = self._bucket_index(key)
        for stored_key, value in self._buckets[index]:
            if stored_key == key:
                return value
        return default

    def delete(self, key: str) -> None:
        index = self._bucket_index(key)
        bucket = self._buckets[index]

        for i, (stored_key, _) in enumerate(bucket):
            if stored_key == key:
                del bucket[i]
                self._size -= 1
                return
        raise KeyError(key)

    def __len__(self) -> int:
        return self._size
```

Метод `put` сначала ищет ключ в соответствующей цепочке. Если ключ уже существует, его значение обновляется. Иначе пара добавляется в цепочку, размер таблицы увеличивается и проверяется необходимость рехеширования.

## 2. Реализовать отслеживание коэффициента загрузки α и rehash при α > 0,75.

Коэффициент загрузки равен отношению числа элементов к числу бакетов:

\[
\alpha = \frac{n}{m},
\]

где `n` - число элементов, `m` - число бакетов. При превышении порога 0,75 число бакетов удваивается, а все пары распределяются заново.

```python
def _rehash(self) -> None:
    old_buckets = self._buckets
    self._buckets = [[] for _ in range(len(old_buckets) * 2)]
    old_size = self._size
    self._size = 0

    for bucket in old_buckets:
        for key, value in bucket:
            index = self._bucket_index(key)
            self._buckets[index].append((key, value))
            self._size += 1

    assert self._size == old_size


def chain_lengths(self) -> list[int]:
    return [len(bucket) for bucket in self._buckets]
```

Рехеширование необходимо, потому что после изменения числа бакетов меняются индексы, вычисляемые хеш-функцией. Отдельная операция рехеширования занимает O(n · L), где `L` - длина ключа, но выполняется не при каждой вставке.

Средняя сложность `put`, `get` и `delete` при равномерном распределении - O(L + 1 + α), худшая - O(L + n). Метод `__len__` работает за O(1).

## 3. Построить гистограммы длин цепочек для хорошей и плохой хеш-функций на одном наборе ключей.

Для эксперимента использовались 2000 случайных строковых ключей и 512 бакетов. Рехеширование было отключено, чтобы сравнить обе функции при одинаковой ёмкости.

Функция эксперимента создаёт две таблицы, добавляет в них одинаковые ключи и сохраняет длины цепочек:

```python
def chain_length_experiment(seed: int, n_keys: int = 2000,
                            capacity: int = 512) -> None:
    rng = random.Random(seed)
    keys = random_keys(rng, n_keys)
    histograms = []

    for name, fn in [("poly_hash", poly_hash),
                     ("bad_hash", bad_hash)]:
        table = HashTable(
            capacity=capacity,
            hash_fn=fn,
            max_load_factor=float("inf")
        )
        for key in keys:
            table.put(key, 0)

        check_invariants(table)
        lengths = table.chain_lengths()
        histograms.append((name, lengths))
        print(f"{name}: max цепочка = {max(lengths)}, "
              f"пустых бакетов = {lengths.count(0)} из {capacity}")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, (name, lengths) in zip(axes, histograms):
        ax.hist(lengths, bins=range(0, max(lengths) + 2),
                align="left", rwidth=0.85)
        ax.set_title(name)
        ax.set_xlabel("Длина цепочки")
        ax.set_ylabel("Число бакетов")
        ax.grid(axis="y", alpha=0.3)

    fig.tight_layout()
    fig.savefig("lab08_chain_histograms.png", dpi=150)
    plt.close(fig)
```

Результаты запуска для варианта 4:

| Хеш-функция | Максимальная длина цепочки | Пустых бакетов |
|---|---:|---:|
| `poly_hash` | 11 | 9 из 512 |
| `bad_hash` | 100 | 486 из 512 |

![Гистограммы длин цепочек](lab08_chain_histograms.png)

Полиномиальная функция распределила ключи равномернее. Плохая функция направляет ключи с одинаковой первой буквой в один бакет, поэтому цепочки получаются длиннее, а большинство бакетов остаются пустыми.

## 4. Измерить среднее время операций `put` и `get` при разных α и сравнить со встроенным `dict`.

Использовались шесть значений коэффициента загрузки, 1000 операций и пять повторов. Перед замерами выполнялся прогрев, итоговым результатом была медиана времени.

```python
ALPHAS = [0.1, 0.25, 0.5, 0.75, 1.0, 2.0]
CAPACITY = 4096
N_PROBES = 1000
REPEATS = 5


def bench(fn) -> float:
    fn()  # прогрев
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times)
```

Для каждого значения α создаются собственная таблица и эталонный `dict`. Затем измеряются получение значений и обновление уже существующих ключей.

```python
def run_benchmarks(seed: int) -> None:
    rng = random.Random(seed)
    results = {
        "HashTable get": [], "dict get": [],
        "HashTable put": [], "dict put": []
    }

    for alpha in ALPHAS:
        n = max(1, int(CAPACITY * alpha))
        keys = random_keys(rng, n)
        table = HashTable(
            capacity=CAPACITY,
            max_load_factor=float("inf")
        )
        etalon = {}

        for key in keys:
            table.put(key, 0)
            etalon[key] = 0

        probes = [rng.choice(keys) for _ in range(N_PROBES)]
        values = list(range(N_PROBES))

        def probe_table():
            for key in probes:
                table.get(key)

        def probe_dict():
            for key in probes:
                etalon.get(key)

        def update_table():
            for key, value in zip(probes, values):
                table.put(key, value)

        def update_dict():
            for key, value in zip(probes, values):
                etalon[key] = value

        timings = (
            bench(probe_table) / N_PROBES * 1e6,
            bench(probe_dict) / N_PROBES * 1e6,
            bench(update_table) / N_PROBES * 1e6,
            bench(update_dict) / N_PROBES * 1e6
        )

        for name, value in zip(results, timings):
            results[name].append(value)
```

В этом бенчмарке `put` измеряет обновление значения существующего ключа, а не добавление нового элемента.

Результаты операции `get` (мкс/операция):

| α | HashTable | dict |
|---:|---:|---:|
| 0,1 | 0,337 | 0,013 |
| 0,25 | 0,384 | 0,017 |
| 0,5 | 0,387 | 0,018 |
| 0,75 | 0,386 | 0,016 |
| 1,0 | 0,383 | 0,018 |
| 2,0 | 0,402 | 0,020 |

Результаты операции `put` (мкс/операция):

| α | HashTable | dict |
|---:|---:|---:|
| 0,1 | 0,428 | 0,022 |
| 0,25 | 0,445 | 0,027 |
| 0,5 | 0,465 | 0,031 |
| 0,75 | 0,463 | 0,032 |
| 1,0 | 0,467 | 0,034 |
| 2,0 | 0,474 | 0,034 |

![Зависимость времени операций от коэффициента загрузки](lab08_time_vs_alpha.png)

При увеличении α время собственной таблицы немного растёт из-за увеличения длины цепочек. `dict` быстрее, поскольку реализован и оптимизирован на уровне C.

## 5. Проверить инварианты и сверить поведение с `dict` на случайных операциях.

Проверяются три инварианта: каждый ключ находится в правильном бакете, ключи не дублируются, сумма длин цепочек равна размеру таблицы.

```python
def check_invariants(table: HashTable) -> None:
    n_buckets = len(table._buckets)
    seen = set()

    for i, bucket in enumerate(table._buckets):
        for key, _value in bucket:
            assert table._hash_fn(key, n_buckets) == i
            assert key not in seen
            seen.add(key)

    assert sum(table.chain_lengths()) == len(table)
```

Функция `self_check()` проверяет пустую таблицу, вставку и обновление ключа, удаление, ошибку при удалении отсутствующего ключа, рехеширование и 2000 случайных операций. Результаты сравниваются с `dict`.

```python
def self_check() -> None:
    t = HashTable()
    assert len(t) == 0
    assert t.get("нет") is None

    t.put("a", 1)
    t.put("a", 2)
    assert len(t) == 1 and t.get("a") == 2

    t.delete("a")
    assert len(t) == 0
    try:
        t.delete("a")
        raise AssertionError("ожидался KeyError")
    except KeyError:
        pass

    t = HashTable()
    rng = random.Random(0)
    for key in random_keys(rng, 100):
        t.put(key, 0)
    assert len(t) == 100
    assert t.load_factor <= t._max_load_factor
    check_invariants(t)

    t, etalon = HashTable(), {}
    keys = random_keys(rng, 40)
    for _ in range(2000):
        key, op = rng.choice(keys), rng.random()
        if op < 0.5:
            value = rng.randint(0, 999)
            t.put(key, value)
            etalon[key] = value
        elif op < 0.8:
            assert t.get(key, -1) == etalon.get(key, -1)
        elif key in etalon:
            t.delete(key)
            del etalon[key]
        assert len(t) == len(etalon)

    check_invariants(t)
    print("self_check: OK")
```

Результат проверки:

```text
self_check: OK
```

Все проверки завершились успешно.

## Вывод

В ходе лабораторной работы мы научились реализовывать хеш-таблицу с отдельным цепочечным хешированием и исследовали влияние коэффициента загрузки и качества хеш-функции на её производительность.
