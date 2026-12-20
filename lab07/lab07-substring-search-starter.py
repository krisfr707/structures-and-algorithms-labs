#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 7. Сравнительный анализ КМП, Рабина–Карпа и Бойера–Мура — стартовая заготовка.

Заготовка — это каркас, а не решение: заполните все TODO самостоятельно
в соответствии с КИМ-07 и правилами использования генеративного ИИ
(docs/ai-verification.md).

Соглашения:
- каждая функция поиска возвращает пару (occurrences, comparisons):
  список ВСЕХ индексов вхождений шаблона (включая перекрывающиеся,
  по возрастанию) и число выполненных сравнений символов;
- пустой шаблон считаем не встречающимся: возвращаем ([], 0);
- таблицу плохого символа стройте словарём {символ: индекс}, а не списком
  на 256 позиций — тексты могут содержать произвольные символы Юникода.

Запуск: python lab07-substring-search-starter.py --variant N
"""
from __future__ import annotations

import argparse
import random
import statistics
import time
from pathlib import Path

import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# 1. Алгоритмы поиска подстрок (реализуются вручную, без re и str.find
#    в основной части; str.find используется только в эталоне для сверки)
# ---------------------------------------------------------------------------


def naive_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Наивный поиск со сдвигом на одну позицию. Ожидаемая сложность: TODO.

    Эталон для сверки остальных алгоритмов: прост настолько, что в его
    корректности легко убедиться. Считайте каждое сравнение символов.
    """
    # TODO: двойной цикл; прерывать внутренний цикл при первом несовпадении
    if not pattern:
        return [], 0
    n = len(text)
    m = len(pattern)
    occurrences = []
    comparisons = 0
    for i in range(n - m + 1):
        for j in range(m):
            comparisons += 1
            if text[i + j] != pattern[j]:
                break
        else:
            occurrences.append(i)
    return occurrences, comparisons


def prefix_function(pattern: str) -> list[int]:
    """Префикс-функция шаблона: pi[i] — длина наибольшего собственного
    префикса подстроки pattern[:i+1], совпадающего с её суффиксом.

    Ожидаемая сложность построения: O(m), где m - длина шаблона. За шаг j растёт не более чем на один,
    а каждый откат уменьшает j хотя бы на один. Поэтому суммарное число откатов за весь проход не превышает m.
    """
    # TODO: реализовать за линейное время (переходы по pi при несовпадении)
    n = len(pattern)
    pi = [0] * len(pattern)

    for i in range(1, n):
        j = pi[i - 1]
        while j > 0 and pattern[j] != pattern[i]:
            j = pi[j - 1]
        if pattern[i] == pattern[j]:
            j += 1
        pi[i] = j
    return pi


def kmp_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Поиск Кнута–Морриса–Пратта. Ожидаемая сложность: O(n + m).

    После найденного вхождения продолжайте по префикс-функции —
    перекрывающиеся вхождения не должны теряться.
    """
    # TODO: использовать prefix_function; считать сравнения символов
    m = len(pattern)
    if m == 0 or m > len(text):
        return [], 0

    pi = prefix_function(pattern)
    occurrences = []
    comparisons = 0
    j = 0
    for i, char in enumerate(text):
        while True:
            comparisons += 1
            if char == pattern[j]:
                j += 1
                break
            if j == 0:
                break
            j = pi[j - 1]
        if j == m:
            occurrences.append(i - m + 1)
            j = pi[m - 1]
    return occurrences, comparisons


def rabin_karp_search(text: str, pattern: str,
                      base: int = 256, mod: int = 1_000_000_007) -> tuple[list[int], int]:
    """Поиск Рабина–Карпа с полиномиальным хешем по модулю mod.

    Хеш окна пересчитывается за O(1) при сдвиге на один символ.
    При совпадении хешей ОБЯЗАТЕЛЬНА посимвольная проверка окна:
    равенство хешей не гарантирует равенства строк (коллизии).
    Ожидаемая сложность: O(n + m) при редких совпадениях хешей, O(nm) в худшем случае.
    """
    # TODO: хеш шаблона и первого окна; скользящий пересчёт; проверка окна
    n = len(text)
    m = len(pattern)
    if m == 0 or m > n:
        return [], 0

    highest_power = pow(base, m - 1, mod)
    pattern_hash = 0
    window_hash = 0
    for j in range(m):
        pattern_hash = (pattern_hash * base + ord(pattern[j])) % mod
        window_hash = (window_hash * base + ord(text[j])) % mod

    occurrences = []
    comparisons = 0
    for i in range(n - m + 1):
        if window_hash == pattern_hash:
            for j in range(m):
                comparisons += 1
                if text[i + j] != pattern[j]:
                    break
            else:
                occurrences.append(i)

        if i + m < n:
            outgoing = ord(text[i])
            incoming = ord(text[i + m])
            window_hash = (
                                  (window_hash - outgoing * highest_power) * base + incoming
                          ) % mod

    return occurrences, comparisons


def bad_char_table(pattern: str) -> dict[str, int]:
    """Таблица плохого символа: для каждого символа шаблона — индекс его
    последнего вхождения в pattern. Используется Бойером–Муром для сдвига.
    """
    # TODO: один проход по шаблону
    return {char: index for index, char in enumerate(pattern)}


def boyer_moore_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Поиск Бойера–Мура: сравнение с конца шаблона, сдвиг по эвристике
    плохого символа (сдвиг всегда не меньше 1).

    Эвристика хорошего суффикса — дополнительное требование уровня «10»
    рубрики; добавьте её отдельной таблицей и берите максимум сдвигов.
    Ожидаемая сложность: при сдвиге на m после одного сравнения в каждом окне: O(m + n/m). Худший случай: O(nm).
    """
    # TODO: использовать bad_char_table; считать сравнения символов
    n = len(text)
    m = len(pattern)
    if m == 0 or m > n:
        return [], 0

    last = bad_char_table(pattern)
    occurrences = []
    comparisons = 0
    i = 0
    while i <= n - m:
        for j in range(m - 1, -1, -1):
            char = text[i + j]
            comparisons += 1
            if char != pattern[j]:
                i += max(1, j - last.get(char, -1))
                break
        else:
            occurrences.append(i)
            i += 1
    return occurrences, comparisons


# ---------------------------------------------------------------------------
# 2. Репрезентативные тесты и инварианты (шаги 1–3 методики верификации)
# ---------------------------------------------------------------------------


def reference_occurrences(text: str, pattern: str) -> list[int]:
    """Эталон из стандартной библиотеки: все вхождения через str.find
    с шагом 1 (перекрывающиеся вхождения учитываются)."""
    if not pattern:
        return []
    result = []
    pos = text.find(pattern)
    while pos != -1:
        result.append(pos)
        pos = text.find(pattern, pos + 1)
    return result


def self_check() -> None:
    """Граничные и типовые случаи + сверка всех алгоритмов с эталоном."""
    # эталон сам по себе должен вести себя ожидаемо
    assert reference_occurrences("aaaa", "aa") == [0, 1, 2]
    assert reference_occurrences("abc", "abcd") == []

    # префикс-функция: классические примеры (проверьте вручную на бумаге)
    assert prefix_function("abcabcd") == [0, 0, 0, 1, 2, 3, 0]
    assert prefix_function("aabaaab") == [0, 1, 0, 1, 2, 2, 3]
    assert rabin_karp_search("cab", "a", mod=2) == ([1], 2)

    algorithms = [naive_search, kmp_search, rabin_karp_search, boyer_moore_search]
    for search in algorithms:
        name = search.__name__
        occ, _ = search("aaaa", "aa")
        assert occ == [0, 1, 2], f"{name}: перекрывающиеся вхождения теряются"
        occ, _ = search("abc", "abc")
        assert occ == [0], f"{name}: шаблон, равный тексту"
        occ, _ = search("abc", "abcd")
        assert occ == [], f"{name}: шаблон длиннее текста"
        occ, _ = search("", "a")
        assert occ == [], f"{name}: пустой текст"
        occ, _ = search("abc", "")
        assert occ == [], f"{name}: пустой шаблон (инвариант заготовки)"

    # сверка с эталоном на случайных строках над малым алфавитом:
    # короткий алфавит провоцирует и перекрытия, и коллизии хешей
    rng = random.Random(0)
    for _ in range(300):
        text = "".join(rng.choice("ab") for _ in range(rng.randint(1, 60)))
        pattern = "".join(rng.choice("ab") for _ in range(rng.randint(1, 5)))
        expected = reference_occurrences(text, pattern)
        for search in algorithms:
            occ, comparisons = search(text, pattern)
            assert occ == expected, (
                f"{search.__name__}: text={text!r}, pattern={pattern!r}, "
                f"получено {occ}, ожидалось {expected}"
            )
            assert comparisons >= 0
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 3. Данные по варианту и бенчмарк (методика — docs/reproducibility.md;
#    полные наборы по варианту генерирует scripts/generate_data.py)
# ---------------------------------------------------------------------------

TEXT_SIZE = 100_000
PATTERN_LENGTHS = [4, 16, 64]
REPEATS = 5

# небольшой лексикон для естественно-подобного текста (частоты символов
# и длины слов ближе к обычному тексту, чем равномерный случайный шум)
LEXICON = [
    "data", "search", "pattern", "index", "hash", "log", "event", "system",
    "error", "server", "signal", "buffer", "stream", "packet", "record",
]


def make_small_alphabet_text(rng: random.Random, length: int) -> str:
    """Текст над малым алфавитом {a, b} — худший режим для наивного поиска."""
    return "".join(rng.choice("ab") for _ in range(length))


def make_natural_text(rng: random.Random, length: int) -> str:
    """Естественно-подобный текст: случайные слова лексикона через пробел."""
    words = []
    total = 0
    while total < length:
        word = rng.choice(LEXICON)
        words.append(word)
        total += len(word) + 1
    return " ".join(words)[:length]


def plant_pattern(rng: random.Random, text: str, pattern: str, count: int) -> str:
    """Вставить count гарантированных вхождений шаблона в копию текста."""
    chars = list(text)
    for _ in range(count):
        pos = rng.randrange(0, len(chars) - len(pattern) + 1)
        chars[pos:pos + len(pattern)] = pattern
    return "".join(chars)


def bench(search, text: str, pattern: str) -> float:
    """Медиана времени выполнения search(text, pattern) по REPEATS запускам."""
    search(text, pattern)  # прогрев — не учитывается
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        search(text, pattern)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def run_benchmarks(seed: int) -> None:
    rng = random.Random(seed)
    texts = {
        "малый алфавит (ab)": make_small_alphabet_text(rng, TEXT_SIZE),
        "естественно-подобный": make_natural_text(rng, TEXT_SIZE),
    }
    algorithms = [
        ("наивный", naive_search),
        ("КМП", kmp_search),
        ("Рабин–Карп", rabin_karp_search),
        ("Бойер–Мур", boyer_moore_search),
    ]

    # Сохраняем измерения для таблиц и двух графиков.
    results = {text_name: {name: {"comparisons": [], "time": []} for name, _ in algorithms} for text_name in texts}

    for text_name, text in texts.items():
        for m in PATTERN_LENGTHS:
            start = rng.randrange(0, len(text) - m + 1)
            pattern = text[start:start + m]
            sample = plant_pattern(rng, text, pattern, 5)
            print(f"\nТекст: {text_name}, |T| = {len(sample)}, |P| = {m}")
            for name, search in algorithms:
                occurrences, comparisons = search(sample, pattern)
                elapsed = bench(search, sample, pattern)
                results[text_name][name]["comparisons"].append(comparisons)
                results[text_name][name]["time"].append(elapsed)
                print(f"  {name:<12} вхождений = {len(occurrences):>5}  "
                      f"сравнений = {comparisons:>10}  t = {elapsed:.6f} c")
    # TODO: свести результаты в таблицы/графики (сравнения и время
    #       в зависимости от длины шаблона и типа текста);
    # TODO: сопоставить наблюдения с теоретическими оценками и написать
    #       отчёт о применимости: когда выбирать КМП, Рабина–Карпа,
    #       Бойера–Мура (размер алфавита, длина шаблона, характер текста).
    # Две фигуры: число сравнений и время; в каждой — оба типа текста.
    output_dir = Path(__file__).resolve().parent
    metrics = [
        ("comparisons", "Количество сравнений символов", "lab07_comparisons.png"),
        ("time", "Время поиска, с", "lab07_time.png"),
    ]
    for metric, ylabel, filename in metrics:
        fig, axes = plt.subplots(1, 2, figsize=(13, 5))
        for ax, (text_name, values) in zip(axes, results.items()):
            for name, _ in algorithms:
                ax.plot(PATTERN_LENGTHS, values[name][metric], marker="o", label=name)
            ax.set_title(text_name)
            ax.set_xlabel("Длина шаблона")
            ax.set_ylabel(ylabel)
            ax.set_xticks(PATTERN_LENGTHS)
            ax.grid(True, alpha=0.3)
        axes[1].legend()
        fig.suptitle(ylabel + " в зависимости от длины шаблона")
        fig.tight_layout()
        path = output_dir / filename
        fig.savefig(path, dpi=160)
        plt.close(fig)
        print(f"График сохранён: {path}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    args = ap.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    self_check()
    run_benchmarks(seed)


if __name__ == "__main__":
    main()