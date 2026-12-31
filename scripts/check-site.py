#!/usr/bin/env python3
"""Validate localized ScriptPace pages and public content boundaries."""

from __future__ import annotations

import html.parser
import json
import re
import sys
from datetime import date
from pathlib import Path


SITE_ORIGIN = "https://scriptpace.github.io"
ROOT = Path(__file__).resolve().parents[1]
LOCALES = ("zh-hans", "en")
PAGES = ("index.html", "features.html", "support.html", "privacy.html", "terms.html")
GUIDE_PAGES = (
    "guide/index.html",
    "guide/mac-voice-follow-teleprompter.html",
    "guide/connect-iphone-watch-to-mac-remote.html",
    "guide/control-mac-teleprompter-iphone-watch.html",
    "guide/record-screen-camera-teleprompter-mac.html",
)
APP_DIRECTORY_PAGES = {
    "index.html": "en",
    "en/index.html": "en",
    "zh-hans/index.html": "zh-hans",
}
APP_DIRECTORY_ICONS = {
    "https://lexisprig-app.github.io/": "lexisprig.png",
    "https://displayset.github.io/": "displaypreset.png",
    "https://displayset.github.io/zh-hans.html": "displaypreset.png",
    "https://displayset.github.io/displaypilot.html": "displaypilot.png",
    "https://displayset.github.io/zh-hans-displaypilot.html": "displaypilot.png",
    "https://beiwen-app.github.io/": "beiwen.png",
    "https://inspiration-draft.github.io/": "inspiration-draft.png",
    "https://inspiration-draft.github.io/zh-hans/": "inspiration-draft.png",
    "https://wristmark-app.github.io/": "wristmark.png",
}
APP_DIRECTORY_ITEMS = {
    "en": (
        (
            "LexiSprig",
            "Turn everyday scenes into multilingual word cards, short stories, and example sentences.",
            "https://lexisprig-app.github.io/",
        ),
        (
            "DisplayPreset",
            "Save and restore your connected display configuration on macOS, with one click.",
            "https://displayset.github.io/",
        ),
        (
            "DisplayPilot",
            "Save and restore window layouts and app workspaces across your Mac displays.",
            "https://displayset.github.io/displaypilot.html",
        ),
        (
            "Beiwen",
            "An offline-first emergency AI assistant for on-device questions, translation, and image-based clues.",
            "https://beiwen-app.github.io/",
        ),
        (
            "InspirationDraft",
            "Capture ideas as they come, then organize and develop them when you’re ready.",
            "https://inspiration-draft.github.io/",
        ),
        (
            "WristMark",
            "A private meeting assistant for iPhone and Apple Watch, with wrist recording, highlight markers, offline transcription, and reminder and calendar drafts.",
            "https://wristmark-app.github.io/",
        ),
    ),
    "zh-hans": (
        (
            "拾词贴",
            "拍下日常场景，把画面中的事物变成英、日、中文词卡和场景短文，帮你在真实语境中积累表达。",
            "https://lexisprig-app.github.io/",
        ),
        (
            "DisplayPreset",
            "在 macOS 本机保存并一键恢复已连接显示器的配置。",
            "https://displayset.github.io/zh-hans.html",
        ),
        (
            "DisplayPilot",
            "macOS 窗口布局与应用工作集工具，可保存并恢复多屏窗口环境。",
            "https://displayset.github.io/zh-hans-displaypilot.html",
        ),
        (
            "备问",
            "离线优先的应急 AI 助理，可用本地模型进行问答、翻译和图片线索参考。",
            "https://beiwen-app.github.io/",
        ),
        (
            "灵感树洞",
            "随手留下灵感，准备好时再整理、继续发展。",
            "https://inspiration-draft.github.io/zh-hans/",
        ),
        (
            "时扣",
            "面向 iPhone 与智能手表的私密会议助手，支持抬腕录音、标记重点、本地离线转写，并把纪要整理为提醒与日历草稿。",
            "https://wristmark-app.github.io/",
        ),
    ),
}
APP_STORE_URL = "https://apps.apple.com/app/id6805241939"
MAC_APP_STORE_URL = f"{APP_STORE_URL}?platform=mac"
EXPECTED_PLAN_CTAS = {
    "en/index.html": {
        "Monthly Pro": (APP_STORE_URL, ""),
        "Annual Pro": (APP_STORE_URL, ""),
        "Annual Ultra": (MAC_APP_STORE_URL, "mac"),
        "Ultra Lifetime": (MAC_APP_STORE_URL, "mac"),
    },
    "zh-hans/index.html": {
        "月度 Pro": (APP_STORE_URL, ""),
        "年度 Pro": (APP_STORE_URL, ""),
        "年度 Ultra": (MAC_APP_STORE_URL, "mac"),
        "Ultra 永久买断": (MAC_APP_STORE_URL, "mac"),
    },
}
MARKETING_PAGES = {"index.html", "features.html"}
FORBIDDEN_MARKETING_PATTERNS = (
    "自动改稿",
    "云端写作",
    "cloud writing",
    "perfect recognition",
    "record and save raw microphone audio",
    "会保存原始麦克风音频",
    "separate watch purchase",
    "scriptpace-ultra-recording-artwork",
    "尚未发布",
    "尚未开放",
    "暂未开放",
    "not yet available",
    "not available yet",
)
FORBIDDEN_ALL_PAGE_PATTERNS = (
    "尚未发布",
    "尚未开放",
    "尚未在当前版本开放",
    "尚未在 app store 上架",
    "暂未开放",
    "即将推出",
    "即将发布",
    "即将上线",
    "即将加入",
    "计划推出",
    "计划随",
    "未来版本",
    "not yet available",
    "not available yet",
    "not listed on the app store yet",
    "not available in the current release",
    "coming soon",
    "upcoming",
    "launches soon",
    "releasing soon",
    "arriving soon",
    "in future releases",
    "把当前可用权益",
    "把练习语音与录制素材的边界说清楚",
    "把产品边界说清楚",
    "我们不会做什么",
    "see today's prompting access",
    "现在即可将",
)
PRODUCTION_DRAFT_PATTERNS = (
    "product draft",
    "隐私政策草案",
    "support email will be configured before public release",
    "支持邮箱会在正式发布前配置",
    "cannot be used as the final privacy policy URL",
    "不能作为最终隐私政策 URL",
)


class PageParser(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[str] = []
        self.attributes: dict[str, list[dict[str, str]]] = {}
        self.text: list[str] = []
        self.jsonld_blocks: list[str] = []
        self._in_jsonld = False
        self._jsonld_buf: list[str] = []
        self.title: list[str] = []
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {key.lower(): value or "" for key, value in attrs}
        self.tags.append(tag)
        self.attributes.setdefault(tag, []).append(attr_map)
        if tag == "title":
            self._in_title = True
            self.title = []
        if tag == "script" and attr_map.get("type", "").lower() == "application/ld+json":
            self._in_jsonld = True
            self._jsonld_buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "title" and self._in_title:
            self._in_title = False
        if tag == "script" and self._in_jsonld:
            self.jsonld_blocks.append("".join(self._jsonld_buf).strip())
            self._in_jsonld = False

    def handle_data(self, data: str) -> None:
        if self._in_jsonld:
            self._jsonld_buf.append(data)
        else:
            if self._in_title:
                self.title.append(data)
            self.text.append(data)

    @property
    def content(self) -> str:
        return " ".join(self.text).lower()


class AppDirectoryParser(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.section_count = 0
        self.in_directory = False
        self.in_heading = False
        self.heading: list[str] = []
        self.section_text: list[str] = []
        self.images: list[dict[str, str]] = []
        self.cards: list[dict[str, list[str]]] = []
        self.current_card: dict[str, list[str]] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {key.lower(): value or "" for key, value in attrs}
        if tag == "section" and attr_map.get("id") == "more-apps":
            self.section_count += 1
            self.in_directory = True
        if not self.in_directory:
            return
        if tag == "h2" and attr_map.get("id") == "more-apps-title":
            self.in_heading = True
        if tag == "article" and "app-directory__card" in attr_map.get("class", "").split():
            self.current_card = {"hrefs": [], "text": [], "images": []}
        if self.current_card is not None and tag == "a" and attr_map.get("href"):
            self.current_card["hrefs"].append(attr_map["href"])
        if self.in_directory and tag == "img":
            self.images.append(attr_map)
            if self.current_card is not None and attr_map.get("src"):
                self.current_card["images"].append(attr_map["src"])

    def handle_endtag(self, tag: str) -> None:
        if tag == "h2" and self.in_heading:
            self.in_heading = False
        if tag == "article" and self.current_card is not None:
            self.cards.append(self.current_card)
            self.current_card = None
        if tag == "section" and self.in_directory:
            self.in_directory = False

    def handle_data(self, data: str) -> None:
        if self.in_directory:
            self.section_text.append(data)
        if self.in_heading:
            self.heading.append(data)
        if self.current_card is not None:
            self.current_card["text"].append(data)


class PlanCtaParser(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.plans_depth = 0
        self.current_card: dict[str, object] | None = None
        self.in_title = False
        self.cards: list[dict[str, object]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {key.lower(): value or "" for key, value in attrs}
        if tag == "section":
            if self.plans_depth > 0:
                self.plans_depth += 1
            elif attr_map.get("id") == "plans":
                self.plans_depth = 1
        if self.plans_depth == 0:
            return
        if tag == "article" and "price-card" in attr_map.get("class", "").split():
            self.current_card = {"title": [], "links": []}
        if self.current_card is None:
            return
        if tag == "h4":
            self.in_title = True
        if tag == "a" and "price-card__btn" in attr_map.get("class", "").split():
            links = self.current_card["links"]
            assert isinstance(links, list)
            links.append(
                {
                    "href": attr_map.get("href"),
                    "app_store_link": attr_map.get("data-app-store-link"),
                }
            )

    def handle_endtag(self, tag: str) -> None:
        if tag == "h4" and self.in_title:
            self.in_title = False
        if tag == "article" and self.current_card is not None:
            self.cards.append(self.current_card)
            self.current_card = None
        if tag == "section" and self.plans_depth > 0:
            self.plans_depth -= 1

    def handle_data(self, data: str) -> None:
        if self.current_card is not None and self.in_title:
            title_parts = self.current_card["title"]
            assert isinstance(title_parts, list)
            title_parts.append(data)


def fail(message: str) -> None:
    print(f"ERROR: {message}")


def expected_canonical(relative: Path) -> str:
    rel_str = relative.as_posix()
    if rel_str == "index.html":
        return f"{SITE_ORIGIN}/"
    if rel_str.endswith("/index.html"):
        prefix = rel_str[: -len("index.html")]
        return f"{SITE_ORIGIN}/{prefix}"
    return f"{SITE_ORIGIN}/{rel_str}"


def validate_seo_and_images(path: Path, parser: PageParser, errors: list[str]) -> None:
    import json

    relative = path.relative_to(ROOT)
    expected_url = expected_canonical(relative)

    links = parser.attributes.get("link", [])
    canonicals = [l.get("href", "") for l in links if l.get("rel") == "canonical"]
    if canonicals != [expected_url]:
        errors.append(f"{relative}: expected canonical {expected_url}, got {canonicals}")

    hreflangs = {
        l.get("hreflang", ""): l.get("href", "")
        for l in links
        if l.get("rel") == "alternate" and l.get("hreflang")
    }
    for required_lang in ("zh-Hans", "en", "x-default"):
        if not hreflangs.get(required_lang, "").startswith(f"{SITE_ORIGIN}/"):
            errors.append(f"{relative}: missing or invalid hreflang={required_lang}")

    metas: dict[str, str] = {}
    for meta in parser.attributes.get("meta", []):
        key = meta.get("name") or meta.get("property")
        if key:
            metas[key.lower()] = meta.get("content", "")

    for required_meta in ("description", "og:title", "og:description", "og:type", "og:url", "og:image", "og:locale", "twitter:card"):
        if not metas.get(required_meta):
            errors.append(f"{relative}: missing meta {required_meta}")
    if metas.get("og:url") and metas["og:url"] != expected_url:
        errors.append(f"{relative}: og:url {metas['og:url']} does not match canonical {expected_url}")

    if relative.as_posix() == "index.html":
        title_text = "".join(parser.title).strip()
        for field_name, value in (
            ("title", title_text),
            ("og:title", metas.get("og:title", "")),
            ("og:site_name", metas.get("og:site_name", "")),
            ("twitter:title", metas.get("twitter:title", "")),
        ):
            if re.search(r"[\u3400-\u9fff]", value) or re.search(r"[()（）]", value):
                errors.append(f"{relative}: {field_name} must remain pure English without CJK or parentheses: {value}")
        for raw in parser.jsonld_blocks:
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError as exc:
                errors.append(f"{relative}: invalid JSON-LD: {exc}")
                continue
            for item in payload.get("@graph", []):
                if isinstance(item, dict) and item.get("@type") == "WebSite":
                    name = str(item.get("name", ""))
                    if re.search(r"[\u3400-\u9fff]", name) or re.search(r"[()（）]", name):
                        errors.append(f"{relative}: WebSite JSON-LD name must remain pure English: {name}")

    for img in parser.attributes.get("img", []):
        src = img.get("src", "<unknown>")
        width = img.get("width", "")
        height = img.get("height", "")
        if not (width.isdigit() and int(width) > 0 and height.isdigit() and int(height) > 0):
            errors.append(f"{relative}: img {src} missing explicit positive width/height")

    if relative.as_posix() in ("zh-hans/index.html", "en/index.html"):
        section_ids = {attrs.get("id", "") for attrs in parser.attributes.get("section", [])}
        for required_section in ("teleprompter", "pro", "scenarios", "recording", "plans"):
            if required_section not in section_ids:
                errors.append(f"{relative}: missing required homepage section #{required_section}")
        if not parser.jsonld_blocks:
            errors.append(f"{relative}: missing SoftwareApplication JSON-LD")
        for raw in parser.jsonld_blocks:
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError as exc:
                errors.append(f"{relative}: invalid JSON-LD: {exc}")
                continue
            if payload.get("@type") != "SoftwareApplication":
                errors.append(f"{relative}: expected SoftwareApplication JSON-LD")
            offers = payload.get("offers", [])
            offer_prices = {str(item.get("price", "")) for item in offers if isinstance(item, dict)}
            expected_prices = {"1.99", "15.99", "29.99", "89.99"}
            if offer_prices != expected_prices:
                errors.append(
                    f"{relative}: expected SoftwareApplication offers {sorted(expected_prices)}, got {sorted(offer_prices)}"
                )

    if relative.as_posix() in ("zh-hans/support.html", "en/support.html"):
        if not parser.jsonld_blocks:
            errors.append(f"{relative}: missing FAQPage JSON-LD")
        for raw in parser.jsonld_blocks:
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError as exc:
                errors.append(f"{relative}: invalid JSON-LD: {exc}")
                continue
            if payload.get("@type") != "FAQPage" or len(payload.get("mainEntity", [])) < 5:
                errors.append(f"{relative}: expected FAQPage JSON-LD with at least 5 questions")


def validate_app_directory(path: Path, errors: list[str]) -> None:
    relative = path.relative_to(ROOT).as_posix()
    locale = APP_DIRECTORY_PAGES.get(relative)
    if locale is None:
        return

    directory = AppDirectoryParser()
    directory.feed(path.read_text(encoding="utf-8"))
    expected_heading = "更多应用" if locale == "zh-hans" else "Explore our other apps"
    if directory.section_count != 1:
        errors.append(f"{relative}: expected exactly one static app directory section")
    if expected_heading.lower() not in "".join(directory.heading).lower():
        errors.append(f"{relative}: missing app directory heading for {locale}")
    section_text = "".join(directory.section_text)
    if locale == "en" and re.search(r"[\u3400-\u9fff]", section_text):
        errors.append(f"{relative}: English app directory contains Chinese text")
    if re.search(r"[()（）]", section_text):
        errors.append(f"{relative}: app directory copy must not use parenthetical translations")

    expected_items = APP_DIRECTORY_ITEMS[locale]
    if len(directory.cards) != len(expected_items):
        errors.append(
            f"{relative}: expected {len(expected_items)} app directory cards, got {len(directory.cards)}"
        )

    actual_urls = [href for card in directory.cards for href in card["hrefs"]]
    expected_urls = [url for _, _, url in expected_items]
    if actual_urls != expected_urls:
        errors.append(f"{relative}: app directory URLs do not match the {locale} product catalog")

    icon_prefix = "assets/apps/" if relative == "index.html" else "../assets/apps/"
    expected_icons = [f"{icon_prefix}{APP_DIRECTORY_ICONS[url]}" for url in expected_urls]
    actual_icons = [image.get("src", "") for image in directory.images]
    if actual_icons != expected_icons:
        errors.append(f"{relative}: app directory icons do not match the official product assets")
    for url in expected_urls:
        icon_path = ROOT / "assets/apps" / APP_DIRECTORY_ICONS[url]
        if not icon_path.is_file() or icon_path.stat().st_size == 0:
            errors.append(f"{relative}: missing or empty app icon {icon_path.relative_to(ROOT)}")
    for image in directory.images:
        if image.get("alt") != "":
            errors.append(f"{relative}: app directory icons must use empty alt text beside visible names")
        if (image.get("width"), image.get("height")) != ("44", "44"):
            errors.append(f"{relative}: app directory icons must declare 44x44 dimensions")
        if image.get("loading") != "lazy" or image.get("decoding") != "async":
            errors.append(f"{relative}: app directory icons must use lazy loading and async decoding")

    for name, description, url in expected_items:
        matching_cards = [card for card in directory.cards if url in card["hrefs"]]
        if len(matching_cards) != 1:
            errors.append(f"{relative}: expected one static card linking to {url}")
            continue
        expected_icon = f"{icon_prefix}{APP_DIRECTORY_ICONS[url]}"
        if matching_cards[0]["images"] != [expected_icon]:
            errors.append(f"{relative}: app card for {url} is missing its official icon")
        card_text = " ".join(matching_cards[0]["text"]).lower()
        if name.lower() not in card_text:
            errors.append(f"{relative}: app card for {url} is missing the product name {name}")
        if description.lower() not in card_text:
            errors.append(f"{relative}: app card for {url} is missing its localized description")


def validate_plan_ctas(path: Path, errors: list[str]) -> None:
    relative = path.relative_to(ROOT).as_posix()
    expected = EXPECTED_PLAN_CTAS.get(relative)
    if expected is None:
        return

    plan_parser = PlanCtaParser()
    plan_parser.feed(path.read_text(encoding="utf-8"))
    found_cards: dict[str, list[list[dict[str, object]]]] = {}
    for card in plan_parser.cards:
        title = "".join(card["title"]).strip()  # type: ignore[arg-type]
        found_cards.setdefault(title, []).append(card["links"])  # type: ignore[arg-type]

    for plan_name, (expected_href, expected_marker) in expected.items():
        matching_cards = found_cards.get(plan_name, [])
        if len(matching_cards) != 1:
            errors.append(
                f"{relative}: expected exactly one card for plan '{plan_name}', got {len(matching_cards)}"
            )
            continue
        links = matching_cards[0]
        if len(links) != 1:
            errors.append(
                f"{relative}: expected exactly one CTA link for plan '{plan_name}', got {len(links)}"
            )
            continue
        link = links[0]
        if link["href"] != expected_href:
            errors.append(
                f"{relative}: plan '{plan_name}' CTA expected href {expected_href}, got {link['href']}"
            )
        actual_marker = link["app_store_link"]
        if actual_marker != expected_marker:
            actual_display = "absent" if actual_marker is None else repr(actual_marker)
            errors.append(
                f"{relative}: plan '{plan_name}' CTA expected data-app-store-link={expected_marker!r}, got {actual_display}"
            )


def validate_page(path: Path, errors: list[str], *, localized: bool = True) -> None:
    raw_html = path.read_text(encoding="utf-8")
    parser = PageParser()
    parser.feed(raw_html)
    relative = path.relative_to(ROOT)
    if relative.parts[0] == "en" and re.search(r"[\u3400-\u9fff]", raw_html):
        errors.append(f"{relative}: English source HTML must not contain Chinese characters")
    if 'lang="' not in raw_html:
        errors.append(f"{relative}: missing html language attribute")
    if '<meta name="viewport"' not in raw_html:
        errors.append(f"{relative}: missing viewport meta")
    if not any(attrs.get("class") == "skip-link" for attrs in parser.attributes.get("a", [])):
        errors.append(f"{relative}: missing skip link")
    if len(parser.attributes.get("h1", [])) != 1:
        errors.append(f"{relative}: expected exactly one h1")
    validate_seo_and_images(path, parser, errors)
    validate_app_directory(path, errors)
    validate_plan_ctas(path, errors)
    for forbidden in FORBIDDEN_ALL_PAGE_PATTERNS:
        if forbidden.lower() in parser.content or forbidden.lower() in raw_html.lower():
            errors.append(f"{relative}: forbidden negative release status phrasing: {forbidden}")
    if localized:
        required_paths = ("privacy.html", "terms.html", "support.html")
        for required in required_paths:
            if f'href="{required}"' not in raw_html:
                errors.append(f"{relative}: missing local {required} link")
        if 'data-language-switch="' not in raw_html:
            errors.append(f"{relative}: missing language switch")
        if path.name in MARKETING_PAGES:
            for forbidden in FORBIDDEN_MARKETING_PATTERNS:
                if forbidden.lower() in parser.content or forbidden.lower() in raw_html.lower():
                    errors.append(f"{relative}: forbidden marketing claim or asset: {forbidden}")
            if relative.parts[0] == "zh-hans" and "hear it. practice it." in parser.content:
                errors.append(f"{relative}: unlocalized English placeholder text on Chinese page")


def validate_crawl_files(errors: list[str]) -> None:
    import xml.etree.ElementTree as ET

    robots = ROOT / "robots.txt"
    if not robots.is_file():
        errors.append("missing robots.txt")
    elif f"Sitemap: {SITE_ORIGIN}/sitemap.xml" not in robots.read_text(encoding="utf-8"):
        errors.append("robots.txt: missing canonical Sitemap declaration")

    sitemap = ROOT / "sitemap.xml"
    if not sitemap.is_file():
        errors.append("missing sitemap.xml")
    else:
        try:
            tree = ET.parse(sitemap)
            url_entries = [element for element in tree.getroot() if element.tag.endswith("url")]
            locs: list[str] = []
            for entry in url_entries:
                loc = next((el for el in entry if el.tag.endswith("loc")), None)
                lastmod = next((el for el in entry if el.tag.endswith("lastmod")), None)
                if loc is not None and loc.text:
                    locs.append(loc.text.strip())
                if lastmod is None or not lastmod.text:
                    errors.append("sitemap.xml: each URL must have a lastmod date")
                    continue
                try:
                    date.fromisoformat(lastmod.text.strip())
                except ValueError:
                    errors.append(f"sitemap.xml: invalid lastmod date {lastmod.text.strip()}")
            if len(locs) != len(set(locs)):
                errors.append("sitemap.xml: duplicate URLs found")
            if len(locs) < 11:
                errors.append(f"sitemap.xml: expected at least 11 URLs, got {len(locs)}")
            required_urls = {expected_canonical(Path("index.html"))}
            for locale in LOCALES:
                for page in PAGES + GUIDE_PAGES:
                    required_urls.add(expected_canonical(Path(locale) / page))
            for url in sorted(required_urls - set(locs)):
                errors.append(f"sitemap.xml: missing URL {url}")
        except ET.ParseError as exc:
            errors.append(f"sitemap.xml: XML parse error: {exc}")


def main() -> int:
    production = "--production" in sys.argv[1:]
    errors: list[str] = []
    root_index = ROOT / "index.html"
    if not root_index.is_file():
        errors.append("missing index.html")
    else:
        validate_page(root_index, errors, localized=False)
    for locale in LOCALES:
        for page in PAGES:
            path = ROOT / locale / page
            if not path.is_file():
                errors.append(f"missing page: {path.relative_to(ROOT)}")
                continue
            validate_page(path, errors)
            if production:
                content = path.read_text(encoding="utf-8").lower()
                for forbidden in PRODUCTION_DRAFT_PATTERNS:
                    if forbidden.lower() in content:
                        errors.append(
                            f"{path.relative_to(ROOT)}: draft or preview release text remains: {forbidden}"
                        )
        for page in GUIDE_PAGES:
            path = ROOT / locale / page
            if not path.is_file():
                errors.append(f"missing guide page: {path.relative_to(ROOT)}")
                continue
            validate_page(path, errors, localized=False)
    validate_crawl_files(errors)
    config = ROOT / "site-config.js"
    if not config.is_file():
        errors.append("missing site-config.js")
    else:
        config_text = config.read_text(encoding="utf-8")
        if f'siteOrigin: "{SITE_ORIGIN}"' not in config_text:
            errors.append("site-config.js: missing canonical siteOrigin")
        if 'appStoreURL: "https://' not in config_text:
            errors.append("site-config.js: missing App Store URL")
        if 'supportEmail: ""' not in config_text:
            print("INFO: support email configured")
        else:
            if production:
                errors.append("site-config.js: supportEmail is required for production deployment")
            else:
                print("INFO: support email is not configured; production deployment remains blocked")
    for error in errors:
        fail(error)
    if errors:
        return 1
    print("site structure and content checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
