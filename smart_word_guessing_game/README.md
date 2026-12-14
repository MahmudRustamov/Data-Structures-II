# Smart Word Guessing Game Using Trie, Hashing, and Search Algorithms

**Data Structures II · Python desktop project**

Guess a hidden English word before making six mistakes. The game has 108 words in six categories, with 36 words at each difficulty. Every word has a free clue in Uzbek. A paid hint shows the first letter, examples and a live count of matching dictionary words.

## Run the project

Use Python 3.8 or later with Tkinter. The project uses the Python standard library. Open a terminal in the folder that contains `main.py` and run these commands separately.

| Task | Command |
| --- | --- |
| Open the game | `python3 main.py` |
| Run the unit tests | `python3 -m unittest -v` |
| Run the performance comparison | `python3 benchmark.py` |

The game needs a desktop display and write access to the project folder to save scores. The result-screen tests also need a display. The algorithm tests and benchmark run in a terminal without one. If Python reports a missing Tkinter module, use a Python installation with Tk support. The command `python3 -m tkinter` opens a small test window when Tk is ready.

## Play a round

1. Enter a player name, choose a difficulty, and click **Start Game**.
2. Read the category and Uzbek clue, then count the blanks. Easy adds a second free clue after two mistakes. Medium and Hard keep the original clue visible throughout the round.
3. Enter one letter to reveal its matching positions, or enter the whole word to win immediately. Press **Enter** or click **Guess**. A new wrong letter or word uses one attempt. Repeats, nonletters, and guesses of the wrong length are free. Uppercase and lowercase count as the same guess.
4. Click **First-letter hint** to see the starting letter and up to three other words that share it. The second line counts matches across the dictionary and updates after each guess. The hint costs 10 points once. You still need to enter the letter to open its positions.
5. Reveal the whole word to win, or make a sixth mistake to end the round. The result screen shows the word, final score, and attempts remaining. A win also shows falling confetti.
6. Choose **Play Again** for a different word at the same difficulty or **Main Menu** to return to setup. During a round, **Restart** and **Main Menu** discard the unfinished game.

| Difficulty | Word length | Starting score |
| --- | --- | ---: |
| Easy | 4–5 letters | 60 |
| Medium | 6–8 letters | 90 |
| Hard | 9 or more letters | 120 |

A win keeps the starting score minus 8 points per mistake and 10 points if a hint was used. A loss scores zero. For example, winning a Medium round after one mistake and a hint earns **90 − 8 − 10 = 72 points**.

The **Leaderboard** opens on **All** with **Hide losses** checked. Select **Easy**, **Medium** or **Hard** to see scores for that level. Clear the checkbox to include losses. The game filters before ranking and displays the top ten matching rounds. A player can appear more than once. Earlier results come first when scores are equal.

## Follow a guess through the code

Suppose the hidden word is **pepper**. The player enters **P**.

1. `WordGame.guess` checks the input and changes it to lowercase.
2. `HashTable.insert("p")` checks the matching bucket. If the letter is already there, the round reports a duplicate and stops processing the guess.
3. `linear_search("pepper", "p")` walks through the word and returns positions `[0, 2, 3]`. The board becomes `P _ P P _ _`.
4. For the paid hint, `Trie.get_words_with_prefix("p", limit=4)` follows the **p** branch. The recursive `dfs_words` stops at four complete words or the end of the branch. The game skips **pepper** and shows up to three examples.
5. `WordGame.matching_count()` searches the whole dictionary with `Trie.get_words_matching("p_pp__", banned)`. The six blanks at the start match 30 words. The three revealed letters narrow that to one. The screen shows the count and keeps the answer hidden. Only single-letter misses rule out letters in blanks. A missed whole word uses an attempt and leaves this count alone.
6. At the end of the round, the game writes the result to JSON. The leaderboard filters the saved rows, calls `merge_sort` on the selection, then displays the first ten.

## Files

| File | Purpose |
| --- | --- |
| `main.py` | Tkinter screens, live hint display, help and leaderboard controls |
| `game.py` | Round rules, scoring, hint counts, leaderboard filtering and JSON storage |
| `algorithms.py` | Trie, limited and pruned DFS, resizing chained Hash Table, Linear Search and stable Merge Sort |
| `words.py` | Six word lists and `CLUES` with two Uzbek clues per Easy word and one per Medium or Hard word |
| `scores.json` | Local completed rounds, initially an empty list |
| `test_algorithms.py` | Algorithm, round, clue, filtering, benchmark and storage tests |
| `test_results.py` | Tkinter tests for clues, live hints, results, filters, navigation and saving |
| `benchmark.py` | Seven lookup comparisons, index construction times and peak allocation measurements |
| `PRESENTATION_NOTES.md` | A short talk, a live demo plan, and five practice questions |

## Algorithms and complexity

A **Trie** shares the first letters of words. Each node has a dictionary of child letters and a flag for a complete word. `search("map")` needs the flag. `starts_with("map")` only needs the path. **DFS** follows one child down, records any complete word, then steps back and tries the next child.

The **Hash Table** turns a string into a bucket number. Two different guesses can get the same number. This is a *collision*. Each bucket holds a list called a *chain*. The table computes the bucket once for a normal lookup or insertion, then checks the actual keys in the chain. A duplicate leaves the key count and capacity alone.

**Merge Sort** splits the records into halves, sorts each half and merges them by taking the larger key first. Its optional `key` function defaults to the score. On a tie it takes the record from the left half. **Linear Search** checks each letter in order because one guess can match several positions.

| Operation | Time | Extra space for one operation |
| --- | --- | --- |
| Trie insert, word length *L* | O(L) | Up to O(L) new nodes |
| Trie exact search or prefix check, input length *L* | O(L), or O(1) if the first letter is missing | O(1) |
| Prefix DFS with optional limit *k* | O(P + Vₖ + C) | O(P + H) for path and calls, plus O(R + C) for results |
| Pruned DFS for a board of length *L* | O(V + R × L) for a fixed alphabet and at most six banned letters | O(L) for path and calls, plus O(R × L) for results |
| Hash Table lookup or insertion | O(K) average lookup and amortized average insertion. O(N × K) if all keys collide. | O(1) for a lookup or ordinary insertion |
| Double the bucket count and rehash | O(N × K) | O(N) temporary bucket space at the growth threshold |
| Clear the Hash Table | O(B + N) | O(1) extra space, keeping the buckets |
| Linear Search for all letter positions | O(L) for every guess it checks | O(M) for matching positions |
| Merge Sort of *N* scores with a constant-time key | O(N log N) | O(N) at peak, including an O(log N) call stack |
| Filter *N* scores, then rank *F* matching rows | O(N + F log F) | O(F) for selection and sorting |

For a prefix of length *P*, *Vₖ* counts the nodes visited from the prefix node until the *k*th word is found. An unlimited search or a limit larger than the number of matches explores the entire branch. A limit of zero returns no words. *H* is the deepest additional path visited, *R* counts results and *C* is their total length. Joining letters to build each result takes time.

For a pattern, *V* counts visited nodes. A known letter selects one child directly. At an underscore, DFS skips branches beginning with a banned letter. At depth *L* it accepts only complete words and stops. With all blanks and no bans, it can visit every node through that depth, including prefixes of longer words, and return every word of length *L*. Revealed letters usually cut off many branches. *M* counts positions found by Linear Search.

The Trie adds at most one node per inserted letter. The Hash Table uses O(B + N) space for *B* buckets and *N* key references, plus the strings themselves. *K* is the maximum key length. When a new key pushes the load factor *N/B* above 0.75, the table doubles the bucket count and redistributes the keys. One rehash costs O(N × K). Doubling spreads that work across many insertions, giving O(K) amortized average time when keys spread evenly. The collision test and crowded benchmark use `resize=False` to keep long chains.

## Benchmark results

Run `python3 benchmark.py` to reproduce the comparison. This run used an Apple M2 Mac with macOS 27.2.1 (arm64) and CPython 3.12.10.

```text
Mean lookup time (microseconds)
              Prefix search                       Exact search
 Words      Trie      Scan    Bisect      Hash   Crowded       Set      Scan
   100     0.591     5.612     0.301     0.382     0.451     0.025     0.755
  1000     0.673    51.001     0.372     0.399     0.412     0.025     5.875
  5000     1.858   246.801     0.789     0.388     0.452     0.023    28.986

Index construction
 Words  Index          Median ms    Peak KiB
   100  Trie               0.049        73.5
   100  HashTable          0.066        24.2
   100  Sorted list        0.004         0.9
   100  Set                0.001        10.3
  1000  Trie               0.533       597.0
  1000  HashTable          0.788       236.0
  1000  Sorted list        0.088        11.8
  1000  Set                0.010        40.3
  5000  Trie               2.634      2248.8
  5000  HashTable          4.156      1164.9
  5000  Sorted list        0.287        58.5
  5000  Set                0.084       640.3
```

Each size uses unique four-letter synthetic strings. The prefix methods return every match. The exact methods return a Boolean. Before timing a size, the program checks every method against a linear scan for all four queries. It compares prefix results in sorted order so traversal order can differ. Three queries come from the first, middle and last words, and one is absent. The three matching prefixes use two letters. Five trials of 50 batches give 1,000 lookups per method and size.

**Bisect** finds the first possible match in a sorted list, then collects consecutive matches. **Hash** starts with one bucket per input word and grows once. **Crowded** fixes the bucket count at one tenth of the word count, giving an average of ten keys per bucket. **Set** uses Python’s built-in set. The two **Scan** columns show linear prefix and exact searches.

The construction table gives the median of five builds timed with `perf_counter()`. A separate build under `tracemalloc` measures peak additional Python allocations in KiB, including temporary allocations during construction. The input strings already exist when tracing starts. The measurements exclude the rest of the process and the lookup timings exclude index construction.

At 5,000 words, bisect took 0.789 µs per prefix query, the Trie took 1.858 µs and scanning took 246.801 µs. These short prefixes produced few results. The sorted list could copy references to those strings, while the Trie traversed nodes and assembled each result. Building the Trie also used much more peak memory than sorting the list (2,248.8 versus 58.5 KiB).

For exact queries at that size, Python’s set was fastest at 0.023 µs. The hand-written table took 0.388 µs, rising to 0.452 µs with longer chains. CPython implements sets in C and can reuse a string’s cached hash. The custom table processes each character in Python. Its resizing also contributes to peak build memory. Timings vary with the machine, query mix, shared prefixes and number of matches. This benchmark measures unrestricted prefix searches. The paid hint uses a four-word limit and a separate board search.

## Tests and saved data

Run `python3 -m unittest -v`. Core tests cover both DFS searches, early stopping, collisions and growth, stable ranking, filtering, guess rules, all 108 words and their clues, benchmark checks and JSON storage. Tkinter tests exercise the live hint, clue display, result screens, navigation, leaderboard controls, confetti cleanup and save retries. They skip when Tk or a display is unavailable. Tests use temporary score files.

`scores.json` starts as `[]`. Each completed round stores the player name, score, difficulty and result. A missing file is created on the next successful save. If existing data is damaged, the game preserves the file and offers **Retry save**. Correct the data or move the damaged file aside before retrying.

The game creates `scores.json.tmp` exclusively, writes the full updated list and replaces `scores.json` only after the write succeeds. A temporary file up to and including 30 minutes old produces a **Save in progress** message. Retry after the other writer finishes. If its last modification was more than 30 minutes ago, the next save removes the stale file automatically and uses the last completed scores.
