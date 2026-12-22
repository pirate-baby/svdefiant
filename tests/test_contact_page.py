"""Guards the hand-edited Contact page and its main-menu entry."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTACT = ROOT / "content" / "contact.md"
ABOUT = ROOT / "content" / "about.md"
MENUS = ROOT / "config" / "_default" / "menus.yaml"


def _front_matter_type(path: Path) -> str:
    match = re.search(r"^type:\s*(\S+)\s*$", path.read_text(), re.MULTILINE)
    assert match, f"{path.name} has no page type"
    return match.group(1)


def _main_menu() -> list[dict]:
    """Parse the flat `main:` entries of menus.yaml (no PyYAML in the sandbox)."""
    entries: list[dict] = []
    for line in MENUS.read_text().splitlines():
        item = re.match(r"^-\s+(\w+):\s*(.*)$", line)
        field = re.match(r"^\s+(\w+):\s*(.*)$", line)
        if item:
            entries.append({item.group(1): item.group(2)})
        elif field and entries:
            entries[-1][field.group(1)] = field.group(2)
    return entries


def test_contact_page_has_mailto_email_link():
    assert "[ethan@knox.dev](mailto:ethan@knox.dev)" in CONTACT.read_text()


def test_contact_page_has_tel_phone_link():
    assert "[215-703-7885](tel:+12157037885)" in CONTACT.read_text()


def test_contact_page_has_mailing_address():
    text = CONTACT.read_text()
    assert "7244 Castor Ave #5040" in text
    assert "Philadelphia, PA 19149" in text
    assert text.index("7244 Castor Ave #5040") < text.index("Philadelphia, PA 19149")


def test_contact_page_uses_about_page_type():
    assert _front_matter_type(CONTACT) == _front_matter_type(ABOUT)


def test_contact_menu_entry_follows_about():
    menu = sorted(_main_menu(), key=lambda e: int(e["weight"]))
    names = [e["name"] for e in menu]
    assert names[-2:] == ["About", "Contact"]
    assert menu[-1]["url"] == "/contact/"
