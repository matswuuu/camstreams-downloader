import time
from concurrent.futures import ThreadPoolExecutor

import re
import requests
from bs4 import BeautifulSoup


def kt_decode_video_url(video_url, license_code=None, rnd=None):
    if not video_url or not isinstance(video_url, str):
        return video_url

    if not video_url.startswith("function"):
        return video_url

    resolved = video_url
    raw = resolved[9:]
    slash_pos = raw.find("/")

    seed = int(raw[:slash_pos]) if slash_pos > 0 and raw[:slash_pos].isdigit() else 0
    tail = raw[slash_pos:] if slash_pos > 0 else raw

    digit_sum = 0
    for ch in raw:
        digit_sum += int(ch) if ch.isdigit() else 0

    token = 0
    for c in range(12):
        token += (seed + c * digit_sum) // 6

    resolved = f"function/{token}{tail}"

    source = resolved[9:].split("/")

    if (int(source[0]) if source[0].isdigit() else 0) > 0 and len(source) > 6 and source[
        6]:
        code = (
            license_code
            if isinstance(license_code, str) and len(license_code) == 16
            else "$573294618913991"
        )

        f = ""
        for i in range(1, len(code)):
            f += code[i] if code[i].isdigit() and int(code[i]) != 0 else "1"

        half = len(f) // 2
        a = int(f[: half + 1]) if f[: half + 1].isdigit() else 0
        b = int(f[half:]) if f[half:].isdigit() else 0

        d1 = abs(b - a)
        d2 = abs(a - b)
        f = str((d1 + d2) * 2)

        limit = int("16px".replace("px", "")) // 2 + 2
        index = ""

        for g in range(half + 1):
            for h in range(1, 5):
                code_digit = int(code[g + h]) if code[g + h].isdigit() else 0
                f_digit = int(f[g]) if g < len(f) and f[g].isdigit() else 0
                n = code_digit + f_digit
                if n >= limit:
                    n -= limit
                index += str(n)

        head = source[6][:32]
        transformed = head

        for k in range(len(transformed) - 1, -1, -1):
            swap = k
            for m in range(k, len(index)):
                if index[m].isdigit():
                    swap += int(index[m])

            while swap >= len(transformed):
                swap -= len(transformed)

            transformed_list = list(transformed)
            transformed_list[k], transformed_list[swap] = (
                transformed_list[swap],
                transformed_list[k],
            )
            transformed = "".join(transformed_list)

        source[6] = source[6].replace(head, transformed, 1)
        source.pop(0)
        resolved = "/".join(source)

    rnd_value = int(time.time() * 1000) if rnd is None else rnd

    if "?" in resolved:
        resolved += f"&rnd={rnd_value}"
    else:
        resolved += f"?rnd={rnd_value}"

    return resolved


def get_page_urls(text: str, count: int) -> list[str]:
    urls = []
    for i in range(count):
        response = requests.get(
            f"https://camstreams.tv/search/{text}/?mode=async&function=get_block&block_id=list_videos_videos_list_search_result&q={text}&category_ids=&sort_by=&from_videos={i}&from_albums={i}&_=1771170760486")
        soup = BeautifulSoup(response.text, "html.parser")

        for url in soup.find_all('a'):
            href = url.get('href')
            if href is None or "videos" not in href:
                continue

            urls.append(href)

    return list(set(urls))


def get_videos_urls(page_urls: list[str]) -> list[str]:
    video_urls = []
    for url in page_urls:
        response = requests.get(url)
        soup = BeautifulSoup(response.text, "html.parser")

        match = re.search(r"video_url:\s*'([^']+)'", soup.prettify())
        if match:
            raw_url = match.group(1)
            source_url = kt_decode_video_url(raw_url)

            head_response = requests.head(source_url, timeout=5, allow_redirects=True)
            if head_response.status_code == 200:
                video_urls.append(source_url)
                print(f"Discovered source video url {source_url} for {url}")
            else:
                print(f"Error getting video url for {url}. Response code: {head_response.status_code}")
        else:
            print(f"Video url not found for {url}")

    return video_urls


def download(url: str, dest: str):
    try:
        print(f"Processing {url}")
        with requests.get(url, stream=True) as r:
            r.raise_for_status()

            print(f"Starting downloading {url}")
            with open(dest, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
        print(f"Successfully downloaded to {dest} from {url}")
    except requests.exceptions.RequestException as e:
        print(f"Error downloading {url}: {e}")


def download_all(urls: list[str],
                 dest_dir: str,
                 max_threads: int):
    with ThreadPoolExecutor(max_workers=max_threads) as executor:
        for index, url in enumerate(urls):
            dest = f"{dest_dir}/{index}.mp4"
            executor.submit(download, url, dest)


if __name__ == "__main__":
    text = "Yaorenneko"
    count = 1
    dest = "/home/matswuuu/PycharmProjects/camstream-downloader/downloads"
    max_threads = 10

    page_urls = get_page_urls(text, count)
    video_urls = get_videos_urls(page_urls)
    download_all(video_urls, dest, max_threads)
