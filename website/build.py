"""Render a static site from the public, versioned GitHub release."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
from urllib.error import HTTPError
from urllib.request import urlopen
from uuid import UUID

ROOT = Path(__file__).resolve().parent
REPO = "xmm/RDisk-distribution"
VERSION = "0.9.0"
TAG = f"v{VERSION}"
DMG = f"RDisk-{VERSION}-arm64.dmg"
SIZE = 3968545
SHA = "d71b7a443285220f825f7444923bb2d3cf81cdfce73e1f32eee8c8dd961b8044"
LICENSES = (f"RDisk-{VERSION}.txt", "GRDB.swift-7.12.1.txt")
BASE = f"https://github.com/{REPO}/releases"


def public_release():
    try:
        with urlopen(f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}", timeout=20) as res:
            return json.load(res)
    except HTTPError as error:
        if error.code == 404 and os.getenv("GITHUB_EVENT_NAME") != "release":
            return None
        raise


def replace_section(html, key, value):
    pattern = f"<!-- {key} -->.*?<!-- /{key} -->"
    result, count = re.subn(pattern, value, html, flags=re.S)
    if count != 1:
        raise ValueError(key)
    return result


def render(release, tracker):
    html = (ROOT / "index.html").read_text()
    if tracker:
        script = (f'<script defer src="https://cloud.umami.is/script.js" data-website-id="{UUID(tracker)}" '
                  'data-domains="rdisk.xmmdev.app"></script>')
        html = html.replace("<!-- analytics -->", script).replace(
            "<!-- privacy -->", "Umami Cloud учитывает просмотры страницы и нажатия «Скачать». ")
    shots = ["files.png", "folders.png", "finder.png"]
    if all((ROOT / "assets" / file).is_file() for file in shots):
        html = html.replace('src="assets/folder.svg" width="600" height="500" alt=""',
                            'src="assets/files.png" alt="Файлы на Диске в RDisk"')
        html = html.replace("<!-- screenshots -->", """
      <div class="shots">
        <figure><img src="assets/folders.png" loading="lazy" alt="Настройки синхронизации">
          <figcaption>Выбор папок и режима в RDisk</figcaption></figure>
        <figure><img src="assets/finder.png" loading="lazy" alt="Выбранные папки в Finder">
          <figcaption>Доступ к Диску через Finder</figcaption></figure>
      </div>""")
    if release is None:
        return html
    if release["tag_name"] != TAG or release["draft"] or release["prerelease"]:
        raise ValueError("Expected a published stable release")
    assets = {a["name"]: a for a in release["assets"]}
    checksum = DMG + ".sha256"
    files = {f: (ROOT.parent / "licenses" / f).read_bytes() for f in LICENSES}
    files[checksum] = f"{SHA}  {DMG}\n".encode()
    expected = {f: (len(data), hashlib.sha256(data).hexdigest()) for f, data in files.items()}
    expected[DMG] = (SIZE, SHA)
    for name, (size, digest) in expected.items():
        asset = assets[name]
        if (asset["state"] != "uploaded" or asset["size"] != size or asset["digest"] != f"sha256:{digest}"
                or asset["browser_download_url"] != f"{BASE}/download/{TAG}/{name}"):
            raise ValueError(f"Unexpected asset: {name}")
    url = f"{BASE}/download/{TAG}/{DMG}"
    mb = f"{SIZE / 1e6:.2f}".replace(".", ",")
    html = replace_section(html, "download", f"""
          <a class="primary" data-umami-event="download" data-umami-event-version="{VERSION}"
            href="{url}">Скачать {VERSION} · {mb} МБ <span aria-hidden="true">↓</span></a>
          <a href="{BASE}/tag/{TAG}">Описание выпуска ↗</a>""")
    html = replace_section(html, "status", '<p class="status">DMG для Apple Silicon · <a href="#sha">Проверить SHA-256</a></p>')
    return html.replace("<!-- checksum -->", f"""
      <p id="sha"><a href="{url}.sha256">SHA-256 файла {DMG}</a><code>{SHA}</code></p>
      <p>В Terminal откройте папку со скачанными DMG и файлом .sha256 и выполните
        <code>shasum -a 256 -c {DMG}.sha256</code>Продолжайте установку только при результате OK.</p>""")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    html = render(public_release(), os.getenv("UMAMI_WEBSITE_ID", ""))
    output.mkdir()
    (output / "index.html").write_text(html)
    shutil.copyfile(ROOT / "style.css", output / "style.css")
    shutil.copytree(ROOT / "assets", output / "assets")
    for name in LICENSES:
        path = ROOT.parent / "licenses" / name
        (output / "licenses").mkdir(exist_ok=True)
        shutil.copyfile(path, output / "licenses" / name)
