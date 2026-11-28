"""Deret bulanan per topik dari SQLite, dengan pemeriksaan terhadap data penelitian yang sudah ada.

Aturan sama dengan 23_series_validation.py:
  - Baris 1992-2022 pada deret_bulanan_1992_2026.csv TIDAK diubah (berasal dari paper_topics_old_pred).
  - Bulan 2023-01 ke atas dihitung dari paper_topics_new JOIN papers_new.
  - Hanya bulan yang sudah lengkap yang dihitung: bulan dari artikel terbaru dianggap belum lengkap.
  - TOTAL = jumlah semua kolom topik (termasuk kolom noise '-1').
"""
import pathlib
import sqlite3

import pandas as pd

START = "2023-01-01"


def _ro(db_path):
    return sqlite3.connect(pathlib.Path(db_path).as_uri() + "?mode=ro", uri=True)


def last_complete_month(db_path):
    con = _ro(db_path)
    try:
        last = con.execute("SELECT MAX(created) FROM papers_new").fetchone()[0]
    finally:
        con.close()
    if not last:
        raise ValueError("papers_new kosong")
    return pd.Timestamp(last).replace(day=1) - pd.DateOffset(months=1)


def _pivot(raw, col, through, total):
    idx = pd.date_range(START, through, freq="MS")
    if raw.empty:
        return pd.DataFrame(0.0, index=idx, columns=["TOTAL"] if total else [])
    raw = raw.copy()
    raw["ds"] = pd.to_datetime(dict(year=raw.year, month=raw.month, day=1))
    piv = raw.pivot_table(index="ds", columns=col, values="n", aggfunc="sum").reindex(idx).fillna(0.0)
    piv.columns = [str(int(c)) for c in piv.columns]
    if total:
        piv["TOTAL"] = piv.sum(axis=1)
    return piv


def build_topic_series(db_path, through):
    """Model pertama (221 topik + noise), bulan 2023-01 .. through."""
    con = _ro(db_path)
    try:
        q = ("SELECT t.topic AS topic, p.year AS year, p.month AS month, COUNT(*) AS n "
             "FROM paper_topics_new t JOIN papers_new p ON t.id = p.id "
             "WHERE p.year * 12 + p.month <= ? GROUP BY t.topic, p.year, p.month")
        raw = pd.read_sql(q, con, params=(through.year * 12 + through.month,))
    finally:
        con.close()
    return _pivot(raw, "topic", through, total=True)


def build_emerging_series(db_path, through):
    """Model topik baru (175 topik), bulan 2023-01 .. through; artikel yang tetap noise tidak dihitung."""
    con = _ro(db_path)
    try:
        q = ("SELECT t.etopic AS etopic, p.year AS year, p.month AS month, COUNT(*) AS n "
             "FROM paper_topics_emerging t JOIN papers_new p ON t.id = p.id "
             "WHERE t.etopic <> -1 AND p.year * 12 + p.month <= ? GROUP BY t.etopic, p.year, p.month")
        raw = pd.read_sql(q, con, params=(through.year * 12 + through.month,))
    finally:
        con.close()
    return _pivot(raw, "etopic", through, total=False)


def verify_against_csv(existing, rebuilt):
    """Bandingkan bulan yang tumpang tindih. Kembalikan (daftar contoh selisih, jumlah selisih)."""
    months = existing.index.intersection(rebuilt.index)
    cols = sorted(set(existing.columns) | set(rebuilt.columns))
    a = existing.reindex(index=months, columns=cols).fillna(0.0)
    b = rebuilt.reindex(index=months, columns=cols).fillna(0.0)
    diff = (a - b).abs().stack()
    diff = diff[diff > 0]
    sample = [(str(i[0])[:7], i[1], float(a.loc[i]), float(b.loc[i])) for i in diff.index[:20]]
    return sample, int(len(diff))


def extend_series(existing, rebuilt):
    """Gabungkan: baris sebelum 2023 dari CSV lama, 2023 ke atas dari hasil hitung ulang."""
    unknown = set(rebuilt.columns) - set(existing.columns)
    if unknown:
        raise ValueError(f"topik tidak dikenal pada deret baru: {sorted(unknown)}")
    keep = existing[existing.index < rebuilt.index.min()] if len(rebuilt) else existing
    new = rebuilt.reindex(columns=list(existing.columns)).fillna(0.0)
    out = pd.concat([keep, new])
    out["TOTAL"] = out.drop(columns="TOTAL").sum(axis=1)
    return out
