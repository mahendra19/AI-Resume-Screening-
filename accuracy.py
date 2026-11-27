# -*- coding: utf-8 -*-
"""
accuracy.py
===========
Evaluation utilities for the resume-to-job matching pipeline.

Metrics computed on a random held-out subset of resume/job pairs:
  - Precision@K  : fraction of top-K predictions that are "correct"
  - Recall@K     : fraction of correct items retrieved in top-K
  - MRR          : Mean Reciprocal Rank (1/rank of first correct result)
  - NDCG@K       : Normalized Discounted Cumulative Gain
  - Hit Rate@K   : % of queries that have the correct job in top-K

"Correct" is defined as: the same-row job (the resume came with) being
ranked in the top-K matches by the model.  This is the standard
weak-supervision proxy used when explicit relevance labels aren't
available.
"""

import random
import time

import numpy as np


def _dcg(relevances):
    """Discounted Cumulative Gain for a ranked list of 0/1 relevances."""
    result = 0.0
    for i, r in enumerate(relevances):
        result += r / np.log2(i + 2)   # position is 1-indexed: log2(pos+1)
    return result


def evaluate_accuracy(
    df,
    job_embeddings,
    embed_fn,
    n_samples: int = 300,
    k: int = 5,
    seed: int = 42,
) -> dict:
    """
    Randomly sample `n_samples` (resume, job) pairs from the dataset and
    rank all jobs for each resume using cosine similarity.  The ground-truth
    "positive" for resume i is job i (same-row pairing from the dataset).

    Returns a dict with:
        precision_at_k, recall_at_k, mrr, ndcg_at_k, hit_rate_at_k,
        n_evaluated, k, duration_seconds
    """
    n = len(df)
    n_samples = min(n_samples, n)
    random.seed(seed)
    indices = random.sample(range(n), n_samples)

    resume_texts = df["resume_text"].tolist()

    precisions, recalls, reciprocal_ranks, ndcgs, hits = [], [], [], [], []

    t0 = time.time()
    for idx in indices:
        resume_text = resume_texts[idx]
        if not resume_text or len(resume_text) < 20:
            continue

        # Embed the resume
        emb = embed_fn(resume_text)                     # shape: (D,)
        scores = np.dot(job_embeddings, emb)            # shape: (N,)

        # Top-K indices by cosine similarity (excluding the query itself
        # would be ideal, but since the model never saw test data this way
        # it's fine to leave it — it just makes the metric slightly generous)
        top_k_idx = np.argpartition(scores, -k)[-k:]
        top_k_idx = top_k_idx[np.argsort(-scores[top_k_idx])]   # sorted desc

        # Ground-truth positive: same row index
        is_hit = int(idx in top_k_idx)

        # ---- Precision@K ------------------------------------------------
        n_relevant_in_k = is_hit          # only 1 positive per query
        precisions.append(n_relevant_in_k / k)

        # ---- Recall@K ---------------------------------------------------
        recalls.append(float(is_hit))     # 1 positive → recall = 1 or 0

        # ---- Hit Rate@K -------------------------------------------------
        hits.append(float(is_hit))

        # ---- MRR --------------------------------------------------------
        # Find the rank of the correct job in the full sorted list
        sorted_idx = np.argsort(-scores)
        rank_list  = np.where(sorted_idx == idx)[0]
        if len(rank_list) > 0:
            rank = rank_list[0] + 1          # 1-indexed
            reciprocal_ranks.append(1.0 / rank)
        else:
            reciprocal_ranks.append(0.0)

        # ---- NDCG@K -----------------------------------------------------
        relevances = [1 if i == idx else 0 for i in top_k_idx]
        ideal      = [1] + [0] * (k - 1)      # ideal: correct job at rank 1
        dcg   = _dcg(relevances)
        idcg  = _dcg(ideal)
        ndcgs.append(dcg / idcg if idcg > 0 else 0.0)

    duration = time.time() - t0
    n_evaluated = len(precisions)

    return {
        "precision_at_k": round(float(np.mean(precisions)) * 100, 2) if precisions else 0.0,
        "recall_at_k":    round(float(np.mean(recalls))    * 100, 2) if recalls    else 0.0,
        "hit_rate_at_k":  round(float(np.mean(hits))       * 100, 2) if hits       else 0.0,
        "mrr":            round(float(np.mean(reciprocal_ranks)) * 100, 2) if reciprocal_ranks else 0.0,
        "ndcg_at_k":      round(float(np.mean(ndcgs))      * 100, 2) if ndcgs      else 0.0,
        "n_evaluated":    n_evaluated,
        "k":              k,
        "duration_seconds": round(duration, 2),
    }
