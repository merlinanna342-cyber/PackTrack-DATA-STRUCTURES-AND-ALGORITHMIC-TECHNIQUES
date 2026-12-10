# PackTrack — Package Management System (DSA Course Project)

A full-stack courier/parcel management web app built with **Flask + SQLite**, covering all
four prescribed DSA project phases with a working admin dashboard and user dashboard.

## Setup (Windows / macOS / Linux)

```bash
# 1. Extract the zip and move into the folder
cd package_management_system

# 2. (Recommended) create a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app (creates packtrack.db automatically on first run)
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

**Demo admin login:** `admin` / `admin123`
Regular users can self-register via the Register page.

## Phase → Feature Mapping

| Phase | Course Content | Where it lives |
|---|---|---|
| **Phase 1 — Linear Structures** | Linked list, stack, queue, postfix expression stack evaluation | `ds.py` (`LinkedList`, `Stack`, `Queue`, `evaluate_postfix`). User dashboard rebuilds a linked list of packages; Booking page computes shipping cost via a postfix stack evaluator; Admin **Dispatch Queue** page is a FIFO queue; Admin **Undo** page is a LIFO stack of status changes. |
| **Phase 2 — Hierarchical & Graph** | Binary tree traversals, BST, graph + BFS/DFS | `ds.py` (`TreeNode`, `BST`, `Graph`). Admin **Categories** page shows inorder/preorder/postorder of the category tree; **Track Package** (BST option) searches by tracking number; Admin **Route Finder** runs BFS or DFS across the warehouse graph. |
| **Phase 3 — Searching & Sorting** | Linear search, binary search, merge sort, quick sort, performance comparison | `ds.py` (`linear_search`, `binary_search`, `merge_sort`, `quick_sort`, `compare_sorts`). Track Package page offers linear/binary search; Admin **All Packages** page sorts by weight/value/date using merge or quick sort and shows a live timing comparison. |
| **Phase 4 — Algorithmic Problem Solving** | 0/1 Knapsack Dynamic Programming | `ds.py` (`knapsack_01`). Admin **Truck Loading Optimizer** page selects the package subset maximising declared value under a truck's weight capacity. |

## Project Structure

```
package_management_system/
├── app.py                 # Flask routes, auth, DB access
├── ds.py                  # All data structures & algorithms (Phases 1-4)
├── requirements.txt
├── templates/              # Jinja2 + Bootstrap 5 templates
└── static/css/style.css
```

## Roles

- **User:** register/login, book a package (auto-generates tracking number + cost),
  view "My Packages", track any package by tracking number.
- **Admin:** dashboard with stats, manage warehouses & routes, view/sort/update all
  packages, dispatch queue, undo, category tree, route finder, truck loading optimizer.

## Notes

- Database file `packtrack.db` is created automatically on first run, seeded with an
  admin account and 5 sample warehouses connected in a graph.
- Delete `packtrack.db` and re-run `python app.py` to reset all data.
