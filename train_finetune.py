"""
train_finetune.py
=================
Fine-tunes the Sentence-BERT model used for resume-to-job semantic matching
on the project's own resume/job dataset, then saves the model to:

    models/finetuned-resume-matcher/

app.py / embeddings.py will automatically prefer this fine-tuned model over
the default all-MiniLM-L6-v2 download if the directory exists.

Usage
-----
    python train_finetune.py                # full run (~10 min on CPU)
    python train_finetune.py --max 2000    # quick sanity check (2 k pairs)

Requirements
------------
All packages are already in requirements.txt.  The script uses
sentence-transformers' CosineSimilarityLoss with weak-supervision labels
derived from the base model's own cosine similarity scores.
"""

import argparse
import os
import random
import sys

import numpy as np
import torch
from sentence_transformers import SentenceTransformer, InputExample, losses
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator
from torch.utils.data import DataLoader

from pipeline import load_dataset

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
CSV_PATH    = os.path.join(BASE_DIR, "data", "resume_data_for_ranking.csv")
CACHE_DIR   = os.path.join(BASE_DIR, "cache")
OUTPUT_DIR  = os.path.join(BASE_DIR, "models", "finetuned-resume-matcher")
BASE_MODEL  = "all-MiniLM-L6-v2"

TRAIN_RATIO = 0.85
NUM_EPOCHS  = 2
BATCH_SIZE  = 16
WARMUP_FRAC = 0.1
DEFAULT_MAX = 10_000   # cap training pairs so it runs reasonably fast on CPU


# ---------------------------------------------------------------------------
def parse_args():
    p = argparse.ArgumentParser(description="Fine-tune SBERT for resume matching")
    p.add_argument("--max", type=int, default=DEFAULT_MAX,
                   help=f"Max training pairs to use (default {DEFAULT_MAX})")
    p.add_argument("--epochs", type=int, default=NUM_EPOCHS,
                   help=f"Number of training epochs (default {NUM_EPOCHS})")
    p.add_argument("--batch",  type=int, default=BATCH_SIZE,
                   help=f"Batch size (default {BATCH_SIZE})")
    return p.parse_args()


# ---------------------------------------------------------------------------
def build_training_pairs(df, model, max_pairs):
    """Build (resume_text, job_text, weak_label) triples.

    Strategy
    --------
    1. For each resume, pick 1 positive job (same row — they came from the
       same posting so they're naturally related) and 1 negative job sampled
       randomly from a different row.
    2. Additionally, compute the base-model cosine similarity for every
       same-row pair to derive continuous regression targets between 0 and 1.

    This gives CosineSimilarityLoss a mix of real positives (label ≈ 1) and
    clear negatives (label ≈ 0), with some nuanced middle-ground pairs from
    the model's own predictions.
    """
    print("Computing weak-supervision similarity scores (base model)…")
    resume_texts = df["resume_text"].tolist()
    job_texts    = df["job_text"].tolist()

    # Only encode a manageable subset so this step is fast
    subset_size = min(len(df), max_pairs)
    idx = random.sample(range(len(df)), subset_size)
    r_subset = [resume_texts[i] for i in idx]
    j_subset = [job_texts[i]    for i in idx]

    r_embs = model.encode(r_subset, batch_size=64, normalize_embeddings=True, show_progress_bar=True)
    j_embs = model.encode(j_subset, batch_size=64, normalize_embeddings=True, show_progress_bar=True)

    # Same-row similarities (positives, typically 0.4-0.95)
    pos_scores = np.clip((r_embs * j_embs).sum(axis=1), 0.0, 1.0)

    examples = []
    for i, (r, j, score) in enumerate(zip(r_subset, j_subset, pos_scores)):
        # Positive pair with model-derived label
        examples.append(InputExample(texts=[r, j], label=float(score)))

        # Hard negative: pair this resume with a random DIFFERENT job
        neg_idx = random.choice([k for k in range(len(j_subset)) if k != i])
        neg_j = j_subset[neg_idx]
        # Hard negatives get label 0
        examples.append(InputExample(texts=[r, neg_j], label=0.0))

    random.shuffle(examples)
    return examples


# ---------------------------------------------------------------------------
def main():
    args = parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Device : {device}")
    print(f"Model  : {BASE_MODEL}")
    print(f"Output : {OUTPUT_DIR}")
    print(f"Max pairs : {args.max}")
    print()

    # ── Load dataset ──────────────────────────────────────────────────────────
    print("[1/4] Loading dataset…")
    df = load_dataset(CSV_PATH, cache_dir=CACHE_DIR)
    print(f"      {len(df)} rows loaded")

    # ── Load base model ───────────────────────────────────────────────────────
    print("\n[2/4] Loading base model…")
    model = SentenceTransformer(BASE_MODEL, device=device)

    # ── Build training pairs ──────────────────────────────────────────────────
    print("\n[3/4] Building training pairs (weak-supervision)…")
    examples = build_training_pairs(df, model, args.max)
    split    = int(len(examples) * TRAIN_RATIO)
    train_examples = examples[:split]
    eval_examples  = examples[split:]
    print(f"      Train: {len(train_examples)}  |  Eval: {len(eval_examples)}")

    # ── Train ─────────────────────────────────────────────────────────────────
    print(f"\n[4/4] Fine-tuning for {args.epochs} epoch(s)…")
    train_loader = DataLoader(train_examples, shuffle=True, batch_size=args.batch)
    loss_fn      = losses.CosineSimilarityLoss(model)

    eval_sentences1 = [e.texts[0] for e in eval_examples[:300]]
    eval_sentences2 = [e.texts[1] for e in eval_examples[:300]]
    eval_scores     = [e.label     for e in eval_examples[:300]]
    evaluator = EmbeddingSimilarityEvaluator(eval_sentences1, eval_sentences2, eval_scores,
                                             name="resume-job-eval")

    warmup_steps = int(len(train_loader) * args.epochs * WARMUP_FRAC)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    model.fit(
        train_objectives=[(train_loader, loss_fn)],
        evaluator=evaluator,
        epochs=args.epochs,
        warmup_steps=warmup_steps,
        output_path=OUTPUT_DIR,
        save_best_model=True,
        show_progress_bar=True,
    )

    print(f"\n✅  Fine-tuned model saved to: {OUTPUT_DIR}")
    print("   Restart app.py — it will automatically use the fine-tuned model.")


if __name__ == "__main__":
    main()
