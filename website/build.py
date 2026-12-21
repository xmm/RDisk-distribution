"""Render a static site from the public, versioned GitHub release."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from urllib.error import HTTPError
from urllib.request import urlopen
from uuid import UUID

ROOT = Path(__file__).resolve().parent
REPO = "xmm/RDisk-distribution"
VERSION = "0.9.0"
TAG = f"v{VERSION}"
DMG = f"RDisk-{VERSION}-arm64.dmg"
LICENSES = (f"RDisk-{VERSION}.txt", "GRDB.swift-7.12.1.txt")
ARTICLES = ("faq", "finder", "apple-silicon", "benchmark")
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


def verify_release_assets(release):
    if release["tag_name"] != TAG or release["draft"] or release["prerelease"]:
        raise ValueError("Expected a published stable release")
    assets = {a["name"]: a for a in release["assets"]}
    checksum = DMG + ".sha256"
    files = {f: (ROOT.parent / "licenses" / f).read_bytes() for f in LICENSES}
    dmg = assets[DMG]
    digest = re.fullmatch(r"sha256:([0-9a-f]{64})", dmg.get("digest") or "")
    size = dmg["size"]
    if not digest or not isinstance(size, int) or size <= 0:
        raise ValueError(f"Invalid DMG metadata: {DMG}")
    sha = digest.group(1)
    checksum_asset = assets[checksum]
    checksum_url = f"{BASE}/download/{TAG}/{checksum}"
    if (checksum_asset["state"] != "uploaded"
            or checksum_asset["browser_download_url"] != checksum_url):
        raise ValueError(f"Unexpected asset: {checksum}")
    with urlopen(checksum_url, timeout=20) as res:
        checksum_data = res.read(4097)
    if len(checksum_data) > 4096:
        raise ValueError("Checksum file too large")
    match = re.fullmatch(r"([0-9a-fA-F]{64})[ \t]+\*?" + re.escape(DMG) + r"\s*", checksum_data.decode("ascii"))
    if not match or match.group(1).lower() != sha:
        raise ValueError("Checksum file does not match DMG digest")
    files[checksum] = checksum_data
    expected = {f: (len(data), hashlib.sha256(data).hexdigest()) for f, data in files.items()}
    expected[DMG] = (size, sha)
    for name, (expected_size, expected_digest) in expected.items():
        asset = assets[name]
        if (asset["state"] != "uploaded" or asset["size"] != expected_size or asset["digest"] != f"sha256:{expected_digest}"
                or asset["browser_download_url"] != f"{BASE}/download/{TAG}/{name}"):
            raise ValueError(f"Unexpected asset: {name}")
    return size, sha


def render_analytics(html, tracker):
    if tracker:
        script = (f'<script defer src="https://cloud.umami.is/script.js" data-website-id="{UUID(tracker)}" '
                  'data-domains="rdisk.xmmdev.app"></script>')
        html = html.replace("<!-- analytics -->", script).replace(
            "<!-- privacy -->", "Umami Cloud учитывает просмотры страницы и нажатия «Скачать». ")
    return html


def render(release, tracker):
    html = render_analytics((ROOT / "index.html").read_text(), tracker)
    if release is None:
        return html
    size, sha = verify_release_assets(release)
    url = f"{BASE}/download/{TAG}/{DMG}"
    schema = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": "RDisk",
        "url": "https://rdisk.xmmdev.app/",
        "description": "Независимый клиент Яндекс Диска для macOS с выборочной синхронизацией и интеграцией с Finder.",
        "applicationCategory": "UtilitiesApplication",
        "operatingSystem": "macOS 14+ (Apple Silicon)",
        "softwareVersion": VERSION,
        "downloadUrl": url,
        "screenshot": "https://rdisk.xmmdev.app/assets/files.png",
        "offers": {"@type": "Offer", "price": 0, "priceCurrency": "RUB",
                   "description": "Бесплатно для личного некоммерческого использования."},
    }
    html = html.replace("<!-- software-schema -->",
                        '<script type="application/ld+json">\n' + json.dumps(schema, ensure_ascii=False, indent=2) + '\n</script>')
    mb = f"{size / 1e6:.2f}".replace(".", ",")
    html = replace_section(html, "download", f"""
          <a class="primary" data-umami-event="download" data-umami-event-version="{VERSION}"
            href="{url}">Скачать {VERSION} · {mb} МБ <span aria-hidden="true">↓</span></a>
          <a href="{BASE}/tag/{TAG}">Описание выпуска ↗</a>""")
    html = replace_section(html, "status", '<p class="status">DMG для Apple Silicon · <a href="#sha">Проверить SHA-256</a></p>')
    return html.replace("<!-- checksum -->", f"""
      <p id="sha"><a href="{url}.sha256">SHA-256 файла {DMG}</a><code>{sha}</code></p>
      <p>В Terminal откройте папку со скачанными DMG и файлом .sha256 и выполните
        <code>shasum -a 256 -c {DMG}.sha256</code>Продолжайте установку только при результате OK.</p>""")


def prepare_output(output, clean=False):
    if output.is_symlink():
        raise ValueError(f"Output must not be a symbolic link: {output}")
    output = output.resolve()
    protected = (ROOT.parent, ROOT, Path.cwd().resolve(), Path.home().resolve())
    if output == Path(output.anchor) or any(output == p or output in p.parents for p in protected):
        raise ValueError(f"Unsafe output directory: {output}")
    # Never write into the site sources or license archive.
    if any(p == output or p in output.parents for p in
           (ROOT, ROOT.parent / "licenses", ROOT.parent / ".git", ROOT.parent / ".github")):
        raise ValueError(f"Output overlaps source files: {output}")
    output.mkdir(parents=True, exist_ok=True)
    entries = list(output.iterdir())
    if entries and not clean:
        raise ValueError(f"Output directory is not empty: {output} (use --clean)")
    for entry in entries:
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry)
        else:
            entry.unlink()
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=Path("_site"),
                        help="Destination directory (default: _site)")
    parser.add_argument("--clean", action="store_true", help="Remove existing destination contents before building")
    args = parser.parse_args()
    tracker = os.getenv("UMAMI_WEBSITE_ID", "")
    html = render(public_release(), tracker)
    output = prepare_output(args.output, args.clean)
    (output / "index.html").write_text(html)
    for name in ("style.css", "robots.txt", "sitemap.xml"):
        shutil.copyfile(ROOT / name, output / name)
    for name in ARTICLES:
        (output / name).mkdir()
        article = (ROOT / name / "index.html").read_text()
        (output / name / "index.html").write_text(render_analytics(article, tracker))
    shutil.copytree(ROOT / "assets", output / "assets")
    for name in LICENSES:
        path = ROOT.parent / "licenses" / name
        (output / "licenses").mkdir(exist_ok=True)
        shutil.copyfile(path, output / "licenses" / name)
