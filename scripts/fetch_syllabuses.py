#!/usr/bin/env python3
"""
Fetch the official SEAB H2 Mathematics syllabus PDFs:
  - 9758 (2026 syllabus, and any 2025/2027 variant if listed)
  - MF27 Formulae and Results if linked
Saves them to syllabus/9758_y26_sy.pdf (and any secondary syllabus found).
"""
import re
import ssl
import urllib.request
from pathlib import Path

BASE_DIR = Path("/Users/abc/Desktop/Study & School/H2_Math")
SYLLABUS_DIR = BASE_DIR / "syllabus"
SYLLABUS_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/pdf,*/*;q=0.8",
}

CTX = ssl.create_default_context()


def fetch_bytes(url: str, timeout: int = 25):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as resp:
        return resp.read(), resp.geturl()


def try_download_pdf(urls, dest: Path) -> bool:
    for url in urls:
        try:
            data, final_url = fetch_bytes(url)
            if data[:4] == b"%PDF" and len(data) > 50_000:
                dest.write_bytes(data)
                print(f"OK   {dest.name} ({len(data)/1024:.1f} KB) <- {final_url}")
                return True
            else:
                print(f"SKIP {url} (not PDF, len={len(data)})")
        except Exception as e:
            print(f"MISS {url} ({e})")
    return False


def discover_seab_links(page_url: str, code: str):
    found = []
    try:
        html_bytes, _ = fetch_bytes(page_url)
        html = html_bytes.decode("utf-8", errors="ignore")
        for m in re.finditer(
            r'href=["\']([^"\']*' + re.escape(code) + r'[^"\']*\.pdf[^"\']*)["\']',
            html,
            re.IGNORECASE,
        ):
            href = m.group(1)
            if href.startswith("/"):
                href = "https://www.seab.gov.sg" + href
            if href not in found:
                found.append(href)
    except Exception as e:
        print(f"Page fetch failed {page_url}: {e}")
    return found


def main():
    school_2026 = "https://www.seab.gov.sg/gce-a-level/a-level-syllabuses-examined-for-school-candidates-2026/"
    private_2026 = "https://www.seab.gov.sg/gce-a-level/a-level-syllabuses-examined-for-private-candidates-2026/"

    links_9758 = discover_seab_links(school_2026, "9758") + discover_seab_links(private_2026, "9758")
    links_mf27 = discover_seab_links(school_2026, "MF27")

    print("Discovered 9758 links:", links_9758)
    print("Discovered MF27 links:", links_mf27)

    ok_9758 = try_download_pdf(links_9758, SYLLABUS_DIR / "9758_y26_sy.pdf")
    ok_mf27 = try_download_pdf(links_mf27, SYLLABUS_DIR / "MF27.pdf") if links_mf27 else False
    print(f"\nSummary: 9758={ok_9758}, MF27={ok_mf27}")


if __name__ == "__main__":
    main()
