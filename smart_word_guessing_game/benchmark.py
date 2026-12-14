"""Compare lookup speed, index build time and peak memory on the same words."""

import gc
import tracemalloc
from bisect import bisect_left
from statistics import median
from time import perf_counter

from algorithms import HashTable, Trie


def make_words(size):
    # Write the number in base 26 with letters as digits, smallest digit first.
    words = []
    for number in range(size):
        word = ""
        for position in range(4):
            word += chr(ord("a") + number % 26)
            number //= 26
        words.append(word)
    return words


def list_prefix(words, prefix):
    matches = []
    for word in words:
        if word.startswith(prefix):
            matches.append(word)
    return matches


def sorted_prefix(ordered, prefix):
    # All matches are consecutive, starting at the prefix's insertion point.
    start = bisect_left(ordered, prefix)
    matches = []
    for index in range(start, len(ordered)):
        if not ordered[index].startswith(prefix):
            break
        matches.append(ordered[index])
    return matches


def list_contains(words, key):
    for word in words:
        if word == key:
            return True
    return False


def build_trie(words):
    trie = Trie()
    for word in words:
        trie.insert(word)
    return trie


def build_table(words, crowded=False):
    if crowded:
        table = HashTable(max(1, len(words) // 10), resize=False)
    else:
        table = HashTable(len(words))
    for word in words:
        table.insert(word)
    return table


def measure_build(builder, words):
    times = []
    for trial in range(5):
        start = perf_counter()
        index = builder(words)
        times.append(perf_counter() - start)
        del index

    # Trace a separate build so tracing overhead stays out of the timings.
    gc.collect()
    tracemalloc.start()
    try:
        index = builder(words)
        peak_bytes = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return median(times) * 1000, peak_bytes / 1024


def average_us(lookup, queries):
    repeats = 50
    trials = 5
    elapsed = 0
    for trial in range(trials):
        start = perf_counter()
        for repeat in range(repeats):
            for query in queries:
                lookup(query)
        elapsed += perf_counter() - start
    return elapsed * 1_000_000 / (trials * repeats * len(queries))


def lookup_times(words):
    trie = build_trie(words)
    table = build_table(words)
    crowded = build_table(words, crowded=True)
    ordered = sorted(words)
    word_set = set(words)
    keys = [words[0], words[len(words) // 2], words[-1], "zzzz"]
    prefixes = [key[:2] for key in keys[:3]] + ["zzzz"]
    prefix_methods = (trie.get_words_with_prefix, lambda p: list_prefix(words, p),
                      lambda p: sorted_prefix(ordered, p))
    exact_methods = (table.contains, crowded.contains, word_set.__contains__,
                     lambda k: list_contains(words, k))

    for prefix in prefixes:
        expected = sorted(list_prefix(words, prefix))
        for lookup in prefix_methods:
            if sorted(lookup(prefix)) != expected:
                raise AssertionError(f"Prefix results differ for {prefix!r}")
    for key in keys:
        expected = list_contains(words, key)
        for lookup in exact_methods:
            if lookup(key) != expected:
                raise AssertionError(f"Exact results differ for {key!r}")

    times = [average_us(lookup, prefixes) for lookup in prefix_methods]
    times.extend(average_us(lookup, keys) for lookup in exact_methods)
    return times


def run():
    sizes = (100, 1000, 5000)
    print("Mean lookup time (microseconds)")
    print(f"{'':6}{'Prefix search':^30}{'Exact search':^40}".rstrip())
    print(" Words      Trie      Scan    Bisect      Hash   Crowded       Set      Scan")
    for size in sizes:
        times = lookup_times(make_words(size))
        print(f"{size:6d}" + "".join(f"{value:10.3f}" for value in times))

    print("\nIndex construction")
    print(f"{'Words':>6}  {'Index':<12}  {'Median ms':>10}  {'Peak KiB':>10}")
    builders = (("Trie", build_trie), ("HashTable", build_table),
                ("Sorted list", sorted), ("Set", set))
    for size in sizes:
        words = make_words(size)
        for name, builder in builders:
            milliseconds, peak = measure_build(builder, words)
            print(f"{size:6d}  {name:<12}  {milliseconds:10.3f}  {peak:10.1f}")


if __name__ == "__main__":
    run()
