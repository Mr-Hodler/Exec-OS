"""Visual review: every screen photographed for a model with vision, and the proof that every screen was looked at.
The automatic checks being green does not close a round: this pass does, and it is not a sample.
  shots   every view the config asks for (viewport x theme x language x role x route x state fixture), full page,
          plus the same screen at 200 percent zoom for the viewports that are not phones; writes review.json with
          every checklist item of every screen still open
  check   every screen has "yes" or "no" on every item, and every "no" has its note: the review is complete.
          A "no" is a finding for the report; an open item is a FAIL here
The checklist (the item ids below) is written in references/visual-review.md and is read against the project's
design system, the file named in visual_review.design_system. Read only.
Config, block "visual_review", optional: out ("visual-review"), design_system (the project's file), zoom (true).
  KIT_CONFIG=kit.config.json python3 visual_review.py shots | check"""
import asyncio, json, os, re, sys
from playwright.async_api import async_playwright
from _common import C, launch, Egress
from _visual import VIEWPORTS, Tally, each_view

V = C.get("visual_review") or {}
OUT = V.get("out", "visual-review")
ITEMS = ("first_impression", "hierarchy", "spacing", "alignment", "accent", "states", "first_screen", "keyboard", "focus", "zoom")

def slug(text): return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "root"

async def shots():
    t = Tally("visual review"); eg = Egress(nav_only=True); screens = []; os.makedirs(OUT, exist_ok=True)
    zoomed = {f"{n}@200": {**vp, "width": vp["width"] // 2, "height": vp["height"] // 2, "scale": 2} for n, vp in VIEWPORTS.items() if not vp.get("mobile")} if V.get("zoom", True) else {}
    async with async_playwright() as p:
        b = await launch(p)
        async for v in each_view(b, eg, t, themes=True, languages=True, viewports={**VIEWPORTS, **zoomed}):
            if "@200" in v["viewport"]:   # the zoomed shot belongs to the screen it enlarges
                for s in screens:
                    if s["screen"] == v["label"].replace("@200", "", 1):
                        s["zoom_image"] = s["image"].replace(".png", "-zoom200.png"); await v["pg"].screenshot(path=os.path.join(OUT, s["zoom_image"]), full_page=True, animations="disabled")
                continue
            name = f"{len(screens) + 1:03d}-{slug(v['label'])}.png"; await v["pg"].screenshot(path=os.path.join(OUT, name), full_page=True, animations="disabled")
            screens.append({"screen": v["label"], "image": name, "zoom_image": "", "answers": {i: None for i in ITEMS}, "notes": {}})
            t.ok(f"{v['label']}: {os.path.join(OUT, name)}")
        await b.close()
    json.dump({"design_system": V.get("design_system", ""), "items": ITEMS, "screens": screens}, open(os.path.join(OUT, "review.json"), "w"), indent=1)
    print(f"review.json: {len(screens)} screens, {len(ITEMS)} items each, all open" + ("" if V.get("design_system") else "; note: no visual_review.design_system in the config, the checklist is read without the project's rules"))
    eg.report(); return t.done()

def check():
    path = os.path.join(OUT, "review.json")
    if not os.path.isfile(path): print(f"FAIL no {path}: run shots first"); return False
    screens = json.load(open(path))["screens"]; bad = no = 0
    for s in screens:
        for i in ITEMS:
            a = s["answers"].get(i)
            if a not in ("yes", "no"): bad += 1; print(f"FAIL {s['screen']}: {i} not answered")
            elif a == "no":
                no += 1
                if not str(s.get("notes", {}).get(i, "")).strip(): bad += 1; print(f"FAIL {s['screen']}: {i} is no, with no note saying what is wrong")
                else: print(f"no   {s['screen']}: {i}: {s['notes'][i]}")
    print(f"visual review: screens {len(screens)} · items {len(screens) * len(ITEMS)} · answered {len(screens) * len(ITEMS) - sum(s['answers'].get(i) not in ('yes', 'no') for s in screens for i in ITEMS)} · no {no}")
    return bool(screens) and not bad

if sys.argv[1:] not in (["shots"], ["check"]): sys.exit(__doc__)
sys.exit(0 if (asyncio.run(shots()) if sys.argv[1] == "shots" else check()) else 1)
