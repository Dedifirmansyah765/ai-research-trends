"""Menulis contoh artikel ke Firebase: HANYA node /public/topic_examples (cadangan dulu). Node lain tidak disentuh.

  python publish_topic_examples.py --file topic_examples.json --backup-dir "FOLDER_CADANGAN"
Perlu FIREBASE_SERVICE_ACCOUNT dan FIREBASE_DATABASE_URL.
"""
import argparse
import datetime as dt
import json
import os
import re

ID_RE = re.compile(r"^\d{4}\.\d{4,5}$")
KEY_RE = re.compile(r"^[te]\d+$")


def validate_examples(data, max_per_topic=5):
    problems = []
    if not data:
        return ["data kosong"]
    for k, lst in data.items():
        if not KEY_RE.match(k):
            problems.append(f"kunci tidak valid: {k}")
        if not isinstance(lst, list) or not 1 <= len(lst) <= max_per_topic:
            problems.append(f"jumlah contoh tidak valid untuk {k}")
            continue
        for e in lst:
            if not ID_RE.match(str(e.get("id", ""))):
                problems.append(f"ID arXiv tidak valid pada {k}: {e.get('id')}")
            if not str(e.get("title", "")).strip():
                problems.append(f"judul kosong pada {k}")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--backup-dir", default="backups")
    a = ap.parse_args()
    data = json.load(open(a.file, encoding="utf-8"))
    problems = validate_examples(data)
    if problems:
        raise SystemExit("Dibatalkan, data tidak valid:\n  " + "\n  ".join(problems[:10]))
    import firebase_admin
    from firebase_admin import credentials, db
    firebase_admin.initialize_app(credentials.Certificate(os.environ["FIREBASE_SERVICE_ACCOUNT"]),
                                  {"databaseURL": os.environ["FIREBASE_DATABASE_URL"]})
    os.makedirs(a.backup_dir, exist_ok=True)
    bk = os.path.join(a.backup_dir, f"topic_examples_before_{dt.datetime.now():%Y%m%d_%H%M%S}.json")
    json.dump(db.reference("/public/topic_examples").get(), open(bk, "w", encoding="utf-8"), ensure_ascii=False)
    db.reference("/public/topic_examples").set(data)
    print(f"Ditulis: {len(data)} topik ke /public/topic_examples (cadangan {bk})")


if __name__ == "__main__":
    main()
