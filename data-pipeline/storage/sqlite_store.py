"""Penyimpanan SQLite untuk pembaruan bulanan: cadangan, skema, dan penambahan data atomik.

Skema mengikuti arxiv_new.db milik penelitian:
  papers_new(id PK, title, abstract, categories, created, year, month)
  paper_topics_new(id, topic, strength)      -- hasil tahap 1 (221 topik, -1 = noise)
  paper_topics_emerging(id, etopic)          -- hasil tahap 2, hanya untuk artikel noise tahap 1
"""
import datetime as dt
import os
import pathlib
import sqlite3

SCHEMA = [
    "CREATE TABLE IF NOT EXISTS papers_new(id TEXT PRIMARY KEY, title TEXT, abstract TEXT, categories TEXT, created TEXT, year INT, month INT)",
    "CREATE TABLE IF NOT EXISTS paper_topics_new(id TEXT, topic INTEGER, strength REAL)",
    "CREATE TABLE IF NOT EXISTS paper_topics_emerging(id TEXT, etopic INTEGER)",
]
CHUNK = 900


def backup_db(db_path, backup_dir):
    """Salin database dengan API backup SQLite, lalu periksa integritas salinan."""
    os.makedirs(backup_dir, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(backup_dir, f"{pathlib.Path(db_path).stem}_{stamp}.db")
    src = sqlite3.connect(pathlib.Path(db_path).as_uri() + "?mode=ro", uri=True)
    dst = sqlite3.connect(dest)
    try:
        src.backup(dst)
        if dst.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("cadangan gagal pemeriksaan integritas: " + dest)
    finally:
        src.close()
        dst.close()
    return dest


def existing_ids(db_path, ids):
    """Subset ids yang sudah ada di papers_new (hanya membaca)."""
    con = sqlite3.connect(pathlib.Path(db_path).as_uri() + "?mode=ro", uri=True)
    try:
        found = set()
        ids = list(ids)
        for s in range(0, len(ids), CHUNK):
            part = ids[s:s + CHUNK]
            q = f"SELECT id FROM papers_new WHERE id IN ({','.join('?' * len(part))})"
            found.update(r[0] for r in con.execute(q, part))
        return found
    finally:
        con.close()


def append_batch(db_path, records, topic, strength, noise_idx, etopic):
    """Tambahkan artikel baru beserta topiknya dalam SATU transaksi. Idempoten.

    records   : list dict (id, title, abstract, categories, created, year, month)
    topic     : topik tahap 1 per artikel; strength: kekuatan keanggotaan
    noise_idx : indeks artikel yang noise di tahap 1; etopic: topik tahap 2 untuk indeks tsb
    Mengembalikan jumlah artikel yang benar-benar ditambahkan.
    """
    n = len(records)
    if not (len(topic) == len(strength) == n) or len(noise_idx) != len(etopic):
        raise ValueError("panjang records/topic/strength atau noise_idx/etopic tidak konsisten")
    con = sqlite3.connect(db_path, isolation_level=None)
    try:
        con.execute("BEGIN IMMEDIATE")
        for ddl in SCHEMA:
            con.execute(ddl)
        before = con.execute("SELECT COUNT(*) FROM papers_new").fetchone()[0]
        have = set()
        ids = [r["id"] for r in records]
        for s in range(0, n, CHUNK):
            part = ids[s:s + CHUNK]
            have.update(x[0] for x in con.execute(f"SELECT id FROM papers_new WHERE id IN ({','.join('?' * len(part))})", part))
        keep = [i for i in range(n) if ids[i] not in have]
        for i in keep:
            r = records[i]
            con.execute("INSERT INTO papers_new VALUES (?,?,?,?,?,?,?)",
                        (r["id"], r["title"], r["abstract"], r["categories"], r["created"], r["year"], r["month"]))
            con.execute("INSERT INTO paper_topics_new VALUES (?,?,?)", (r["id"], int(topic[i]), float(strength[i])))
        kept = set(keep)
        for j, idx in enumerate(noise_idx):
            if int(idx) in kept:
                con.execute("INSERT INTO paper_topics_emerging VALUES (?,?)", (ids[int(idx)], int(etopic[j])))
        after = con.execute("SELECT COUNT(*) FROM papers_new").fetchone()[0]
        if after - before != len(keep):
            raise RuntimeError("jumlah baris papers_new tidak sesuai harapan; transaksi dibatalkan")
        con.execute("COMMIT")
        return len(keep)
    except BaseException:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()
