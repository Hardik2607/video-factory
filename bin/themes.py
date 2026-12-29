"""Visual themes for build_video.py. Pick with "theme": "<name>" in script.json (default: ledger).
Keys: bg page · g accent · b second accent · r alert · t text · m muted · on text-on-accent · line borders · panel card bg ·
track bar track · grid page pattern (CSS background) · stage presenter bubble bg · glow ring glow · capsh caption shadow ·
head/num/body font stacks · numfam (font family name for SVG text) · extra (theme-only CSS).
"""
THEMES = {
    "ledger": dict(
        bg="#0a0e14", g="#37e0a0", b="#5cc8ff", r="#ff5c5c", t="#e8edf2", m="#8b98a5", on="#0a0e14",
        line="#263241", panel="#121a24", track="#141b24", card="#f4efe6",
        grid="background-image:linear-gradient(to right,rgba(55,224,160,.06) 2px,transparent 2px),linear-gradient(to bottom,rgba(55,224,160,.06) 2px,transparent 2px);background-size:180px 180px",
        stage="radial-gradient(circle at 50% 40%,#1f3a33,#0f1720 70%)", glow="rgba(55,224,160,.25)",
        capsh="0 4px 0 #000,0 0 18px #000",
        head="Oswald,Inter,sans-serif", num="'JetBrains Mono',monospace", body="Inter,sans-serif", numfam="JetBrains Mono",
        extra=""),
    "paper": dict(
        bg="#f4ecdc", g="#ff5a1f", b="#2457d6", r="#e0245e", t="#16130f", m="#6b6257", on="#fffaf0",
        line="#16130f", panel="#fffaf0", track="#e6dccb", card="#fffaf0",
        grid="background-image:linear-gradient(to bottom,rgba(36,87,214,.13) 2px,transparent 2px);background-size:100% 64px;background-position:0 30px",
        stage="radial-gradient(circle at 50% 40%,#ffffff,#efe5d2 75%)", glow="rgba(22,19,15,.0)",
        capsh="0 0 0 #fff,0 3px 0 #fffaf0,0 0 14px #f4ecdc",
        head="'Archivo Black',Inter,sans-serif", num="'Space Mono',monospace", body="Inter,sans-serif", numfam="Space Mono", hscale=0.88,
        extra=""".card,.chat,.doc,.news{{border:4px solid #16130f !important;box-shadow:10px 10px 0 #16130f !important;border-radius:18px !important}}
.track{{border:3px solid #16130f}} .fill{{border-right:3px solid #16130f}} #stage{{border-color:#16130f !important;box-shadow:8px 8px 0 #16130f !important}}
.chip{{background:#fffaf0;border-color:#16130f !important}} .delta,.follow{{box-shadow:6px 6px 0 #16130f}}
#mark{{color:#16130f !important}} .kl,.vh,.clab{{letter-spacing:0 !important}}"""),
    "neon": dict(
        bg="#07041a", g="#ff3df2", b="#2de2ff", r="#ffd23f", t="#f5f3ff", m="#9b93c9", on="#07041a",
        line="#3a2a6e", panel="#130c33", track="#1b1244", card="#f4efe6",
        grid="background-image:radial-gradient(circle at 50% 30%,rgba(255,61,242,.18),transparent 55%),linear-gradient(to right,rgba(45,226,255,.07) 2px,transparent 2px),linear-gradient(to bottom,rgba(45,226,255,.07) 2px,transparent 2px);background-size:100% 100%,120px 120px,120px 120px",
        stage="radial-gradient(circle at 50% 40%,#3a1d6e,#0d0726 72%)", glow="rgba(255,61,242,.55)",
        capsh="0 0 12px rgba(255,61,242,.9),0 4px 0 #000",
        head="'League Gothic',Oswald,sans-serif", num="'IBM Plex Mono',monospace", body="Inter,sans-serif", numfam="IBM Plex Mono", hscale=1.4,
        extra=""".num,.cnum,.cb{{text-shadow:0 0 24px currentColor,0 0 60px currentColor}} .fill{{box-shadow:0 0 24px currentColor}}
.kl,.vh,.clab,.cap{{letter-spacing:2px}} .card{{box-shadow:0 0 30px rgba(45,226,255,.15) inset}}"""),
    "editorial": dict(
        bg="#f6f2ea", g="#b3122e", b="#1f3b63", r="#b3122e", t="#141414", m="#6f6a62", on="#f6f2ea",
        line="#141414", panel="#fffdf8", track="#e4ddd0", card="#fffdf8",
        grid="background-image:linear-gradient(to bottom,#141414 3px,transparent 3px),linear-gradient(to bottom,#141414 1px,transparent 1px);background-size:100% 100%,100% 100%;background-position:0 280px,0 292px;background-repeat:no-repeat",
        stage="radial-gradient(circle at 50% 40%,#ffffff,#ece5d8 75%)", glow="rgba(0,0,0,.0)",
        capsh="0 0 10px #f6f2ea,0 2px 0 #f6f2ea",
        head="'Playfair Display',Georgia,serif", num="'IBM Plex Mono',monospace", body="Inter,sans-serif", numfam="IBM Plex Mono",
        extra=""".card{{border-radius:4px !important;border:2px solid #141414 !important;border-top:10px solid #b3122e !important}}
.chip{{border-radius:2px !important;border-color:#141414 !important;color:#141414 !important}} .kl,.vh,.tt{{font-style:italic;letter-spacing:0 !important}}
#stage{{border-color:#141414 !important}} .track,.fill{{border-radius:2px !important}} .cap{{text-transform:none !important;font-family:'Playfair Display',serif;font-style:italic}}"""),
    "sketch": dict(
        bg="#f6f1e5", g="#2b59c3", b="#7a8597", r="#d93a2b", t="#1f1d1a", m="#7b7366", on="#fffdf6",
        line="#1f1d1a", panel="#fffdf6", track="#e9e1cf", card="#fffdf6",
        grid="background-color:#f6f1e5;background-image:url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='400' height='400'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' seed='4'/><feColorMatrix values='0 0 0 0 .35  0 0 0 0 .3  0 0 0 0 .22  0 0 0 .09 0'/></filter><rect width='400' height='400' filter='url(%23n)'/></svg>\")",
        stage="radial-gradient(circle at 50% 40%,#fffdf6,#efe7d6 75%)", glow="rgba(0,0,0,0)",
        capsh="0 0 8px #f6f1e5,0 0 16px #f6f1e5,0 3px 0 #f6f1e5",
        head="'Kalam',cursive", num="'Kalam',cursive", body="'Patrick Hand',cursive", numfam="Kalam", hscale=1.05,
        fonts=[("Kalam", "Kalam-Bold.ttf"), ("Patrick Hand", "PatrickHand-Regular.ttf")],
        rough=True,
        extra=""".scene{{filter:url(#rough)}} #stage{{border:6px solid #1f1d1a !important;box-shadow:none !important}}
.card,.chat,.doc,.news{{border:4px solid #1f1d1a !important;box-shadow:none !important;border-radius:22px 14px 26px 12px !important}}
.track{{border:3px solid #1f1d1a;border-radius:14px 8px 16px 6px !important;background:transparent !important}} .fill{{border-radius:10px 4px 12px 6px !important}}
.chip{{background:transparent;border:3px dashed #7b7366 !important;font-family:'Patrick Hand',cursive !important;font-size:32px !important}}
.delta{{background:transparent !important;color:#d93a2b !important;border:5px solid #d93a2b;transform:rotate(-4deg)}}
.follow{{background:transparent !important;color:#2b59c3 !important;border:5px solid #2b59c3}}
#mark{{font-family:'Kalam',cursive !important;letter-spacing:.06em !important}} .kl,.vh,.clab{{letter-spacing:0 !important}}
.cap{{font-family:'Kalam',cursive;text-transform:none !important;color:#1f1d1a}}"""),
}


def get(name):
    if name not in THEMES:
        raise SystemExit(f"unknown theme {name!r}; choose one of {', '.join(THEMES)}")
    th = dict(THEMES[name])
    th["extra"] = th["extra"].replace("{{", "{").replace("}}", "}")
    th["name"] = name
    return th
