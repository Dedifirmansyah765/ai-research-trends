"""Pengambilan artikel baru dari arXiv API (Atom).

Aturan resmi arXiv: satu permintaan per 3 detik pada satu koneksi, maksimal 2.000 hasil per
permintaan, maksimal 30.000 hasil per query, filter submittedDate memakai GMT (ketelitian menit).
Modul ini tidak melakukan apa pun saat diimpor; jaringan hanya dipakai lewat make_http_get().
"""
import datetime as dt
import os
import re
import time
import xml.etree.ElementTree as ET

CATS = ("cs.AI", "cs.LG", "cs.CL", "cs.CV", "stat.ML")
API = "https://export.arxiv.org/api/query"
NS = {"atom": "http://www.w3.org/2005/Atom", "os": "http://a9.com/-/spec/opensearch/1.1/"}
PAGE, CAP, MIN_ABSTRACT = 1000, 30000, 50   # halaman 1000 (batas resmi 2000) agar tiap permintaan lebih ringan


class ArxivError(RuntimeError):
    pass


class WindowTooLarge(ArxivError):
    pass


class RateLimiter:
    """Menjaga jeda minimal antar permintaan (default 3 detik)."""

    def __init__(self, interval=3.0, sleep=time.sleep, clock=time.monotonic):
        self.interval, self.sleep, self.clock, self.last = interval, sleep, clock, None

    def wait(self):
        if self.last is not None:
            gap = self.interval - (self.clock() - self.last)
            if gap > 0:
                self.sleep(gap)
        self.last = self.clock()


def make_http_get(session=None, retries=8, sleep=time.sleep, log=None):
    """Fungsi get(params)->teks XML dengan timeout, exponential backoff, dan penghormatan header Retry-After."""
    import requests
    s = session or requests.Session()
    s.headers.update({"User-Agent": "ai-research-trends/0.1 (student research project)"})

    def get(params):
        err = None
        for i in range(retries):
            wait = min(300, 10 * 2 ** i)
            try:
                r = s.get(API, params=params, timeout=60)
                if r.status_code == 200:
                    return r.text
                err = f"HTTP {r.status_code}"
                if r.status_code == 403:
                    raise ArxivError("HTTP 403: akses ditolak arXiv (bukan pembatasan sementara 429). Jangan diulang terus-menerus. "
                                     "Cek alamat API di browser; jika muncul halaman Access Denied, tunggu atau hubungi dukungan arXiv "
                                     "dengan menyebut alamat IP Anda. Alternatif tanpa API: jalankan dengan --snapshot dan berkas snapshot Kaggle.")
                if r.status_code not in (429, 500, 502, 503, 504):
                    raise ArxivError(err)
                ra = (getattr(r, "headers", None) or {}).get("Retry-After", "")
                if str(ra).replace(".", "", 1).isdigit():
                    wait = min(600, max(wait, float(ra)))
            except (requests.ConnectionError, requests.Timeout) as ex:
                err = repr(ex)
            if log and i < retries - 1:
                log(f"arXiv menjawab {err}; menunggu {wait:.0f} detik lalu mencoba lagi ({i + 1}/{retries})")
            sleep(wait)
        raise ArxivError(f"gagal setelah {retries} percobaan: {err}")
    return get


def build_query(start, end):
    cats = " OR ".join(f"cat:{c}" for c in CATS)
    f = "%Y%m%d%H%M"
    return f"({cats}) AND submittedDate:[{start.strftime(f)} TO {end.strftime(f)}]"


def parse_feed(xml_text):
    root = ET.fromstring(xml_text)
    total = int(root.findtext("os:totalResults", "0", NS))
    out = []
    for e in root.findall("atom:entry", NS):
        eid = (e.findtext("atom:id", "", NS) or "").strip()
        if "/api/errors" in eid:
            raise ArxivError((e.findtext("atom:summary", "", NS) or "galat arXiv").strip())
        pub = (e.findtext("atom:published", "", NS) or "").strip()
        out.append({
            "id": re.sub(r"v\d+$", "", eid.split("/abs/")[-1]),
            "title": " ".join((e.findtext("atom:title", "", NS) or "").split()),
            "abstract": " ".join((e.findtext("atom:summary", "", NS) or "").split()),
            "categories": " ".join(c.get("term", "") for c in e.findall("atom:category", NS)),
            "created": pub[:10], "year": int(pub[:4]), "month": int(pub[5:7]),
        })
    return total, out


def clean_records(recs):
    """Filter yang sama dengan penelitian: kategori AI, abstrak lebih dari 50 karakter, tanpa duplikat."""
    seen, out = set(), []
    for r in recs:
        if r["id"] in seen or not set(r["categories"].split()) & set(CATS) or len(r["abstract"]) <= MIN_ABSTRACT:
            continue
        seen.add(r["id"])
        out.append(r)
    return out


def iter_windows(start, end, days=7):
    a = start
    while a < end:
        b = min(a + dt.timedelta(days=days), end)
        yield a, b
        a = b


def fetch_window(start, end, get, limiter, page=PAGE, cache_dir=None):
    """Jika cache_dir diberi, setiap halaman yang berhasil disimpan; run ulang memakainya dan tidak mengunduh lagi."""
    q, res, offset = build_query(start, end), [], 0
    while True:
        cf = None
        if cache_dir:
            os.makedirs(cache_dir, exist_ok=True)
            cf = os.path.join(cache_dir, f"{start:%Y%m%d%H%M}_{end:%Y%m%d%H%M}_{offset}_{page}.xml")
        if cf and os.path.exists(cf):
            with open(cf, encoding="utf-8") as fh:
                total, recs = parse_feed(fh.read())
        else:
            limiter.wait()
            text = get({"search_query": q, "start": offset, "max_results": page,
                        "sortBy": "submittedDate", "sortOrder": "ascending"})
            total, recs = parse_feed(text)
            if cf:
                with open(cf, "w", encoding="utf-8") as fh:
                    fh.write(text)
        if total > CAP:
            raise WindowTooLarge(f"{total} hasil melebihi batas {CAP}; perkecil jendela waktu")
        res += recs
        offset += page
        if offset >= total or not recs:
            break
    if len(res) != total:
        raise ArxivError(f"hasil tidak lengkap: diterima {len(res)} dari {total}")
    return res


def fetch_new(since, until, get, limiter, window_days=7, known_ids=(), page=PAGE, cache_dir=None):
    """Semua artikel AI baru antara since dan until (GMT), tanpa id yang sudah ada."""
    allrecs = []
    for a, b in iter_windows(since, until, window_days):
        allrecs += fetch_window(a, b, get, limiter, page, cache_dir)
    known = set(known_ids)
    return [r for r in clean_records(allrecs) if r["id"] not in known]


def watermark(db_path, overlap_days=3):
    """Tanggal unggah terakhir di papers_new dikurangi overlap, agar tidak ada artikel terlewat."""
    import pathlib
    import sqlite3
    con = sqlite3.connect(pathlib.Path(db_path).as_uri() + "?mode=ro", uri=True)
    last = con.execute("SELECT MAX(created) FROM papers_new").fetchone()[0]
    con.close()
    if not last:
        raise ArxivError("papers_new kosong; tidak ada watermark")
    return dt.datetime.strptime(last, "%Y-%m-%d") - dt.timedelta(days=overlap_days)
