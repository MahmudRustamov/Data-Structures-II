"""Round rules and local score storage, independent of Tkinter."""

import json
import os
import random
import time
from pathlib import Path

if os.name == "posix":
    import fcntl

from algorithms import HashTable, Trie, linear_search, merge_sort
from words import CLUES, WORDS


BASE_POINTS = {"Easy": 60, "Medium": 90, "Hard": 120}
MAX_MISTAKES = 6
MISTAKE_COST = 8
HINT_COST = 10
STALE_SECONDS = 30 * 60
SCORES_FILE = Path(__file__).with_name("scores.json")


def difficulty_for(word):
    if len(word) <= 5:
        return "Easy"
    if len(word) <= 8:
        return "Medium"
    return "Hard"


def build_trie():
    trie = Trie()
    for words in WORDS.values():
        for word in words:
            trie.insert(word)
    return trie


def new_game(difficulty, trie, previous_word=None):
    choices = []
    for category, words in WORDS.items():
        for word in words:
            if difficulty_for(word) == difficulty and word != previous_word:
                choices.append((word, category))
    if not choices:
        raise ValueError("No words available for this difficulty.")
    word, category = random.choice(choices)
    return WordGame(word, category, trie)


class WordGame:
    def __init__(self, word, category, trie):
        self.word = word
        self.category = category
        self.difficulty = difficulty_for(word)
        self.trie = trie
        self.guessed = HashTable()
        self.revealed = ["_"] * len(word)
        self.misses = []
        self._hint_intro = ""
        self.result = "Playing"

    def remaining(self):
        return MAX_MISTAKES - len(self.misses)

    def visible_clues(self):
        clues = CLUES.get(self.word, ())
        return clues if len(self.misses) >= 2 else clues[:1]

    def score(self):
        if self.result == "Loss":
            return 0
        points = BASE_POINTS[self.difficulty] - MISTAKE_COST * len(self.misses)
        if self._hint_intro:
            points -= HINT_COST
        return max(0, points)

    def guess(self, text):
        if self.result != "Playing":
            return "finished"
        guess = text.strip()
        if len(guess) not in (1, len(self.word)) or not guess.isascii() or not guess.isalpha():
            return "invalid"
        guess = guess.lower()
        if not self.guessed.insert(guess):
            return "duplicate"

        if guess == self.word:
            self.revealed[:] = self.word
            self.result = "Win"
            return "correct"

        positions = linear_search(self.word, guess) if len(guess) == 1 else []
        if positions:
            for index in positions:
                self.revealed[index] = guess
            if "_" not in self.revealed:
                self.result = "Win"
            return "correct"

        self.misses.append(guess)
        if self.remaining() == 0:
            self.result = "Loss"
        return "incorrect"

    def matching_count(self):
        banned = [guess for guess in self.misses if len(guess) == 1]
        return len(self.trie.get_words_matching("".join(self.revealed), banned))

    @property
    def hint_text(self):
        if not self._hint_intro:
            return ""
        count = self.matching_count()
        phrase = "word matches" if count == 1 else "words match"
        return f"{self._hint_intro}\n{count} dictionary {phrase} the current board."

    def use_hint(self):
        if self.result != "Playing" or self._hint_intro:
            return self.hint_text
        first = self.word[0]
        examples = []
        for word in self.trie.get_words_with_prefix(first, limit=4):
            if word != self.word:
                examples.append(word)
            if len(examples) == 3:
                break
        self._hint_intro = f"First letter: {first.upper()}."
        if examples:
            self._hint_intro += "  Other words starting with it: " + ", ".join(examples) + "."
        return self.hint_text


def leaderboard_rows(records, difficulty="All", hide_losses=True):
    selected = []
    for row in records:
        if difficulty != "All" and row["difficulty"] != difficulty:
            continue
        if hide_losses and row["result"] == "Loss":
            continue
        selected.append(row)
    return merge_sort(selected)[:10]


def load_scores(path=SCORES_FILE):
    try:
        with path.open(encoding="utf-8") as file:
            records = json.load(file)
    except FileNotFoundError:
        return []
    except (ValueError, UnicodeError) as error:
        raise ValueError("scores.json contains unreadable data.") from error

    if not isinstance(records, list):
        raise ValueError("scores.json must contain a list of results.")
    for row in records:
        if (not isinstance(row, dict) or not isinstance(row.get("name"), str)
                or type(row.get("score")) is not int
                or row.get("difficulty") not in ("Easy", "Medium", "Hard")
                or row.get("result") not in ("Win", "Loss")):
            raise ValueError("scores.json contains an invalid result.")
    return records


def _remove_stale_save(pending):
    try:
        if time.time() - pending.stat().st_mtime <= STALE_SECONDS:
            return
        if os.name == "posix":
            # Two cleaners may see the same old file. Lock it and check that
            # the path still refers to it before removing it.
            with pending.open("rb") as old:
                fcntl.flock(old, fcntl.LOCK_EX)
                if not os.path.samefile(old.fileno(), pending):
                    return
                if time.time() - pending.stat().st_mtime > STALE_SECONDS:
                    pending.unlink()
        else:
            pending.unlink()
    except FileNotFoundError:
        pass  # Another writer already moved or removed the file.


def save_score(record, path=SCORES_FILE):
    # Only one writer can create this file. Replace scores.json after the full write.
    pending = path.with_name(path.name + ".tmp")
    _remove_stale_save(pending)
    try:
        file = pending.open("x", encoding="utf-8")
    except FileExistsError as error:
        raise OSError("Save in progress. Please retry shortly.") from error
    try:
        with file:
            records = load_scores(path)
            records.append(record)
            json.dump(records, file, indent=2, ensure_ascii=False)
            file.write("\n")
        pending.replace(path)
    except (OSError, ValueError, TypeError):
        pending.unlink(missing_ok=True)
        raise
