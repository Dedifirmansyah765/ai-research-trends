"""Sumber data cadangan: snapshot Kaggle arXiv (JSON per baris), tanpa memakai API arXiv.

Hasilnya berbentuk sama dengan arxiv_fetch.fetch_new (id, title, abstract, categories, created, year, month)
dan melewati filter yang sama: kategori AI, abstrak lebih dari 50 karakter, tanpa duplikat.
Tanggal 'created' diambil dari versi pertama (tanggal unggah pertama), seperti pada penelitian.
"""
import email.utils
import json

import arxiv_fetch as F


def _created(rec):
    versions = rec.get("versions") or []
    raw = versions[0].get("created") if versions else None
    if not raw:
        return None
    try:
        return email.utils.parsedate_to_datetime(raw).replace(tzinfo=None)
    except (TypeError, ValueError):
        return None


def fetch_from_snapshot(path, since, until, log=None):
    recs, n = [], 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            n += 1
            if log and n % 500000 == 0:
                log(f"snapshot: {n:,} baris dibaca, {len(recs):,} artikel AI pada rentang tanggal")
            if not any(c in line for c in F.CATS):      # saring cepat sebelum json.loads
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            cats = (r.get("categories") or "").split()
            if not set(cats) & set(F.CATS):
                continue
            cr = _created(r)
            if cr is None or not (since <= cr <= until):
                continue
            recs.append({"id": r["id"], "title": " ".join((r.get("title") or "").split()),
                         "abstract": " ".join((r.get("abstract") or "").split()), "categories": " ".join(cats),
                         "created": cr.strftime("%Y-%m-%d"), "year": cr.year, "month": cr.month})
    if log:
        log(f"snapshot: selesai, {n:,} baris dibaca")
    return F.clean_records(recs)
