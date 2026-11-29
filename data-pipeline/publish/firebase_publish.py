"""Penerbitan ke Firebase: cadangan public/ lalu SATU permintaan multi-path (atomik). Hanya Admin SDK, hanya dari komputer sendiri."""
import datetime as dt
import json
import os

CHILDREN = ("metadata", "yearly_stats", "topic_index", "topic_details", "category_stats")


def _init():
    import firebase_admin
    from firebase_admin import credentials
    if not firebase_admin._apps:
        firebase_admin.initialize_app(credentials.Certificate(os.environ["FIREBASE_SERVICE_ACCOUNT"]),
                                      {"databaseURL": os.environ["FIREBASE_DATABASE_URL"]})


def read_live():
    _init()
    from firebase_admin import db
    return {"metadata": db.reference("/public/metadata").get() or {},
            "topic_index": db.reference("/public/topic_index").get() or {}}


def publish(update, backup_dir):
    """Cadangkan public/ lalu tulis lima anak node sekaligus. public/forecasts tidak disentuh."""
    _init()
    from firebase_admin import db
    os.makedirs(backup_dir, exist_ok=True)
    path = os.path.join(backup_dir, f"public_before_{dt.datetime.now():%Y%m%d_%H%M%S}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(db.reference("/public").get(), f, ensure_ascii=False)
    db.reference("/public").update({k: update[k] for k in CHILDREN})
    return path
