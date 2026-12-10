"""
ds.py -- Core Data Structures & Algorithms for PackTrack (Package Management System)

Phase 1: Linear Data Structures  -> Node, LinkedList, Stack, Queue, evaluate_postfix
Phase 2: Hierarchical & Graph    -> TreeNode/category tree traversals, BSTNode/BST, Graph (BFS/DFS)
Phase 3: Searching & Sorting     -> linear_search, binary_search, merge_sort, quick_sort, compare_sorts
Phase 4: Algorithmic Problem Solving -> knapsack_01 (DP), greedy_load (Greedy), backtrack_load (Backtracking),
                                        compare_load_algorithms (all three on the same truck-loading problem)
"""

import time
import copy
import math
from collections import defaultdict, deque

# ============================================================
# PHASE 1 - LINEAR DATA STRUCTURES
# ============================================================

class Node:
    def __init__(self, data):
        self.data = data
        self.next = None


class LinkedList:
    """Generic singly linked list used to model the pending-pickup package list."""

    def __init__(self):
        self.head = None

    def insert_end(self, data):
        node = Node(data)
        if not self.head:
            self.head = node
            return
        cur = self.head
        while cur.next:
            cur = cur.next
        cur.next = node

    def delete(self, match_fn):
        prev, cur = None, self.head
        while cur:
            if match_fn(cur.data):
                if prev:
                    prev.next = cur.next
                else:
                    self.head = cur.next
                return True
            prev, cur = cur, cur.next
        return False

    def traverse(self):
        out, cur = [], self.head
        while cur:
            out.append(cur.data)
            cur = cur.next
        return out


class Stack:
    """LIFO stack used for (a) postfix cost evaluation and (b) undo of status changes."""

    def __init__(self):
        self.items = []

    def push(self, item):
        self.items.append(item)

    def pop(self):
        return self.items.pop() if self.items else None

    def peek(self):
        return self.items[-1] if self.items else None

    def is_empty(self):
        return len(self.items) == 0

    def to_list(self):
        return list(reversed(self.items))


class Queue:
    """FIFO queue used for the warehouse dispatch queue."""

    def __init__(self):
        self.items = []

    def enqueue(self, item):
        self.items.append(item)

    def dequeue(self):
        return self.items.pop(0) if self.items else None

    def to_list(self):
        return list(self.items)


def evaluate_postfix(tokens):
    """Evaluate a postfix (RPN) token list using a stack, e.g. ['5','10','*']."""
    st = Stack()
    for tok in tokens:
        if tok in ('+', '-', '*', '/'):
            b, a = st.pop(), st.pop()
            if tok == '+':
                st.push(a + b)
            elif tok == '-':
                st.push(a - b)
            elif tok == '*':
                st.push(a * b)
            else:
                st.push(a / b if b else 0)
        else:
            st.push(float(tok))
    return st.pop()


def calculate_shipping_cost(weight, distance, base_rate=10, distance_rate=2):
    """Shipping cost = (weight * base_rate) + (distance * distance_rate), computed
    via a postfix expression evaluated on a stack (Phase 1 requirement)."""
    tokens = [str(weight), str(base_rate), '*', str(distance), str(distance_rate), '*', '+']
    steps = list(tokens)
    return evaluate_postfix(tokens), steps


# ============================================================
# PHASE 2 - HIERARCHICAL & GRAPH STRUCTURES
# ============================================================

class TreeNode:
    def __init__(self, name):
        self.name = name
        self.left = None
        self.right = None


def build_category_tree():
    root = TreeNode("All Packages")
    root.left = TreeNode("Electronics")
    root.right = TreeNode("Non-Electronics")
    root.left.left = TreeNode("Mobile & Accessories")
    root.left.right = TreeNode("Computer Parts")
    root.right.left = TreeNode("Documents")
    root.right.right = TreeNode("Clothing & Misc")
    return root


def inorder(node, out=None):
    out = [] if out is None else out
    if node:
        inorder(node.left, out)
        out.append(node.name)
        inorder(node.right, out)
    return out


def preorder(node, out=None):
    out = [] if out is None else out
    if node:
        out.append(node.name)
        preorder(node.left, out)
        preorder(node.right, out)
    return out


def postorder(node, out=None):
    out = [] if out is None else out
    if node:
        postorder(node.left, out)
        postorder(node.right, out)
        out.append(node.name)
    return out


class BSTNode:
    def __init__(self, key, data):
        self.key, self.data = key, data
        self.left = self.right = None


class BST:
    """Binary Search Tree indexed on tracking_no for O(log n) average lookup."""

    def __init__(self):
        self.root = None

    def insert(self, key, data):
        self.root = self._insert(self.root, key, data)

    def _insert(self, node, key, data):
        if node is None:
            return BSTNode(key, data)
        if key < node.key:
            node.left = self._insert(node.left, key, data)
        elif key > node.key:
            node.right = self._insert(node.right, key, data)
        else:
            node.data = data
        return node

    def search(self, key):
        node, comparisons = self.root, 0
        while node:
            comparisons += 1
            if key == node.key:
                return node.data, comparisons
            node = node.left if key < node.key else node.right
        return None, comparisons


class Graph:
    """Undirected weighted graph modelling the warehouse network."""

    def __init__(self):
        self.adj = defaultdict(list)

    def add_edge(self, u, v, weight=1):
        self.adj[u].append((v, weight))
        self.adj[v].append((u, weight))

    def bfs_path(self, start, end):
        if start == end:
            return [start]
        visited = {start}
        queue = deque([[start]])
        while queue:
            path = queue.popleft()
            node = path[-1]
            for neighbor, _ in self.adj[node]:
                if neighbor not in visited:
                    if neighbor == end:
                        return path + [neighbor]
                    visited.add(neighbor)
                    queue.append(path + [neighbor])
        return None

    def dfs_path(self, start, end, visited=None, path=None):
        visited = set() if visited is None else visited
        path = [start] if path is None else path
        visited.add(start)
        if start == end:
            return path
        for neighbor, _ in self.adj[start]:
            if neighbor not in visited:
                result = self.dfs_path(neighbor, end, visited, path + [neighbor])
                if result:
                    return result
        return None


# ============================================================
# PHASE 3 - SEARCHING & SORTING
# ============================================================

def linear_search(arr, target, key=lambda x: x):
    comparisons = 0
    for i, item in enumerate(arr):
        comparisons += 1
        if key(item) == target:
            return i, comparisons
    return -1, comparisons


def binary_search(arr, target, key=lambda x: x):
    lo, hi, comparisons = 0, len(arr) - 1, 0
    while lo <= hi:
        comparisons += 1
        mid = (lo + hi) // 2
        if key(arr[mid]) == target:
            return mid, comparisons
        if key(arr[mid]) < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, comparisons


def merge_sort(arr, key=lambda x: x):
    if len(arr) <= 1:
        return arr[:]
    mid = len(arr) // 2
    left, right = merge_sort(arr[:mid], key), merge_sort(arr[mid:], key)
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            result.append(left[i]); i += 1
        else:
            result.append(right[j]); j += 1
    result.extend(left[i:]); result.extend(right[j:])
    return result


def quick_sort(arr, key=lambda x: x):
    if len(arr) <= 1:
        return arr[:]
    pivot = key(arr[len(arr) // 2])
    left = [x for x in arr if key(x) < pivot]
    mid = [x for x in arr if key(x) == pivot]
    right = [x for x in arr if key(x) > pivot]
    return quick_sort(left, key) + mid + quick_sort(right, key)


def compare_sorts(arr, key=lambda x: x):
    a1 = copy.deepcopy(arr); t0 = time.perf_counter(); merge_sort(a1, key); t1 = time.perf_counter()
    a2 = copy.deepcopy(arr); t2 = time.perf_counter(); quick_sort(a2, key); t3 = time.perf_counter()
    return {
        'n': len(arr),
        'merge_sort_ms': round((t1 - t0) * 1000, 4),
        'quick_sort_ms': round((t3 - t2) * 1000, 4),
        'merge_sort_complexity': 'O(n log n)',
        'quick_sort_complexity': 'O(n log n) avg, O(n^2) worst',
    }


# ============================================================
# PHASE 4 - BASIC ALGORITHMIC PROBLEM SOLVING
# Problem domain: Truck loading -- choose which packages go on a truck of
# limited weight capacity so the total declared value is as high as possible.
#   * Dynamic Programming : knapsack_01        (optimal,  O(n*W))
#   * Greedy              : greedy_load        (fast,     O(n log n), may be suboptimal)
#   * Backtracking        : backtrack_load     (optimal,  O(2^n) worst case, with pruning)
# ============================================================

WEIGHT_SCALE = 10  # package weights have 0.1 kg precision -> scale to integers for the DP table


def _total(items, field):
    return sum(i[field] for i in items)


def knapsack_01(items, capacity, return_table=False):
    """0/1 Knapsack (Dynamic Programming).
    items: list of dicts with 'weight' (kg, may be fractional) and 'value'.
    Weights are scaled by WEIGHT_SCALE (rounded UP) and capacity is scaled (rounded DOWN),
    so the chosen set can never exceed the real capacity.
    Returns (max_value, selected_items) or (max_value, selected_items, dp) if return_table.
    """
    n = len(items)
    W = max(0, int(math.floor(float(capacity) * WEIGHT_SCALE + 1e-9)))
    wts = [max(0, int(math.ceil(float(it['weight']) * WEIGHT_SCALE - 1e-9))) for it in items]
    dp = [[0] * (W + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        w_i, v_i = wts[i - 1], items[i - 1]['value']
        for w in range(W + 1):
            dp[i][w] = dp[i - 1][w]
            if w_i <= w and dp[i - 1][w - w_i] + v_i > dp[i][w]:
                dp[i][w] = dp[i - 1][w - w_i] + v_i

    selected, w = [], W
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            selected.append(items[i - 1])
            w -= wts[i - 1]
    selected.reverse()
    if return_table:
        return dp[n][W], selected, dp
    return dp[n][W], selected


def greedy_load(items, capacity):
    """Greedy technique: repeatedly take the package with the best value-per-kg ratio
    (ties -> lighter first) if it still fits. Fast but not always optimal.
    Returns (total_value, selected_items)."""
    ranked = sorted(items, key=lambda x: (-(x['value'] / x['weight']) if x['weight'] > 0 else float('-inf'),
                                          x['weight']))
    selected, used = [], 0.0
    for it in ranked:
        if used + it['weight'] <= capacity + 1e-9:
            selected.append(it)
            used += it['weight']
    return _total(selected, 'value'), selected


def backtrack_load(items, capacity, max_items=20):
    """Backtracking: explore include/exclude decisions for each package (a binary decision
    tree), pruning a branch when (a) it exceeds capacity or (b) even taking every remaining
    package cannot beat the best value found so far.
    Only the first `max_items` packages are considered because the search is exponential.
    Returns (total_value, selected_items, nodes_explored)."""
    pool = sorted(items, key=lambda x: -x['value'])[:max_items]
    n = len(pool)
    suffix = [0] * (n + 1)                       # suffix[i] = value of everything from i onward
    for i in range(n - 1, -1, -1):
        suffix[i] = suffix[i + 1] + pool[i]['value']
    best = {'value': 0, 'chosen': []}
    nodes = [0]

    def solve(i, weight, value, chosen):
        nodes[0] += 1
        if value > best['value']:
            best['value'], best['chosen'] = value, list(chosen)
        if i == n or value + suffix[i] <= best['value']:      # leaf / bound prune
            return
        it = pool[i]
        if weight + it['weight'] <= capacity + 1e-9:          # choice 1: include
            chosen.append(it)
            solve(i + 1, weight + it['weight'], value + it['value'], chosen)
            chosen.pop()                                      # BACKTRACK
        solve(i + 1, weight, value, chosen)                   # choice 2: exclude

    solve(0, 0.0, 0, [])
    return best['value'], best['chosen'], nodes[0]


def compare_load_algorithms(items, capacity):
    """Run DP, Greedy and Backtracking on the same input and report value, weight, time."""
    out = []
    t = time.perf_counter(); v, sel = knapsack_01(items, capacity); dt = time.perf_counter() - t
    out.append({'name': 'Dynamic Programming (0/1 Knapsack)', 'value': v, 'selected': sel,
                'weight': round(_total(sel, 'weight'), 2), 'ms': round(dt * 1000, 4),
                'complexity': 'O(n x W)', 'optimal': 'Yes'})
    t = time.perf_counter(); v, sel = greedy_load(items, capacity); dt = time.perf_counter() - t
    out.append({'name': 'Greedy (best value/kg first)', 'value': v, 'selected': sel,
                'weight': round(_total(sel, 'weight'), 2), 'ms': round(dt * 1000, 4),
                'complexity': 'O(n log n)', 'optimal': 'Not guaranteed'})
    t = time.perf_counter(); v, sel, nodes = backtrack_load(items, capacity); dt = time.perf_counter() - t
    out.append({'name': 'Backtracking (with pruning)', 'value': v, 'selected': sel,
                'weight': round(_total(sel, 'weight'), 2), 'ms': round(dt * 1000, 4),
                'complexity': 'O(2^n) worst case', 'optimal': 'Yes (top %d packages)' % 20,
                'nodes': nodes})
    return out
