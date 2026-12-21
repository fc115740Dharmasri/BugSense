"""Choose the similarity threshold from DATA (precision / recall / F1) - Member 2.

How the test works
------------------
The dataset has known duplicate pairs: (duplicate report -> original report).
For every known duplicate report we pretend it was just submitted and run the
real detector logic against ALL other reports of the project. Then we check:

  * Hit@1 / Hit@5 / MRR : is a report of the SAME duplicate group (the original, or another
                          duplicate of it) ranked 1st / in the top 5?
  * For each threshold  : how many real duplicates are caught (recall), and how many
                          ordinary reports are wrongly flagged (false alarms -> precision).

Run (after generating the vectorizer artifacts):
    python -m src.detection.evaluate_threshold --project firefox \
        --pairs-csv data/firefox/firefox_bugs_relationships_final.csv

Column names can be changed with --id-col, --dup-col and --orig-col, so the same
script works for the VS Code relationship file.

Note: some "ordinary" reports may really be unlabelled duplicates, so false alarms
here are a slightly pessimistic estimate.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.nlp.vectorizer import (
    SUPPORTED_PROJECTS,
    load_project_dataset,
    load_vectorizer,
    normalize_project_name,
    transform_reports,
)

THRESHOLDS = np.round(np.arange(0.05, 0.96, 0.05), 2)


def load_pairs(pairs_csv, dup_col, orig_col, valid_ids) -> pd.DataFrame:
    """Known duplicate pairs where both reports exist. (A,B) and (B,A) count once."""
    pairs = pd.read_csv(pairs_csv)[[dup_col, orig_col]].dropna()
    pairs.columns = ["dup", "orig"]
    pairs = pairs.astype("int64")
    pairs = pairs[pairs["dup"].isin(valid_ids) & pairs["orig"].isin(valid_ids)]
    pairs = pairs[pairs["dup"] != pairs["orig"]]
    key = pairs.apply(lambda r: tuple(sorted((r["dup"], r["orig"]))), axis=1)
    return pairs[~key.duplicated()].reset_index(drop=True)


def duplicate_groups(pairs: pd.DataFrame, row_of: dict) -> tuple:
    """Group reports that are linked by duplicate pairs (A dup of B, C dup of B -> A, B, C)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    a = pairs["dup"].map(row_of).to_numpy()
    b = pairs["orig"].map(row_of).to_numpy()
    n = len(row_of)
    graph = coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n))
    _, labels = connected_components(graph, directed=False)
    members: dict = {}
    for row, label in enumerate(labels):
        members.setdefault(label, []).append(row)
    return labels, members


def query_results(matrix, query_rows, labels=None, members=None, chunk=400):
    """For each query row: best score among the OTHER reports, and the rank of the best
    report from its own duplicate group (rank 1 = most similar of all)."""
    top_scores, ranks = [], []
    # Use float32 and cap each dense similarity batch to ~64 MB so 500k-row corpora stay memory-safe
    mat = matrix.astype(np.float32, copy=False).tocsr()
    mat_t = mat.T
    max_batch_bytes = 64 * 1024 * 1024
    safe_chunk = max(1, min(chunk, max_batch_bytes // max(1, mat.shape[0] * 4)))
    for start in range(0, len(query_rows), safe_chunk):
        rows = query_rows[start:start + safe_chunk]
        sims = (mat[rows] @ mat_t).toarray()
        sims[np.arange(len(rows)), rows] = -1.0  # a report is never compared with itself
        top_scores.extend(sims.max(axis=1))
        if labels is not None:
            for i, row in enumerate(rows):
                group = [r for r in members[labels[row]] if r != row]
                best_group_score = sims[i, group].max()
                ranks.append(int((sims[i] > best_group_score).sum()) + 1)
    return np.array(top_scores, dtype=float), (np.array(ranks) if labels is not None else None)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", required=True, choices=list(SUPPORTED_PROJECTS))
    p.add_argument("--pairs-csv", required=True, type=Path)
    p.add_argument("--reports-csv", type=Path, default=None, help="default: the project dataset used by Member 1")
    p.add_argument("--id-col", default="Issue id", help="report id column in the reports file")
    p.add_argument("--dup-col", default="Issue id", help="duplicate report id column in the pairs file")
    p.add_argument("--orig-col", default="Duplicate id", help="original report id column in the pairs file")
    p.add_argument("--top-k", type=int, default=5)
    p.add_argument("--max-queries", type=int, default=None, help="optional cap on sampled queries for large datasets")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", type=Path, default=None, help="save the threshold table as CSV")
    args = p.parse_args()

    project = normalize_project_name(args.project)
    reports = (
        pd.read_csv(args.reports_csv)
        if args.reports_csv
        else load_project_dataset(project)
    )
    reports = reports.drop_duplicates(args.id_col).reset_index(drop=True)
    row_of = {int(i): r for r, i in enumerate(reports[args.id_col])}

    bundle = load_vectorizer(project)
    matrix = transform_reports(bundle, reports).tocsr()
    pairs = load_pairs(args.pairs_csv, args.dup_col, args.orig_col, set(row_of))
    print(f"{project}: {len(reports)} reports, {len(pairs)} known duplicate pairs\n")

    # --- duplicate queries: a report of the same duplicate group should be found -------------------
    rng = np.random.default_rng(args.seed)
    dup_rows = pairs["dup"].map(row_of).to_numpy()
    if args.max_queries is not None and args.max_queries < len(dup_rows):
        dup_rows = rng.choice(dup_rows, size=args.max_queries, replace=False)
        print(f"Sampling {len(dup_rows)} duplicate queries and {len(dup_rows)} ordinary queries (--max-queries)\n")
    labels, members = duplicate_groups(pairs, row_of)
    dup_top, ranks = query_results(matrix, dup_rows, labels, members)

    # --- ordinary queries (not in any pair): anything flagged is a false alarm ----
    in_pairs = set(pairs["dup"]) | set(pairs["orig"])
    others = np.array([r for i, r in row_of.items() if i not in in_pairs])
    other_rows = rng.choice(others, size=min(len(dup_rows), len(others)), replace=False)
    other_top, _ = query_results(matrix, other_rows)

    print(f"Hit@1 = {np.mean(ranks == 1):.3f} | Hit@{args.top_k} = {np.mean(ranks <= args.top_k):.3f} "
          f"| MRR = {np.mean(1.0 / ranks):.3f}")
    print(f"Median best score - real duplicates: {np.median(dup_top):.3f} | ordinary reports: {np.median(other_top):.3f}\n")

    found = ranks <= args.top_k  # a report of its own duplicate group is among the top-k
    rows = []
    for t in THRESHOLDS:
        tp = int(((dup_top >= t) & found).sum())
        fp = int((other_top >= t).sum())
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / len(dup_rows)
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        rows.append({"threshold": t, "precision": precision, "recall": recall, "f1": f1,
                     "false_alarm_rate": fp / len(other_rows)})
    table = pd.DataFrame(rows)
    print(table.round(3).to_string(index=False))
    best = table.loc[table["f1"].idxmax()]
    print(f"\nBest F1 = {best['f1']:.3f} at threshold {best['threshold']:.2f} "
          f"(precision {best['precision']:.3f}, recall {best['recall']:.3f})")

    if args.out:
        table.round(4).to_csv(args.out, index=False)
        print(f"Saved table to {args.out}")


if __name__ == "__main__":
    main()
