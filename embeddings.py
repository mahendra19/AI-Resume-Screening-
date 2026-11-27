"""
embeddings.py
Loads the Sentence-BERT model and builds/caches embeddings for every
job posting in the dataset.

Auto-detection: if models/finetuned-resume-matcher/ exists (created by
train_finetune.py), the fine-tuned model is preferred over the base model.
"""

import os

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

BASE_DIR         = os.path.dirname(os.path.abspath(__file__))
FINETUNED_PATH   = os.path.join(BASE_DIR, "models", "finetuned-resume-matcher")
BASE_MODEL_NAME  = "all-MiniLM-L6-v2"

_model = None


def _model_name():
    """Return the fine-tuned model path if it exists, else the base model name."""
    if os.path.isdir(FINETUNED_PATH):
        return FINETUNED_PATH
    return BASE_MODEL_NAME


def get_model():
    global _model
    if _model is None:
        device     = "cuda" if torch.cuda.is_available() else "cpu"
        model_path = _model_name()
        label      = "fine-tuned model" if os.path.isdir(model_path) else f"base model ({model_path})"
        print(f"Loading Sentence-BERT {label} on {device} …")
        _model = SentenceTransformer(model_path, device=device)
    return _model


def build_job_embeddings(job_texts, fingerprint, cache_dir="cache"):
    os.makedirs(cache_dir, exist_ok=True)
    # Include a tag in the filename so switching models invalidates the cache
    model_tag  = "ft" if os.path.isdir(_model_name()) else "base"
    cache_path = os.path.join(cache_dir, f"job_embeddings_{fingerprint}_{model_tag}.npy")

    if os.path.exists(cache_path):
        return np.load(cache_path)

    model = get_model()
    print(f"Encoding {len(job_texts)} job postings (first run only, then cached)…")
    job_embeddings = model.encode(
        job_texts,
        batch_size=64,
        show_progress_bar=True,
        normalize_embeddings=True,
    )
    np.save(cache_path, job_embeddings)
    return job_embeddings


def embed_text(text):
    model = get_model()
    return model.encode([text], normalize_embeddings=True)[0]
