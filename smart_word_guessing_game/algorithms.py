"""The five Data Structures II algorithms used by the game."""


class TrieNode:
    def __init__(self):
        self.children = {}
        self.is_word = False


def dfs_words(node, path, matches, limit=None):
    """Visit one branch at a time. Only complete words go in matches."""
    if limit is not None and len(matches) >= limit:
        return
    if node.is_word:
        matches.append("".join(path))
        if limit is not None and len(matches) >= limit:
            return
    for letter, child in node.children.items():
        path.append(letter)
        dfs_words(child, path, matches, limit)
        path.pop()  # Go back to the parent before trying the next branch.
        if limit is not None and len(matches) >= limit:
            return


class Trie:
    def __init__(self):
        self.root = TrieNode()

    def insert(self, word):
        node = self.root
        for letter in word:
            if letter not in node.children:
                node.children[letter] = TrieNode()
            node = node.children[letter]
        node.is_word = True

    def _find_node(self, text):
        node = self.root
        for letter in text:
            if letter not in node.children:
                return None
            node = node.children[letter]
        return node

    def search(self, word):
        node = self._find_node(word)
        return node is not None and node.is_word

    def starts_with(self, prefix):
        return self._find_node(prefix) is not None

    def get_words_with_prefix(self, prefix, limit=None):
        matches = []
        node = self._find_node(prefix)
        if node is not None:
            dfs_words(node, list(prefix), matches, limit)
        return matches

    def get_words_matching(self, pattern, banned=()):
        """Follow known letters and branch only at unknown positions."""
        matches = []
        path = []
        blocked = HashTable()
        for letter in banned:
            blocked.insert(letter)

        def visit(node):
            depth = len(path)
            if depth == len(pattern):
                if node.is_word:
                    matches.append("".join(path))
                return

            known = pattern[depth]
            if known != "_":
                if known in node.children:
                    path.append(known)
                    visit(node.children[known])
                    path.pop()
                return

            for letter, child in node.children.items():
                if not blocked.contains(letter):
                    path.append(letter)
                    visit(child)
                    path.pop()

        visit(self.root)
        return matches


class HashTable:
    """A string set. Each bucket is a separate list (a chain)."""

    def __init__(self, bucket_count=13, resize=True):
        if bucket_count < 1:
            raise ValueError("A hash table needs at least one bucket.")
        self.buckets = [[] for _ in range(bucket_count)]
        self.size = 0
        self.resize = resize

    def _bucket(self, key):
        index = 0
        for letter in key:
            index = (index * 31 + ord(letter)) % len(self.buckets)
        return self.buckets[index]

    @staticmethod
    def _in_chain(bucket, key):
        for saved_key in bucket:
            if saved_key == key:
                return True
        return False

    def contains(self, key):
        return self._in_chain(self._bucket(key), key)

    def insert(self, key):
        bucket = self._bucket(key)
        if self._in_chain(bucket, key):
            return False
        bucket.append(key)
        self.size += 1
        if self.resize and self.size > 0.75 * len(self.buckets):
            self._rehash()
        return True

    def _rehash(self):
        old_buckets = self.buckets
        self.buckets = [[] for _ in range(2 * len(old_buckets))]
        for bucket in old_buckets:
            for key in bucket:
                # The keys are already unique, so no duplicate check is needed.
                self._bucket(key).append(key)

    def clear(self):
        for bucket in self.buckets:
            bucket.clear()
        self.size = 0


def linear_search(word, letter):
    """Return every matching position, including repeated letters."""
    positions = []
    for index, character in enumerate(word):
        if character == letter:
            positions.append(index)
    return positions


def merge_sort(records, key=lambda row: row["score"]):
    """Rank by descending key, keeping the earlier record on ties."""
    if len(records) <= 1:
        return records[:]
    middle = len(records) // 2
    left = merge_sort(records[:middle], key)
    right = merge_sort(records[middle:], key)

    ranked = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        if key(left[i]) >= key(right[j]):
            ranked.append(left[i])
            i += 1
        else:
            ranked.append(right[j])
            j += 1
    ranked.extend(left[i:])
    ranked.extend(right[j:])
    return ranked
