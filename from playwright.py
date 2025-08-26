from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import re
import json
import time

# Base URL of the season page
SEASON_URL = "https://hianime.sx/watch/dan-da-dan-season-2-19793"

def scrape_season(season_url, delay=2):
    episodes_data = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(season_url)
        print("--- PAGE HTML START ---")
        print(page.content())
        print("--- PAGE HTML END ---")
        page.wait_for_selector(".episode-list", timeout=60000)  # Adjust selector based on site

        # Get all episode links
        content = page.content()
        soup = BeautifulSoup(content, "html.parser")
        ep_links = [a["href"] for a in soup.select(".episode-list a") if a.get("href")]

        for idx, ep_url in enumerate(ep_links, 1):
            print(f"Scraping Episode {idx}/{len(ep_links)}: {ep_url}")
            ep_data = scrape_episode(ep_url, browser)
            episodes_data.append(ep_data)
            time.sleep(delay)  # avoid hitting server too fast

        browser.close()

    # Save to JSON
    with open("season_data.json", "w", encoding="utf-8") as f:
        json.dump(episodes_data, f, ensure_ascii=False, indent=4)

    print(f"Saved {len(episodes_data)} episodes to season_data.json")
    return episodes_data


def scrape_episode(url, browser):
    page = browser.new_page()
    page.goto(url)
    page.wait_for_selector("video, #player")  # adjust selector if needed
    content = page.content()
    page.close()

    soup = BeautifulSoup(content, "html.parser")

    # Title
    title_tag = soup.select_one("h1, .anime-title")
    title = title_tag.text.strip() if title_tag else "Unknown Title"

    # Episode number
    ep_number_tag = soup.select_one(".ep-number, .episode-number")
    episode_number = ep_number_tag.text.strip() if ep_number_tag else "Unknown Episode"

    # Thumbnail
    thumbnail_tag = soup.select_one("img.thumbnail, .anime-poster img")
    thumbnail_url = thumbnail_tag["src"] if thumbnail_tag else "No Thumbnail"

    # Video URL
    video_url = None
    video_tag = soup.find("video")
    if video_tag and video_tag.get("src"):
        video_url = video_tag["src"]
    else:
        # Inline JS fallback
        scripts = soup.find_all("script")
        for script in scripts:
            match = re.search(r'file:\s*"(https?://.*?\.m3u8)"', script.text)
            if match:
                video_url = match.group(1)
                break

    return {
        "title": title,
        "episode_number": episode_number,
        "thumbnail_url": thumbnail_url,
        "video_url": video_url,
        "page_url": url
    }


if __name__ == "__main__":
    scrape_season(SEASON_URL)
