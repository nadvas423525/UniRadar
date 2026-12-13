"""Check the deployed Pages content, allowing for CDN propagation."""

import hashlib
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

import requests


def verify(base, root):
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        data = path.read_bytes()
        name = path.relative_to(root).as_posix()
        url = urljoin(base.rstrip("/") + "/", name if name != "index.html" else "./")
        result = requests.get(
            url, params={"rev": hashlib.sha256(data).hexdigest()[:16]}, timeout=15
        )
        result.raise_for_status()
        if result.content != data:
            raise ValueError(f"На Pages отличается {name}")
        print(name, result.status_code, len(data))


if __name__ == "__main__":
    for attempt in range(6):
        try:
            verify(sys.argv[1], Path("dist"))
            break
        except (ValueError, requests.RequestException) as exc:
            if attempt == 5:
                raise
            print(exc)
            time.sleep(15)
