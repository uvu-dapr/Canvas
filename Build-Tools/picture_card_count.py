#!/usr/bin/env python3
"""picture_card_count.py: Ask 1080 (Fri Nov 20, 2026). How many picture cards are stuck, by kind, on the Mac this runs on,
read from Canvas Builder's own settings (imageQueue.notPlaced, the reason each picture did not go on its slide). Reads
only: it changes no setting, no deck and no file, and reads no student data.

    python3 picture_card_count.py            the counts, and which kinds the Ask 1080 rules settle on their own
    python3 picture_card_count.py --list     and each card's picture with its reason
"""
import sys, re, plistlib, subprocess, os, collections

def kind(why):
    if "Traceback" in why or re.search(r'File "[^"]+\.py", line \d+', why) or "the deck tool hit a problem" in why: return "a Python error on the card"
    if "has no room" in why or "no free room for a new picture" in why: return "no free room on the slide"
    if re.search(r"slide \d+ has (?:[2-9]|\d\d+) pictures", why): return "two or more pictures, which one"
    if re.search(r"slide \d+ has (?:0 pictures that could be the one|no picture for this one to replace)", why): return "nothing on the slide to replace"
    if "its brief names no deck" in why: return "its brief names no deck"
    return "other: " + re.sub(r"\d+", "N", why)[:80]

SETTLED = {"a Python error on the card": "tried again by the new rules (a picture the deck already shows is done; else beside, under, or a new slide right after)",
           "no free room on the slide": "tried again by the new rules (already shown, a stale slide number, then beside, under, a new slide right after)",
           "two or more pictures, which one": "tried again: the clear winner by name, by the brief or by shared words; else added beside the text",
           "its brief names no deck": "a Canvas page picture is done with no slide; any other is matched in its own class's decks"}

def main():
    raw = subprocess.run(["defaults", "export", "local.canvasbuilder", "-"], capture_output=True).stdout
    if not raw: print("Canvas Builder's settings are not on this Mac (no local.canvasbuilder): run this on the Mac where Adam uses the app."); return 1
    prefs = plistlib.loads(raw)
    stuck = prefs.get("imageQueue.notPlaced", {}) or {}
    done = set(prefs.get("imageQueue.reviewed", []) or []) | set(prefs.get("imageQueue.keptOld", []) or [])
    rows = [(p, w) for p, w in stuck.items() if p not in done and os.path.exists(p)]
    c = collections.Counter(kind(w) for _, w in rows)
    print("%d picture card%s stuck on this Mac (pictures he approved that did not go on their slide):" % (len(rows), "" if len(rows) == 1 else "s"))
    for k, n in c.most_common():
        print("  %4d  %s%s" % (n, k, ("  ->  " + SETTLED[k]) if k in SETTLED else "  ->  still his (Do This for All Like It answers them together)"))
    print("Settled by the new rules on their own: %d of %d" % (sum(n for k, n in c.items() if k in SETTLED), len(rows)))
    if "--list" in sys.argv:
        for p, w in sorted(rows): print("  %s | %s | %s" % (kind(w), os.path.basename(p), w[:160].replace("\n", " ")))
    return 0

if __name__ == "__main__": sys.exit(main())
