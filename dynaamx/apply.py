#!/usr/bin/env python3
"""Apply Dynaamx's changes to a Libredesk source checkout.

    python3 dynaamx/apply.py <libredesk-src> --tzdata <zoneinfo dir> [--zones-out <file>]

1. Removes every "Powered by" credit: the agent sign-in page, the chat widget (and its preview
   in the inbox settings, with the now pointless "Show powered by" switch), the help center
   footers (both themes), the survey page and the footer of every email.
2. Checks that the time zone dropdowns offer every zone of the tzdata the image installs, and
   adds any that is missing. Libredesk ships the full list itself since v2.10.0; before that
   this build replaced its list of 35.

Every edit must match exactly as often as expected, and a final check looks for any credit
left, so a Libredesk release that moves things fails the build instead of shipping a credit.
"""
import argparse
import json
import pathlib
import re
import sys

IMPORT = r"\nimport PoweredBy from '@shared-ui/components/PoweredBy\.vue'"

# (file, pattern, count). Each match is deleted; a leading \s* takes its indentation and line.
REMOVALS = [
    ("frontend/apps/main/src/layouts/auth/AuthLayout.vue",
     r"\s*<footer\b[^>]*>\s*<PoweredBy />\s*</footer>", 1),
    ("frontend/apps/main/src/layouts/auth/AuthLayout.vue", IMPORT, 1),
    ("frontend/apps/widget/src/layouts/MainLayout.vue",
     r"\s*<div\s[^>]*show_powered_by[^>]*>\s*<PoweredBy />\s*</div>", 1),
    ("frontend/apps/widget/src/layouts/MainLayout.vue", IMPORT, 1),
    ("frontend/apps/main/src/features/admin/inbox/LivechatWidgetPreview.vue",
     r"\s*<div\s[^>]*show_powered_by[^>]*>\s*<PoweredBy />\s*</div>", 1),
    ("frontend/apps/main/src/features/admin/inbox/LivechatWidgetPreview.vue", IMPORT, 1),
    ("frontend/apps/main/src/features/admin/inbox/LivechatInboxForm.vue",
     r'\s*<FormField v-slot="[^"]*" name="config\.show_powered_by">.*?</FormField>', 1),
    ("static/email-templates/base.html",
     r"\s*<tr>\s*<td class=\"footer\"[^>]*>\s*<span>Powered by <a [^>]*>libredesk</a></span>\s*</td>\s*</tr>", 1),
    ("static/public/web-templates/index.html",
     r"\s*<footer class=\"container\">\s*Powered by <a [^>]*>libredesk</a>\s*</footer>", 1),
    ("static/public/web-templates/help/classic/layout.html",
     r"\s*<p class=\"hc-footer-powered\">.*?</p>", 1),
    ("static/public/web-templates/help/docs/layout.html",
     r"\s*<p class=\"hcd-footer-powered\">.*?</p>", 1),
]

TIMEZONES = "frontend/shared-ui/constants/timezones.json"


def fail(message: str) -> None:
    print(f"apply.py: {message}", file=sys.stderr)
    sys.exit(1)


def remove(src: pathlib.Path) -> None:
    for rel, pattern, count in REMOVALS:
        path = src / rel
        if not path.is_file():
            fail(f"{rel} not found: Libredesk moved it, update apply.py")
        text = path.read_text()
        updated, n = re.subn(pattern, "", text, flags=re.DOTALL)
        if n != count:
            fail(f"{rel}: expected {count} match(es) of {pattern!r}, found {n}: update apply.py")
        path.write_text(updated)
        print(f"removed credit: {rel}")


def tab_zones(path: pathlib.Path) -> set[str]:
    zones = set()
    for line in path.read_text().splitlines():
        if line and not line.startswith("#"):
            zones.add(line.split("\t")[2])
    return zones


def timezones(src: pathlib.Path, tzdata: pathlib.Path, zones_out: pathlib.Path | None) -> None:
    path = src / TIMEZONES
    if not path.is_file():
        fail(f"{TIMEZONES} not found: Libredesk moved it, update apply.py")
    upstream = json.loads(path.read_text())
    if not isinstance(upstream, list) or len(upstream) < 400 or "UTC" not in upstream:
        fail(f"{TIMEZONES} is no longer the full list of zones: update apply.py")

    known = tab_zones(tzdata / "zone.tab") | tab_zones(tzdata / "zone1970.tab")
    added = sorted(known - set(upstream))
    if added:
        path.write_text(json.dumps(sorted([*upstream, *added]), indent=2) + "\n")
    print(f"time zones: {len(upstream)} from upstream, added {', '.join(added) or 'none'}")
    if zones_out:
        zones_out.write_text("\n".join([*upstream, *added]) + "\n")


def check(src: pathlib.Path) -> None:
    """Fail if any credit is left, wherever a new release might have put one."""
    left = []
    for path in (src / "frontend").rglob("*.vue"):
        if "node_modules" in path.parts or path.name == "PoweredBy.vue":
            continue
        text = path.read_text()
        if "<PoweredBy" in text or "helpCenter.poweredBy" in text:
            left.append(path.relative_to(src))
    for path in (src / "static").rglob("*.html"):
        text = path.read_text()
        if re.search(r"powered\s+by", text, re.I) or "helpCenter.poweredBy" in text:
            left.append(path.relative_to(src))
    if left:
        fail("credit still shown in: " + ", ".join(map(str, left)))
    print("check: no credit left")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("src", type=pathlib.Path)
    parser.add_argument("--tzdata", type=pathlib.Path, required=True)
    parser.add_argument("--zones-out", type=pathlib.Path)
    args = parser.parse_args()
    remove(args.src)
    timezones(args.src, args.tzdata, args.zones_out)
    check(args.src)


if __name__ == "__main__":
    main()
