"""Quick smoke test: seed the DB, build the engine, run sample queries."""
from database import init_db, get_stats

init_db()
print("articles in db:", get_stats()["articles"])

from hybrid_search import get_engine

e = get_engine()
print("semantic backend:", e.semantic_backend, "| docs:", e.doc_count)

for q in ["Fed rate decision impact", "tech earnings this week",
          "oil price outlook", "purple elephant ballet"]:
    r = e.search(q, k=3)
    print(f"--- {q!r} -> {len(r)} results")
    for x in r:
        print(f"   {x['score']:.3f} sem={x['semantic_score']:.3f} "
              f"bm25={x['bm25_score']:.2f} [{x['source']}] {x['title'][:70]}")
