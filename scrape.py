#!/usr/bin/env python3
"""
Hello Kitty comic scraper
=========================
Gets the newest Hello Kitty comics (info + cover pictures) from the
Comic Vine database and saves them INSIDE index.html.

How to run (in Terminal, inside the project folder):
    python3 scrape.py          -> uses the number already saved in index.html
    python3 scrape.py 100      -> get / show the 100 newest comics

The memory:
    Everything that is scraped is saved in index.html (between the
    COMIC-DATA-START and COMIC-DATA-END lines). Cover pictures go into the
    "covers" folder. When you run the script again, comics that are already
    saved are NOT downloaded again - only new ones are.
"""

import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

# ============ SETTINGS ============
# Your free Comic Vine API key: https://comicvine.gamespot.com/api/
# Put it in a file called api_key.txt next to this script.
# (api_key.txt is in .gitignore, so it never goes to GitHub.)
KEY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "api_key.txt")
if os.path.exists(KEY_FILE):
    API_KEY = open(KEY_FILE).read().strip()
else:
    API_KEY = os.environ.get("COMICVINE_API_KEY", "echo "YOUR_KEY_HERE" > api_key.txt")

# Series names to look for. Add more friends here, e.g. "Kuromi", "My Melody"
SEARCH_NAMES = ["Hello Kitty"]
# ==================================

HERE = os.path.dirname(os.path.abspath(__file__))
HTML_FILE = os.path.join(HERE, "index.html")
COVERS_DIR = os.path.join(HERE, "covers")
BASE_URL = "https://comicvine.gamespot.com/api"
HEADERS = {"User-Agent": "HelloKittyComicsSchoolProject/1.0"}

START = "<!-- COMIC-DATA-START -->"
END = "<!-- COMIC-DATA-END -->"
BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
JSON_RE = re.compile(r"<script[^>]*>(.*?)</script>", re.S)

COLORS = ["#ff8fb8", "#b79cff", "#7fd3ff", "#ff6f8f", "#ffd166",
          "#06d6a0", "#a0c4ff", "#ffadad", "#fdffb6", "#caffbf"]


# ---------- talking to Comic Vine ----------
def api(endpoint, **params):
    """Ask the Comic Vine API for something and return the answer."""
    params.update(api_key=API_KEY, format="json")
    url = BASE_URL + "/" + endpoint + "/?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("status_code") != 1:
        sys.exit("Comic Vine said: " + str(data.get("error")))
    time.sleep(1)  # wait a little so we don't overload the site
    return data


def find_volumes():
    """Find all comic series (Comic Vine calls them 'volumes') by name."""
    volumes = {}
    for name in SEARCH_NAMES:
        offset = 0
        while True:
            data = api("volumes", filter="name:" + name, limit=100, offset=offset,
                       field_list="id,name,publisher")
            for v in data["results"]:
                publisher = (v.get("publisher") or {}).get("name", "")
                volumes[v["id"]] = {"name": v["name"], "publisher": publisher}
            offset += 100
            if offset >= data["number_of_total_results"]:
                break
    return volumes


def find_newest_issues(volume_ids, how_many):
    """Get the newest issues from these series."""
    issues = []
    ids = list(volume_ids)
    for i in range(0, len(ids), 50):          # 50 series per request
        chunk = "|".join(str(x) for x in ids[i:i + 50])
        offset = 0
        while offset < how_many:
            data = api("issues", filter="volume:" + chunk, sort="cover_date:desc",
                       limit=100, offset=offset,
                       field_list="id,name,issue_number,cover_date,store_date,"
                                  "image,volume,site_detail_url,deck,description")
            issues.extend(data["results"])
            offset += 100
            if offset >= data["number_of_total_results"]:
                break
    issues.sort(key=issue_date, reverse=True)
    return issues[:how_many]


def issue_date(issue):
    return issue.get("store_date") or issue.get("cover_date") or ""


def download_cover(issue):
    """Save the cover picture in the covers folder. Returns its path."""
    image = issue.get("image") or {}
    url = image.get("medium_url") or image.get("original_url")
    if not url:
        return ""
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".jpg"
    filename = str(issue["id"]) + ext
    path = os.path.join(COVERS_DIR, filename)
    if not os.path.exists(path):
        request = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(request, timeout=30) as response:
            with open(path, "wb") as f:
                f.write(response.read())
        time.sleep(1)
    return "covers/" + filename


def clean_text(text, max_length=220):
    """Remove HTML tags from a description and make it short."""
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_length:
        text = text[:max_length].rsplit(" ", 1)[0] + "..."
    return text


# ---------- the memory inside index.html ----------
def load_saved():
    page = open(HTML_FILE, encoding="utf-8").read()
    block = BLOCK_RE.search(page)
    if not block:
        sys.exit("Could not find the COMIC-DATA lines in index.html")
    data = json.loads(JSON_RE.search(block.group(0)).group(1))
    return page, data


def save(page, data):
    text = json.dumps(data, indent=2, ensure_ascii=False).replace("</", "<\\/")
    block = (START + '\n  <script id="comic-data" type="application/json">\n'
             + text + "\n  </script>\n  " + END)
    page = BLOCK_RE.sub(lambda m: block, page)
    with open(HTML_FILE, "w", encoding="utf-8") as f:
        f.write(page)


# ---------- main program ----------
def main():
    if API_KEY == "PUT_YOUR_API_KEY_HERE":
        sys.exit("Put your Comic Vine API key in a file called api_key.txt first.\n"
                 "Get a free one here: https://comicvine.gamespot.com/api/")

    page, data = load_saved()
    if len(sys.argv) > 1:
        data["show"] = int(sys.argv[1])
    how_many = data["show"]

    saved = {c["id"]: c for c in data["comics"]}
    print("Already saved:", len(saved), "comics. Want the newest", how_many)

    print("Looking for series...")
    volumes = find_volumes()
    print("Found", len(volumes), "series. Getting the newest issues...")
    newest = find_newest_issues(volumes.keys(), how_many)

    os.makedirs(COVERS_DIR, exist_ok=True)
    new_count = 0
    for issue in newest:
        old = saved.get(issue["id"])
        if old and (not old["image"] or os.path.exists(os.path.join(HERE, old["image"]))):
            continue  # already in memory - skip it

        volume = volumes.get(issue["volume"]["id"], {})
        title = issue["volume"]["name"] + " #" + str(issue.get("issue_number") or "")
        if issue.get("name"):
            title += ": " + issue["name"]

        print("  New:", title)
        saved[issue["id"]] = {
            "id": issue["id"],
            "title": title,
            "date": issue_date(issue),
            "publisher": volume.get("publisher", ""),
            "description": clean_text(issue.get("deck") or issue.get("description")),
            "link": issue.get("site_detail_url", ""),
            "image": download_cover(issue),
            "color": COLORS[issue["id"] % len(COLORS)],
        }
        new_count += 1

    # Keep every comic ever scraped (newest first), so going from
    # 100 back to 10 and then to 100 again does not download anything.
    data["comics"] = sorted(saved.values(), key=lambda c: c["date"], reverse=True)
    save(page, data)
    print("Done!", new_count, "new comics scraped,", len(data["comics"]), "saved in total.")


if __name__ == "__main__":
    main()