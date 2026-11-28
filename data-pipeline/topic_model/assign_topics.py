"""Penetapan topik dua tahap untuk artikel baru, mengikuti skrip penelitian (18, 20, 28).

Tahap 1: UMAP + HDBSCAN model pertama -> salah satu dari 221 topik, atau noise (-1).
Tahap 2: hanya artikel noise tahap 1 -> UMAP + HDBSCAN model topik baru -> salah satu dari 175 topik baru, atau -1.
Model TIDAK dilatih ulang. ID topik tetap sama dengan yang sudah ada di Firebase.

Catatan keamanan: file .pkl dimuat dengan pickle. Hanya muat file milik sendiri dari folder penelitian.
"""
import json
import os
import pickle

import numpy as np

EMBED_MODEL = "all-MiniLM-L6-v2"
BATCH = 40000


def embed_abstracts(texts, batch_size=128, model=None, device=None):
    """Embedding dengan parameter yang sama seperti 18_embed_new.py."""
    if model is None:
        import torch
        from sentence_transformers import SentenceTransformer
        device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        model = SentenceTransformer(EMBED_MODEL, device=device)
    return model.encode(list(texts), batch_size=batch_size, show_progress_bar=False, convert_to_numpy=True)


class TopicModels:
    def __init__(self, umap1, hdb1, map1, umap2, hdb2, map2):
        self.umap1, self.hdb1, self.map1 = umap1, hdb1, {int(k): int(v) for k, v in map1.items()}
        self.umap2, self.hdb2, self.map2 = umap2, hdb2, {int(k): int(v) for k, v in map2.items()}

    @classmethod
    def load(cls, folder):
        def pkl(n):
            with open(os.path.join(folder, n), "rb") as f:
                return pickle.load(f)

        def js(n):
            with open(os.path.join(folder, n), encoding="utf-8") as f:
                return json.load(f)
        return cls(pkl("umap_model.pkl"), pkl("hdbscan_model.pkl"), js("cluster_to_topic.json"),
                   pkl("umap_baru.pkl"), pkl("hdbscan_baru.pkl"), js("cluster_to_etopic.json"))


def _default_predict(hdb, red):
    import hdbscan
    return hdbscan.approximate_predict(hdb, red)


def _stage(umap_model, hdb, mapping, emb, predict_fn, batch):
    topics = np.empty(len(emb), dtype=int)
    strength = np.empty(len(emb), dtype=float)
    for s in range(0, len(emb), batch):
        e = min(s + batch, len(emb))
        labels, st = predict_fn(hdb, umap_model.transform(emb[s:e]))
        topics[s:e] = [mapping.get(int(c), -1) if c != -1 else -1 for c in labels]
        strength[s:e] = st
    return topics, strength


def assign_two_stage(emb, models, predict_fn=None, batch=BATCH):
    """Kembalikan (topic, strength, noise_idx, etopic).

    topic[i]  : topik model pertama atau -1
    noise_idx : indeks artikel yang berstatus noise pada tahap 1
    etopic[j] : topik baru untuk artikel noise_idx[j], atau -1 jika tetap noise
    """
    predict_fn = predict_fn or _default_predict
    emb = np.asarray(emb)
    if len(emb) == 0:
        return np.empty(0, int), np.empty(0, float), np.empty(0, int), np.empty(0, int)
    topic, strength = _stage(models.umap1, models.hdb1, models.map1, emb, predict_fn, batch)
    noise_idx = np.flatnonzero(topic == -1)
    if len(noise_idx):
        etopic, _ = _stage(models.umap2, models.hdb2, models.map2, emb[noise_idx], predict_fn, batch)
    else:
        etopic = np.empty(0, dtype=int)
    return topic, strength, noise_idx, etopic


def validate_assignment(topic, etopic, models, noise_range=(0.2, 0.7)):
    """Pastikan ID topik konsisten dengan model yang ada dan proporsi noise masuk akal."""
    known1, known2 = set(models.map1.values()), set(models.map2.values())
    bad1 = set(np.unique(topic[topic != -1]).tolist()) - known1
    bad2 = set(np.unique(etopic[etopic != -1]).tolist()) - known2
    if bad1 or bad2:
        raise ValueError(f"ID topik tidak dikenal: model1={sorted(bad1)} model2={sorted(bad2)}")
    noise = float((topic == -1).mean()) if len(topic) else 0.0
    if len(topic) >= 100 and not noise_range[0] <= noise <= noise_range[1]:
        raise ValueError(f"proporsi noise {noise:.3f} di luar rentang wajar {noise_range}")
    return noise
