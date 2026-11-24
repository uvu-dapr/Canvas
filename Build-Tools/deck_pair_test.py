#!/usr/bin/env python3
"""deck_pair_test.py: Ask 1080 (Fri Nov 20, 2026), the picture cards that solve themselves. Made-up decks only, built
in a scratch folder this test removes; HOME is pointed there too, so the PowerPoint mirror and the log stay inside it.
Never a real deck, never the network, never Canvas. Run: python3 deck_pair_test.py (prints ALL n OK, exit 0 on pass)."""
import os, sys, re, json, zipfile, tempfile, shutil, subprocess, struct, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp(prefix="deckpairtest.")
os.environ["HOME"] = os.path.join(T, "home"); os.makedirs(os.environ["HOME"])
sys.path.insert(0, HERE)
import deck_pair as d
d.OPEN = set()   # PowerPoint is never asked
fails, passes = [], 0
def check(ok, what):
    global passes
    if ok: passes += 1
    else: fails.append(what); print("FAIL: " + what)

def png(path, w=160, h=90, rgb=(30, 90, 160)):
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    def chunk(t, b): return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))

NSDECL = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
def sp(i, name, x, y, cx, cy, text="", ph="", rot=""):
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr>%s</p:nvPr></p:nvSpPr><p:spPr><a:xfrm%s><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm></p:spPr>'
            '<p:txBody><a:bodyPr/><a:p><a:r><a:t>%s</a:t></a:r></a:p></p:txBody></p:sp>') % (i, name, ph, rot, x, y, cx, cy, text)
def title(i, text, y=365760): return sp(i, "Title %d" % i, 548640, y, 11094415, 868680, text, '<p:ph type="title"/>')
def footer(i): return sp(i, "Text %d" % i, 548640, 6473952, 10180015, 274320, "DAPR 9350 Made Up Class | Made Up Deck footer line")
def table(i, rows=7):
    tr = "".join('<a:tr h="0"><a:tc><a:txBody><a:bodyPr/><a:p><a:r><a:rPr sz="1800"/><a:t>Row %d words</a:t></a:r></a:p></a:txBody><a:tcPr marT="50800" marB="50800"/></a:tc></a:tr>' % k for k in range(rows))
    return ('<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="%d" name="Table 0"/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr><p:xfrm><a:off x="548640" y="1371600"/><a:ext cx="11094415" cy="914400"/></p:xfrm>'
            '<a:graphic><a:graphicData><a:tbl>%s</a:tbl></a:graphicData></a:graphic></p:graphicFrame>') % (i, tr)
def pic(i, rid, name, x, y, cx, cy, alt=""):
    return ('<p:pic><p:nvPicPr><p:cNvPr id="%d" name="%s" descr="%s"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:link="%s"/></p:blipFill>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm></p:spPr></p:pic>') % (i, name, alt, rid, x, y, cx, cy)

def deck(path, slides):
    """slides: [(shapes xml, {rid: target})]"""
    z = zipfile.ZipFile(path, "w")
    ids = "".join('<p:sldId id="%d" r:id="rId%d"/>' % (256 + k, 10 + k) for k in range(len(slides)))
    z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/></Types>')
    z.writestr("ppt/presentation.xml", '<p:presentation %s><p:sldIdLst>%s</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/></p:presentation>' % (NSDECL, ids))
    z.writestr("ppt/_rels/presentation.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>' % "".join(
        '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide%d.xml"/>' % (10 + k, k + 1) for k in range(len(slides))))
    for k, (shapes, rels) in enumerate(slides, 1):
        z.writestr("ppt/slides/slide%d.xml" % k, '<p:sld %s><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>%s</p:spTree></p:cSld></p:sld>' % (NSDECL, shapes))
        z.writestr("ppt/slides/_rels/slide%d.xml.rels" % k, '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdLay" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>%s</Relationships>' % "".join(
            '<Relationship Id="%s" Type="%s" Target="%s" TargetMode="External"/>' % (r, d.REL_IMG, t) for r, t in rels.items()))
    z.close()

try:
    # 1. the xfrm read whatever its attributes and order (rot, flipH, flipV; ext before off; negative values)
    check(d.xfrm_box('<a:xfrm rot="5400000" flipH="1" flipV="1"><a:off x="10" y="20"/><a:ext cx="30" cy="40"/></a:xfrm>') == (10, 20, 30, 40), "an xfrm with rot and flips")
    check(d.xfrm_box('<p:sp><a:xfrm flipH="1"><a:ext cy="4" cx="3"/><a:off y="-2" x="-1"/></a:xfrm></p:sp>') == (-1, -2, 3, 4), "attributes in another order, ext first, negative")
    check(d.xfrm_box('<a:xfrm><a:off x="1" y="2"/><a:ext cx="3" cy="-5"/></a:xfrm>') == (1, 2, 3, -5), "a negative height is read, never a crash")
    check(d.xfrm_box("<p:sp>no box</p:sp>") is None, "no box at all is None")
    # 2. the crash in Adam's card: a text box keeps its place when the new box cannot be read, and never a Python error
    body = title(2, "Console to DAW") + sp(3, "Text 3", 548640, 1600000, 5000000, 3000000, "four words of bullet text here", rot=' rot="60000" flipH="1"')
    out = d.resize_body(body, '<a:xfrm><a:off x="1" y="2"/><a:ext cx="3" cy="-5"/></a:xfrm>', 1234440, keep_y=True)
    check("Text 3" in out, "resize_body with a box it cannot use: no error")
    out = d.resize_body(body, '<a:xfrm><a:off x="548640" y="1600000"/><a:ext cx="4000000" cy="3000000"/></a:xfrm>', 1234440, keep_y=True)
    check(d.xfrm_box(re.search(r"(?s)<p:sp>(?:(?!</p:sp>).)*Text 3.*?</p:sp>", out).group(0))[2] == 4000000, "a rotated, flipped text box gets its new width")
    # 3. the footer line is never the bullets
    check(d.text_body(title(2, "T") + footer(4), 1234440, 6858000) is None, "the footer strip is not the body")
    # 4. a table slide (rows saved with h="0"): drawn height from its rows, the picture never over it
    tb = table(5)
    check(d.table_height(re.search(r"(?s)<p:graphicFrame>.*</p:graphicFrame>", tb).group(0)) > 914400 * 2, "a table's drawn height is more than its frame says")
    P = os.path.join(T, "DAPR-9350--Made_Up", "Module", "Presentations"); os.makedirs(os.path.join(P, "Images"))
    img = os.path.join(T, "new"); os.makedirs(img)
    for n in ("Made_Up-Groups_vs_Buses.png", "Made_Up-Old_Cut.png", "Made_Up-Tonal_Lift.png"): png(os.path.join(P, "Images", n))
    png(os.path.join(img, "Console_Path.png"), rgb=(200, 40, 40)); png(os.path.join(img, "Made_Up-Tonal_Lift.png"), rgb=(10, 200, 10))
    png(os.path.join(img, "Groups_versus_Buses.png"), rgb=(90, 90, 10)); png(os.path.join(img, "Bright_Shelf.png"), rgb=(1, 2, 3))
    L = os.path.join(P, "Made_Up-Linked.pptx")
    slides = [
        (title(2, "Made Up Deck"), {}),                                                                   # 1
        (title(2, "Console to DAW") + tb + footer(4), {}),                                                # 2: a table, nothing linked
        (title(2, "Groups vs Buses") + sp(3, "Text 3", 548640, 1600000, 11000000, 4000000, "groups and buses differ in these many ways") + footer(4), {}),  # 3
        (title(2, "Groups vs Buses") + pic(5, "rIdLk1", "Picture 5", 1000000, 1500000, 9000000, 4600000) + footer(4), {"rIdLk1": "Images/Made_Up-Groups_vs_Buses.png"}),  # 4
        (title(2, "EQ Moves") + pic(5, "rIdLk1", "Picture 5", 600000, 4800000, 3000000, 1200000, "a narrow cut") + pic(6, "rIdLk2", "Picture 6", 7000000, 4800000, 3000000, 1200000, "a broad lift")
         + footer(4), {"rIdLk1": "Images/Made_Up-Old_Cut.png", "rIdLk2": "Images/Made_Up-Tonal_Lift.png"}),   # 5
        (sp(3, "Text 0", 548640, 2103120, 11094415, 365760, "Section") + title(2, "Delay Timing and Modulation", y=2560320), {}),   # 6: a section title slide
    ]
    deck(L, slides)
    def spec(slide, layout, src, subject, find=True):
        return {"slide": slide, "layout": layout, "replace_body": False, "trim": False, "find_slide": find, "pictures": [{"src": src, "subject": subject, "title": "", "alt": "made up"}]}
    r = d.add_pictures(L, spec(2, "side", os.path.join(img, "Console_Path.png"), "Console_Path"), build=False)
    check("no room" in r.get("error", "") and "Table 0" in r["error"], "side on the table slide: refused, it would cover the table: %s" % r)
    r = d.add_pictures(L, spec(2, "below", os.path.join(img, "Console_Path.png"), "Console_Path"), build=False)
    check(r.get("slide") == 2 and not r.get("error"), "below on the table slide: placed: %s" % r)
    _, data = d.read(L); s2 = data[d.slide_order(data)[1][1]].decode("utf-8")
    pb = d.xfrm_box(re.findall(r"(?s)<p:pic>.*?</p:pic>", s2)[-1])
    check(pb and pb[1] >= 1371600 + d.table_height(tb), "the picture sits under the table's drawn bottom: %s" % (pb,))
    check(any(f.startswith("Made_Up-Linked (before pictures") for f in os.listdir(os.path.join(P, "Archive"))), "the deck went to Archive first")
    check(any("before pictures" in a for a in d.ARCHIVED), "and addpics records its Archive copy for the failure words")
    # 5. a picture the deck already shows: done, nothing written
    before = open(L, "rb").read()
    r = d.add_pictures(L, spec(3, "side", os.path.join(P, "Images", "Made_Up-Groups_vs_Buses.png"), "Groups_vs_Buses"), build=False)
    check(r.get("already_on") == [4] and open(L, "rb").read() == before, "already on slide 4: nothing written: %s" % r)
    r = d.place(L, 3, os.path.join(P, "Images", "Made_Up-Groups_vs_Buses.png"))
    check(r.get("already_on") == [4] and open(L, "rb").read() == before, "place: already shown, nothing written: %s" % r)
    r = d.picture_slide(L, 3, {"src": os.path.join(P, "Images", "Made_Up-Groups_vs_Buses.png"), "subject": "Groups_vs_Buses", "alt": "x"}, build=False)
    check(r.get("already_on") == [4], "picslide: already shown: %s" % r)
    # 6. two pictures on the slide: the clear winner, else the card
    _, data = d.read(L); body5 = data[d.slide_order(data)[4][1]].decode("utf-8")
    links = [(r_, re.search(r'Target="([^"]+)"', r_).group(1)) for r_ in re.findall(r"<Relationship [^>]*/>", data[d.rels_name(d.slide_order(data)[4][1])].decode("utf-8"))]
    w, why = d.pick_replaced(L, body5, links, os.path.join(img, "Made_Up-Tonal_Lift.png"))
    check(w and w[1].endswith("Made_Up-Tonal_Lift.png") and "own name" in why, "rule 1: the picture with the new one's own name")
    w, why = d.pick_replaced(L, body5, links, os.path.join(img, "Bright_Shelf.png"), replaces="Old_Cut.png")
    check(w and w[1].endswith("Made_Up-Old_Cut.png") and "brief" in why, "rule 2: the one the brief says it replaces")
    w, why = d.pick_replaced(L, body5, links, os.path.join(img, "Bright_Shelf.png"), words="a broad tonal lift")
    check(w and w[1].endswith("Made_Up-Tonal_Lift.png") and "words" in why, "rule 3: the most shared words (file name and alt text): %s" % why)
    w, why = d.pick_replaced(L, body5, links, os.path.join(img, "Bright_Shelf.png"), words="a shelf")
    check(w is None and "no clear winner" in why, "no clear winner: none chosen")
    r = d.place(L, 5, os.path.join(img, "Bright_Shelf.png"), words="a shelf")
    check("2 pictures that could be the one" in r.get("error", ""), "place with no clear winner keeps the card's words: %s" % r)
    # 6b. the reader's findings: an older app (no --words) keeps its Choose card; a rule's pick archives first
    w, why = d.pick_replaced(L, body5, links, os.path.join(img, "Bright_Shelf.png"), words="")
    check(w is None, "no --words: the shared words rule never picks (an older app keeps its Choose card)")
    arch = os.path.join(P, "Archive"); n0 = len(os.listdir(arch))
    r = d.place(L, 5, os.path.join(img, "Made_Up-Tonal_Lift.png"))
    check(r.get("chosen_by") and r.get("archived") and os.path.exists(r["archived"]) and len(os.listdir(arch)) == n0 + 1, "a picture the app picked: the deck went to Archive before it was written: %s" % r.get("archived"))
    check("before replacing a picture" in os.path.basename(r.get("archived") or ""), "the Archive copy says why")
    d.WROTE[:] = []; d.ARCHIVED[:] = []
    check("left as it was" in d.plain_failure([], None), "a failure before any write says the deck was left as it was")
    d.WROTE.append(L); d.ARCHIVED.append("x")
    check("may have changed" in d.plain_failure([], None) and "Archive" in d.plain_failure([], None), "a failure after a write says the deck may have changed and where its copy is")
    d.WROTE[:] = []; d.ARCHIVED[:] = []
    # content_bottom: a side bar from the top of the slide never pushes the picture down
    bar = sp(9, "Side Bar", 0, 0, 260000, 6858000)
    check(d.content_bottom(bar + title(2, "T"), 12192000, 6858000, 1300000) == 0, "a full height side bar is not content the picture goes under")
    # already_on: the same picture far off on an unrelated slide is not this one placed
    _, dd = d.read(L)
    check(d.already_on(dd, L, os.path.join(P, "Images", "Made_Up-Groups_vs_Buses.png"), near=3) == [4], "near: one slide on, counted")
    check(d.already_on(dd, L, os.path.join(P, "Images", "Made_Up-Groups_vs_Buses.png"), near=1) == [4], "far, but its title holds every word of the name: counted")
    check(d.already_on(dd, L, os.path.join(P, "Images", "Made_Up-Old_Cut.png"), near=1) == [], "far and an unrelated title: not counted")
    # picture_slide keeps a title in the top quarter (PowerPoint's own title ends at 0.246 of the height)
    deck(os.path.join(P, "Tall_Title-Linked.pptx"), [(sp(2, "Title 2", 548640, 457200, 11094415, 1230000, "A Tall Title", '<p:ph type="title"/>') + sp(3, "Text 3", 548640, 1800000, 11000000, 4000000, "lots of words here in a body"), {})])
    r = d.picture_slide(os.path.join(P, "Tall_Title-Linked.pptx"), 1, {"src": os.path.join(img, "Bright_Shelf.png"), "subject": "Bright_Shelf", "alt": "x"}, build=False)
    check(r.get("new_slide") == 2, "an ordinary slide with a tall title gets its picture slide: %s" % r)
    _, dt = d.read(os.path.join(P, "Tall_Title-Linked.pptx"))
    check(d.slide_title(dt[d.slide_order(dt)[1][1]].decode()) == "A Tall Title", "and the picture slide carries the title")
    # undo of a picture slide: only the slide that shows the named picture comes out
    TT = os.path.join(P, "Tall_Title-Linked.pptx")
    r = d.remove_picture_slide(TT, 2, build=False, subject="Other_Picture")
    check("left in" in r.get("error", "") and len(d.slide_order(d.read(TT)[1])) == 2, "unpicslide naming another picture: refused, the slide stays: %s" % r)
    r = d.remove_picture_slide(TT, 2, build=False, subject="Bright_Shelf")
    check(not r.get("error") and len(d.slide_order(d.read(TT)[1])) == 1, "unpicslide naming its own picture: taken out: %s" % r)
    # 7. a stale slide number follows the slide's title
    check(d.find_slide(d.read(L)[1], 2, "Groups_versus_Buses") == 3, "slide 2's title shares nothing with Groups versus Buses: slide 3, the first of the two")
    check(d.find_slide(d.read(L)[1], 3, "Groups_versus_Buses") == 3, "a slide whose title fits stays")
    check(d.find_slide(d.read(L)[1], 2, "Bright_Shelf") == 2, "no title fits: the slide stays")
    # 8. a section title slide never gets a picture slide with no title
    r = d.picture_slide(L, 6, {"src": os.path.join(img, "Bright_Shelf.png"), "subject": "Bright_Shelf", "alt": "x"}, build=False)
    check("section title slide" in r.get("error", "") and "has no room" in r["error"], "picslide after a section title slide: refused: %s" % r)
    r = d.add_pictures(L, spec(6, "side", os.path.join(img, "Bright_Shelf.png"), "Bright_Shelf", find=False), build=False)
    check("section title slide" in r.get("error", ""), "a section title slide never gets a picture beside its words: %s" % r)
    # 9. find_deck: plain words in one class's decks only
    f = d.find_deck(os.path.join(T, "DAPR-9350--Made_Up"), "Groups vs Buses drum faders")
    check(f["clear"] and f["best"][0]["slide"] == 3, "finddeck: one clear slide: %s" % f)
    f = d.find_deck(os.path.join(T, "DAPR-9350--Made_Up"), "Pianissimo and Fortissimo string quartet")
    check(not f["clear"], "finddeck: no clear slide for words the decks do not have")
    # 10. the command line never prints a Python error: one plain sentence, the whole of it in the log
    bad = os.path.join(T, "bad.json"); open(bad, "w").write("{ not json")
    p = subprocess.run([sys.executable, os.path.join(HERE, "deck_pair.py"), "addpics", L, bad], capture_output=True, text=True, env=dict(os.environ))
    out = json.loads(p.stdout)[0] if p.stdout.strip().startswith("[") else {}
    check(p.returncode == 0 and "Traceback" not in p.stdout + p.stderr and out.get("error", "").startswith("the deck tool hit a problem"), "a Python error comes back as one sentence: %r" % p.stdout[:200])
    log = os.path.join(os.environ["HOME"], "Library/Logs/Canvas Builder/deck_pair errors.log")
    check(os.path.exists(log) and "Traceback" in open(log).read(), "and the traceback is in the log")
finally:
    shutil.rmtree(T, ignore_errors=True)
print("ALL %d OK" % passes if not fails else "%d FAILED of %d" % (len(fails), passes + len(fails)))
sys.exit(1 if fails else 0)
