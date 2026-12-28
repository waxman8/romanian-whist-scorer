"""Run with: python -m app"""

from __future__ import annotations

import uvicorn

from app.config import LOOPBACK_HOSTS, settings, tv_url


def main() -> None:
    scorer_host = "127.0.0.1" if settings.host == "0.0.0.0" else settings.host
    print(f"\n  Romanian Whist scorer → http://{scorer_host}:{settings.port}")
    if settings.host in LOOPBACK_HOSTS:
        print("  TV display            → off (start with WHIST_HOST=0.0.0.0 to allow other devices)\n")
    else:
        print(f"  TV display            → {tv_url() or 'no network connection found'}\n")
    uvicorn.run("app.main:create_app", factory=True, host=settings.host, port=settings.port, reload=False)


if __name__ == "__main__":
    main()
