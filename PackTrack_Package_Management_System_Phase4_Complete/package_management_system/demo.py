"""Phase 4 demonstration: python demo.py  (runs every algorithm use-case with sample data)"""
import ds

items = [{'tracking_no': 'PT1001', 'weight': 12.5, 'value': 4000}, {'tracking_no': 'PT1002', 'weight': 8, 'value': 2500},
         {'tracking_no': 'PT1003', 'weight': 20, 'value': 9000}, {'tracking_no': 'PT1004', 'weight': 5.5, 'value': 1500},
         {'tracking_no': 'PT1005', 'weight': 15, 'value': 5200}, {'tracking_no': 'PT1006', 'weight': 3, 'value': 2800}]

for cap in (10, 25, 50):
    print(f"\n=== Truck capacity {cap} kg ===")
    for a in ds.compare_load_algorithms(items, cap):
        ids = ", ".join(i['tracking_no'] for i in a['selected']) or "-"
        extra = f" nodes={a['nodes']}" if 'nodes' in a else ""
        print(f"{a['name']:<38} value={a['value']:<6} weight={a['weight']:<5} time={a['ms']}ms{extra}\n    packages: {ids}")

print("\n=== Edge cases ===")
print("Empty list      :", ds.knapsack_01([], 10)[0])
print("Zero capacity   :", ds.knapsack_01(items, 0)[0])
print("Nothing fits    :", ds.greedy_load(items, 1)[0])
print("Greedy vs DP    :", ds.greedy_load([{'weight':1,'value':30},{'weight':5,'value':100},{'weight':5,'value':100}], 10)[0],
      "vs", ds.knapsack_01([{'weight':1,'value':30},{'weight':5,'value':100},{'weight':5,'value':100}], 10)[0])
