"""Menyusun pembaruan node public/ dari deret bulanan, momentum, dan statistik kategori.

Fungsi murni (tanpa jaringan). Label dan kata kunci topik tidak diubah: diambil dari public/topic_index yang ada.
public/forecasts tidak pernah disentuh oleh pembaruan bulanan.
"""
import datetime as dt

import pandas as pd

SPARK_YEARS = 12
TOPIC_FIELDS = ("total", "first_year", "last_year", "momentum", "spark")


def _yearly(df):
    return df.groupby(df.index.year).sum()


def build_update(topic_series, emerging_series, existing_index, momentum, category_years,
                 existing_metadata, through, dataset_version=None, today=None):
    topic_cols = [c for c in topic_series.columns if c not in ("-1", "TOTAL")]
    ty = _yearly(topic_series[topic_cols])
    ey = _yearly(emerging_series) if len(emerging_series.columns) else pd.DataFrame()
    total_by_year = _yearly(topic_series[["TOTAL"]])["TOTAL"]
    noise_by_year = _yearly(topic_series[["-1"]])["-1"]
    last_year = int(through.year)

    yearly_stats = {str(int(y)): {"ai_articles": int(v), "partial": bool(int(y) == last_year and through.month < 12)}
                    for y, v in total_by_year.items()}
    spark_years = list(range(last_year - SPARK_YEARS + 1, last_year + 1))
    mom = momentum["topics"]
    topic_index, topic_details = {}, {}
    for prefix, yearly, source in (("t", ty, "legacy_model"), ("e", ey, "emerging_model")):
        for col in yearly.columns:
            key = f"{prefix}{col}"
            base = existing_index.get(key) or {}
            years = {int(y): int(n) for y, n in yearly[col].items()}
            nz = [y for y, n in years.items() if n > 0]
            m = mom.get(key, {"direction": "unknown"})
            topic_index[key] = {
                "id": key, "source": source, "label": base.get("label", key), "keywords": base.get("keywords", []),
                "total": sum(years.values()), "first_year": min(nz) if nz else None, "last_year": max(nz) if nz else None,
                "momentum": m["direction"], "share_change_pp": m.get("share_change_pp"),
                "spark": [years.get(y, 0) for y in spark_years],
            }
            topic_details[key] = {"yearly": {str(y): n for y, n in years.items() if n > 0}, "momentum": m}

    md = dict(existing_metadata or {})
    md.update({
        "coverage_end": f"{through:%Y-%m}",
        "total_ai_articles": int(total_by_year.sum()),
        "last_updated": (today or dt.date.today()).isoformat(),
        "noise_share_latest_year": round(float(noise_by_year[last_year] / total_by_year[last_year]), 3),
        "momentum_method": momentum.get("method"),
    })
    if dataset_version:
        md["dataset_version"] = dataset_version
    return {"metadata": md, "yearly_stats": yearly_stats, "topic_index": topic_index,
            "topic_details": topic_details, "category_stats": category_years}


def compare_public(update, live):
    """Bandingkan hasil susunan dengan isi Firebase sekarang. Kembalikan daftar (jalur, susunan, live)."""
    diffs = []

    def chk(path, a, b):
        if a != b:
            diffs.append((path, a, b))
    ly = live.get("yearly_stats") or {}
    for y in sorted(set(update["yearly_stats"]) | set(ly)):
        chk(f"yearly_stats/{y}/ai_articles", update["yearly_stats"].get(y, {}).get("ai_articles"), (ly.get(y) or {}).get("ai_articles"))
        if y in update["yearly_stats"]:
            chk(f"yearly_stats/{y}/partial", update["yearly_stats"][y]["partial"], bool((ly.get(y) or {}).get("partial", False)))
    li = live.get("topic_index") or {}
    for key in sorted(set(update["topic_index"]) | set(li)):
        a, b = update["topic_index"].get(key), li.get(key)
        if a is None or b is None:
            chk(f"topic_index/{key}", "ada" if a else None, "ada" if b else None)
            continue
        for f in TOPIC_FIELDS:
            chk(f"topic_index/{key}/{f}", a.get(f), b.get(f))
        sa, sb = a.get("share_change_pp"), b.get("share_change_pp")
        chk(f"topic_index/{key}/share_change_pp", None if sa is None else round(sa, 3), None if sb is None else round(sb, 3))
    lm = live.get("metadata") or {}
    for f in ("total_ai_articles", "coverage_end", "noise_share_latest_year"):
        chk(f"metadata/{f}", update["metadata"].get(f), lm.get(f))
    return diffs
