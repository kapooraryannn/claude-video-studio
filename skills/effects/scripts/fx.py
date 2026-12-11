#!/usr/bin/env python3
"""14 one-command effect styles for one talking-head clip. Each style is its own HyperFrames project.

fx.py <style> --cam cam_full.mp4 [--fg cam_fg.webm] --words words.json --t0 3.9 --dur 4 --out out.mp4 [--audio voice.mp4]
styles: glass-widgets documentary orbit split spotlight checklist timeline
        phone-mockup paper-cut zoom-through magazine polaroid glitch kinetic-type   ("all" renders every style)

cam_full.mp4  1080x1920 tight cut, silent is fine.  cam_fg.webm  the cut-out (alpha); needed by documentary, orbit,
              spotlight, paper-cut, magazine, kinetic-type.
words.json    word-timed transcript on the cut's clock: creator-setup's stt.py output, or [[start, end, word], ...].
--audio       file carrying the voice on the same clock (default: none).   --images  folder of pictures for orbit.
Brand (name, handle, accent, background, off-white, fonts) comes from ~/.claude/creator-profile/profile.json,
filled once by the creator-setup skill. The fonts shipped in ../assets/fonts are used when the profile has none.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys
HF = "hyperframes@0.8.140"
PDIR = os.path.expanduser(os.environ.get("CREATOR_PROFILE_DIR", "~/.claude/creator-profile"))
SKILL_FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts")
WORK = os.path.expanduser(os.environ.get("FX_WORK_DIR", "~/videos"))
STYLES = ["glass-widgets", "documentary", "orbit", "split", "spotlight", "checklist", "timeline",
          "phone-mockup", "paper-cut", "zoom-through", "magazine", "polaroid", "glitch", "kinetic-type"]
try: P = json.load(open(f"{PDIR}/profile.json"))
except (OSError, ValueError): P = {}
ACC, BG, CREAM = P.get("accent") or "#C1121F", P.get("bg") or "#1C1412", P.get("paper") or "#FFF6E8"
HANDLE = P.get("handle") or "@yourhandle"
NAME = (P.get("creator_name") or P.get("brand_name") or "Your Name").upper()
# font roles -> the profile's font files (copied in by creator-setup), else the shipped defaults
FONT_ROLES = {"main-bold.ttf": "font_main_bold", "main-regular.ttf": "font_main_regular",
              "caption.ttf": "font_caption", "accent.ttf": "font_accent"}

def rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def mix(h, to, k): return "#%02x%02x%02x" % tuple(round(c + (t - c) * k) for c, t in zip(rgb(h), to))
LIGHT, GLOW = mix(ACC, (255, 255, 255), .45), mix(ACC, (0, 0, 0), .55)   # the template's pink and dark-cherry tints
# the template was drawn in a cherry / espresso palette: these swaps put the creator's colours in its place
TINTS = {"#ff8a92": LIGHT, "#ff6b74": LIGHT, "#5a1418": GLOW, "#1C1412": BG,
         "rgba(193,18,31,": "rgba(%d,%d,%d," % rgb(ACC), "rgba(255,60,75,": "rgba(%d,%d,%d," % rgb(LIGHT),
         "rgba(28,20,18,": "rgba(%d,%d,%d," % rgb(BG)}

def stage_fonts(dst):
    os.makedirs(dst, exist_ok=True)
    for name, key in FONT_ROLES.items():
        v = P.get(key); f = v.get("file") if isinstance(v, dict) else None
        p = f if f and os.path.isabs(f) else f"{PDIR}/assets/fonts/{f}" if f else None
        shutil.copy2(p if p and os.path.exists(p) else f"{SKILL_FONTS}/{name}", f"{dst}/{name}")

def sh(*a, **k): return subprocess.run(a, check=True, **k)

def words_in(path, t0, dur):
    W = json.load(open(path)); out = []
    if isinstance(W, dict): W = [w for w in W.get("words", []) if w.get("type", "word") == "word"]
    for w in W:
        s, e, t = (w[0], w[1], w[2]) if isinstance(w, list) else (w["start"], w["end"], w.get("text") or w.get("word"))
        if e > t0 and s < t0 + dur: out.append([round(max(0, s - t0), 3), round(min(dur, e - t0), 3), t.strip()])
    return out

def phrases(ws, n=3):
    """group words into 1-3 word captions, punctuation stripped, holding to the next start"""
    out, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) == n or re.search(r"[.,!?]$", w[2]): out.append(cur); cur = []
    if cur: out.append(cur)
    res = []
    for i, g in enumerate(out):
        end = out[i + 1][0][0] if i + 1 < len(out) else g[-1][1] + 0.3
        res.append([g[0][0], end, re.sub(r"[.,!?]", "", " ".join(x[2] for x in g))])
    return res

HEAD = """<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script><style>
@font-face{font-family:IB;src:url("assets/fonts/main-bold.ttf")}
@font-face{font-family:IS;src:url("assets/fonts/caption.ttf")}
@font-face{font-family:IBo;src:url("assets/fonts/main-regular.ttf")}
@font-face{font-family:CG;src:url("assets/fonts/accent.ttf")}
body{margin:0;background:#000}
#root{position:relative;width:1080px;height:1920px;overflow:hidden;background:@@BG@@;font-family:IS,sans-serif;color:#fff}
#root video{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;display:block}
.abs{position:absolute}
.cap{position:absolute;inset:0;z-index:40;pointer-events:none}
.cap span{position:absolute;left:60px;right:60px;top:1240px;text-align:center;font-family:IS;font-size:62px;letter-spacing:-.05em;line-height:1;color:#fff;text-shadow:0 3px 16px rgba(0,0,0,.75)}
.glass{background:linear-gradient(135deg,rgba(40,28,25,.62),rgba(28,20,18,.42));border:1.5px solid rgba(255,255,255,.45);box-shadow:0 20px 60px rgba(0,0,0,.35),inset 0 1px 0 rgba(255,255,255,.6);backdrop-filter:blur(26px) saturate(1.4);-webkit-backdrop-filter:blur(26px) saturate(1.4);border-radius:36px}
@@CSS@@
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="@@DUR@@" data-fps="30">
@@BODY@@
</div>
<script>
window.__timelines=window.__timelines||{};const tl=gsap.timeline({paused:true});
@@JS@@
window.__timelines["main"]=tl;
</script></body></html>"""

def vid(id_, src, dur, z, track, extra=""):
    return f'<video id="{id_}" src="{src}" muted playsinline data-start="0" data-duration="{dur}" data-track-index="{track}" style="z-index:{z};{extra}"></video>'

def caps(ph, dur, top=1240, cls=""):
    h, js = [], []
    for i, (s, e, t) in enumerate(ph):
        e = min(e, dur)
        h.append(f'<div class="clip cap {cls}" data-start="{s:.3f}" data-duration="{max(.05, e - s):.3f}" data-track-index="{30 + i % 2}"><span style="top:{top}px">{t}</span></div>')
    return "\n".join(h)

# ---------------------------------------------------------------- styles
def glass_widgets(a):
    css = """#vFull{z-index:1}
.w{position:absolute;z-index:5;opacity:0;color:#1C1412}
#wStat{left:56px;top:330px;width:330px;height:300px;padding:26px 28px;box-sizing:border-box}
#wStat .k{font-family:IB;font-size:92px;letter-spacing:-.05em;line-height:1;color:#fff;text-shadow:0 2px 12px rgba(0,0,0,.25)}
#wStat .l{font-family:IBo;font-size:24px;color:rgba(255,255,255,.85);margin-top:4px}
#wStat .bars{display:flex;align-items:flex-end;gap:10px;height:110px;margin-top:18px}
#wStat .bars i{display:block;width:30px;border-radius:8px;background:@@ACC@@;transform-origin:bottom}
#wRing{right:60px;top:560px;width:220px;height:220px;border-radius:50%;display:flex;align-items:center;justify-content:center}
#wRing svg{position:absolute;inset:14px}
#wRing b{font-family:IB;font-size:64px;color:#fff;letter-spacing:-.04em}
#wProg{right:60px;top:330px;width:400px;height:190px;padding:24px 28px;box-sizing:border-box;color:#fff}
#wProg .t{font-family:IBo;font-size:26px;display:flex;justify-content:space-between}
#wProg .bar{height:16px;border-radius:9px;background:rgba(255,255,255,.3);margin-top:22px;overflow:hidden}
#wProg .bar i{display:block;height:100%;width:100%;background:#fff;transform-origin:left;transform:scaleX(0)}
#wProg .s{font-size:22px;opacity:.85;margin-top:16px}
#wPill{left:50%;top:1520px;transform:translateX(-50%);padding:22px 40px;border-radius:999px;font-family:IBo;font-size:38px;color:#fff;white-space:nowrap}
#wPill em{font-family:CG;font-style:normal;font-size:56px;color:#ff8a92}
#wDay{left:56px;top:1080px;width:170px;height:170px;border-radius:44px;text-align:center;color:#fff;padding-top:24px;box-sizing:border-box}
#wDay .k{font-family:IB;font-size:80px;line-height:1}#wDay .l{font-family:IBo;font-size:22px;opacity:.85}"""
    bars = "".join(f'<i style="height:{h}%"></i>' for h in (34, 52, 41, 70, 88, 100))
    body = f"""{vid('vFull', 'assets/cam.mp4', a.dur, 1, 1)}
<div id="wStat" class="w glass"><div class="k" id="cnt">0</div><div class="l">reels planned</div><div class="bars">{bars}</div></div>
<div id="wProg" class="w glass"><div class="t"><span>Rendering</span><span id="pc">0%</span></div><div class="bar"><i id="pb"></i></div><div class="s">Your reel · 1080×1920</div></div>
<div id="wRing" class="w glass"><svg viewBox="0 0 192 192"><circle cx="96" cy="96" r="84" fill="none" stroke="rgba(255,255,255,.3)" stroke-width="12"/><circle id="ring" cx="96" cy="96" r="84" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" stroke-dasharray="528" stroke-dashoffset="528" transform="rotate(-90 96 96)"/></svg><b>4K</b></div>
<div id="wDay" class="w glass"><div class="k">{a.day}</div><div class="l">DAY</div></div>
<div id="wPill" class="w glass">Edited by <em>Claude</em></div>"""
    js = """const pop=(s,t)=>tl.fromTo(s,{opacity:0,scale:.6,filter:'blur(14px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:.45,ease:'back.out(1.7)'},t);
pop('#wStat',.15);pop('#wProg',.45);pop('#wRing',.75);pop('#wDay',1.05);
tl.fromTo('#wPill',{opacity:0,y:40,filter:'blur(14px)'},{opacity:1,y:0,filter:'blur(0px)',duration:.5,ease:'power3.out'},1.3);
tl.from('#wStat .bars i',{scaleY:0,duration:.5,stagger:.06,ease:'power3.out'},.4);
const c={v:0};tl.to(c,{v:67,duration:1.4,ease:'power2.out',onUpdate:()=>{document.getElementById('cnt').textContent=Math.round(c.v)}},.3);
const p={v:0};tl.to(p,{v:100,duration:DUR-1.2,ease:'none',onUpdate:()=>{document.getElementById('pc').textContent=Math.round(p.v)+'%';document.getElementById('pb').style.transform='scaleX('+p.v/100+')'}},.6);
tl.to('#ring',{attr:{'stroke-dashoffset':0},duration:1.2,ease:'power2.inOut'},.9);
tl.to(['#wStat','#wRing','#wProg','#wDay'],{y:'-=14',duration:DUR,ease:'sine.inOut'},0);""".replace("DUR", str(a.dur))
    return css, body + caps(a.ph, a.dur, 1360), js

def documentary(a):
    css = f"""#vFull{{z-index:1;filter:saturate(.75) contrast(1.12) brightness(.72)}}
#wash{{position:absolute;inset:0;z-index:2;background:radial-gradient(120% 70% at 20% 60%,rgba(193,18,31,.55),rgba(28,20,18,.0) 60%),linear-gradient(180deg,rgba(0,0,0,.55),rgba(0,0,0,0) 30%,rgba(0,0,0,0) 70%,rgba(0,0,0,.7))}}
#title{{position:absolute;z-index:5;left:70px;top:205px;font-family:IB;font-size:118px;line-height:.9;letter-spacing:-.05em;color:{CREAM};text-transform:uppercase}}
#title em{{font-family:CG;font-style:normal;text-transform:none;color:#ff8a92;letter-spacing:-.02em;font-size:136px}}
#vFg{{z-index:4;filter:saturate(.75) contrast(1.12) brightness(.8)}}
.bar{{position:absolute;left:0;right:0;height:150px;background:#000;z-index:6}}
#lt{{position:absolute;z-index:7;left:70px;top:1500px;opacity:0}}
#lt .n{{display:inline-block;background:{ACC};color:#fff;font-family:IB;font-size:44px;letter-spacing:.02em;padding:12px 22px}}
#lt .h{{font-family:IBo;font-size:30px;color:{CREAM};margin-top:12px;opacity:.9}}
#kick{{position:absolute;z-index:7;left:70px;top:170px;font-family:IBo;font-size:24px;letter-spacing:.24em;color:{CREAM};opacity:.85}}
#follow{{position:absolute;z-index:8;right:110px;top:1080px;background:#0095F6;color:#fff;font-family:IBo;font-size:44px;padding:20px 54px;border-radius:18px;opacity:0}}
#cur{{position:absolute;z-index:9;right:70px;top:1150px;width:70px;opacity:0}}"""
    body = f"""{vid('vFull', 'assets/cam.mp4', a.dur, 1, 1)}<div id="wash"></div>
<div id="kick">AN AI SERIES · DAILY</div>
<div id="title"><div class="tl">One clip.</div><div class="tl"><em>Seven</em> looks.</div></div>
{vid('vFg', 'assets/fg.webm', a.dur, 4, 2)}
<div class="bar" style="top:0" id="b1"></div><div class="bar" style="bottom:0" id="b2"></div>
<div id="lt"><div class="n">{NAME}</div><div class="h">{HANDLE}</div></div>
<div id="follow">Follow</div>
<svg id="cur" viewBox="0 0 24 24"><path d="M4 2l15 9-6.5 1.5L16 20l-3 1.5-3.5-7.5L4 19z" fill="#fff" stroke="#000" stroke-width="1.2"/></svg>"""
    js = f"""tl.from('#b1',{{y:-150,duration:.6,ease:'power3.out'}},0);tl.from('#b2',{{y:150,duration:.6,ease:'power3.out'}},0);
tl.from('#kick',{{opacity:0,duration:.4}},.2);
tl.from('#title .tl',{{yPercent:100,opacity:0,duration:.6,stagger:.25,ease:'power4.out'}},.3);
tl.fromTo('#lt',{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.5,ease:'power3.out'}},1.0);
tl.fromTo('#follow',{{opacity:0,scale:.7}},{{opacity:1,scale:1,duration:.35,ease:'back.out(2)'}},{a.dur * .55:.2f});
tl.fromTo('#cur',{{opacity:0,x:120,y:160}},{{opacity:1,x:0,y:0,duration:.5,ease:'power2.out'}},{a.dur * .55 + .2:.2f});
tl.to('#follow',{{scale:.9,duration:.08,yoyo:true,repeat:1}},{a.dur * .55 + .75:.2f});
tl.set('#follow',{{background:'#363636',textContent:'Following'}},{a.dur * .55 + .85:.2f});
tl.fromTo(['#vFull','#vFg'],{{scale:1.0}},{{scale:1.06,duration:{a.dur},ease:'none',transformOrigin:'50% 40%'}},0);
tl.to('#title',{{x:-24,duration:{a.dur},ease:'none'}},0);"""
    return css, body, js

def orbit(a):
    imgs = sorted(glob.glob(f"{a.proj}/assets/covers/*.jpg"))[:8]
    n = len(imgs)
    css = f"""#vFull{{z-index:1;filter:brightness(.8)}}
.ring{{position:absolute;inset:0;pointer-events:none}}#back{{z-index:2}}#vFg{{z-index:3}}#front{{z-index:4}}
.card{{position:absolute;left:420px;top:1140px;width:240px;height:427px;border-radius:26px;overflow:hidden;box-shadow:0 24px 60px rgba(0,0,0,.5);border:3px solid rgba(255,255,255,.85)}}
.card img{{width:100%;height:100%;object-fit:cover}}"""
    cards_b = "".join(f'<div class="card" id="cb{i}"><img src="{os.path.relpath(p, a.proj)}"></div>' for i, p in enumerate(imgs))
    cards_f = "".join(f'<div class="card" id="cf{i}"><img src="{os.path.relpath(p, a.proj)}"></div>' for i, p in enumerate(imgs))
    body = f"""{vid('vFull', 'assets/cam.mp4', a.dur, 1, 1)}<div class="ring" id="back">{cards_b}</div>
{vid('vFg', 'assets/fg.webm', a.dur, 3, 2)}<div class="ring" id="front">{cards_f}</div>"""
    js = f"""const N={n},R=430,ry=70,cy=0;const o={{a:0,k:0}};
function place(){{for(let i=0;i<N;i++){{const t=o.a+i*2*Math.PI/N,x=Math.sin(t)*R*o.k,z=Math.cos(t),y=cy+Math.cos(t)*ry*o.k,s=(.62+.28*(z+1)/2)*(.4+.6*o.k);
 const st=`translate(${{x}}px,${{y}}px) scale(${{s}})`;const b=document.getElementById('cb'+i),f=document.getElementById('cf'+i);
 b.style.transform=st;f.style.transform=st;b.style.opacity=z<0?o.k:0;f.style.opacity=z>=0?o.k:0;b.style.filter=`brightness(${{.55+.45*(z+1)/2}})`;}}}}
tl.to(o,{{k:1,duration:.8,ease:'power3.out',onUpdate:place}},0);
tl.to(o,{{a:Math.PI*2*{a.dur}/7,duration:{a.dur},ease:'none',onUpdate:place}},0);
tl.fromTo(['#vFull','#vFg'],{{scale:1.0}},{{scale:1.04,duration:{a.dur},ease:'none',transformOrigin:'50% 40%'}},0);"""
    return css, body + caps(a.ph, a.dur, 1060), js

def split(a):
    bars = [("Wk 1", 1), ("Wk 2", 3), ("Wk 3", 5), ("Wk 4", 7)]
    bh = "".join(f'<div class="bc"><div class="bv">{v}</div><i style="height:{v / 7 * 100:.0f}%"></i><div class="bl">{l}</div></div>' for l, v in bars)
    css = f"""#top{{position:absolute;left:0;top:0;width:1080px;height:960px;background:{CREAM};z-index:2;overflow:hidden}}
#top h1{{position:absolute;left:80px;top:280px;margin:0;font-family:IB;font-size:84px;letter-spacing:-.05em;line-height:.95;color:{BG}}}
#top h1 em{{font-family:CG;font-style:normal;color:{ACC};font-size:100px;letter-spacing:-.02em}}
#chart{{position:absolute;left:80px;right:80px;top:500px;height:380px;display:flex;align-items:flex-end;gap:44px;border-bottom:3px solid {BG}}}
.bc{{flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;position:relative}}
.bc i{{display:block;width:100%;background:{ACC};border-radius:14px 14px 0 0;transform-origin:bottom}}
.bv{{font-family:IB;font-size:48px;color:{BG};margin-bottom:8px}}.bl{{position:absolute;bottom:-50px;font-family:IBo;font-size:28px;color:{BG}}}
#bot{{position:absolute;left:0;top:960px;width:1080px;height:960px;overflow:hidden;z-index:1}}
#bot video{{position:absolute;left:-60px;top:-430px;width:1200px;height:2133px}}
#seam{{position:absolute;left:0;right:0;top:956px;height:8px;background:{ACC};z-index:3;transform-origin:left}}"""
    body = f"""<div id="top"><h1>Reels I post<br>per <em>week</em></h1><div id="chart">{bh}</div></div>
<div id="bot">{vid('vFull', 'assets/cam.mp4', a.dur, 1, 1)}</div><div id="seam"></div>"""
    js = f"""tl.from('#top h1',{{y:40,opacity:0,duration:.5,ease:'power3.out'}},.05);
tl.from('#seam',{{scaleX:0,duration:.5,ease:'power3.inOut'}},0);
tl.from('.bc i',{{scaleY:0,duration:.6,stagger:.22,ease:'power3.out'}},.45);
tl.from('.bv',{{opacity:0,y:20,duration:.3,stagger:.22}},.75);
tl.fromTo('#bot video',{{scale:1}},{{scale:1.05,duration:{a.dur},ease:'none',transformOrigin:'50% 30%'}},0);"""
    return css, body + caps(a.ph, a.dur, 1780), js

DOTMASK = "-webkit-mask-image:radial-gradient(circle,#000 var(--r),transparent calc(var(--r) + 1px));-webkit-mask-size:18px 18px;mask-image:radial-gradient(circle,#000 var(--r),transparent calc(var(--r) + 1px));mask-size:18px 18px;--r:0px"

def spotlight(a):
    css = f"""#vFull{{z-index:1;filter:brightness(.32) saturate(.6)}}
#neon{{position:absolute;z-index:2;left:0;right:0;top:300px;text-align:center;font-family:CG;font-size:270px;letter-spacing:-.02em;color:transparent;-webkit-text-stroke:5px #ff6b74;text-shadow:0 0 30px rgba(255,60,75,.9),0 0 80px rgba(193,18,31,.8);opacity:0}}
#vFg{{z-index:3;filter:brightness(1.05)}}
#spot{{position:absolute;inset:0;z-index:4;pointer-events:none;background:radial-gradient(42% 30% at 50% 42%,rgba(0,0,0,0) 0,rgba(0,0,0,0) 45%,rgba(0,0,0,.55) 100%)}}
#dots{{position:absolute;inset:0;z-index:5;background:{ACC};{DOTMASK}}}"""
    body = f"""{vid('vFull', 'assets/cam.mp4', a.dur, 1, 1)}<div id="neon">Claude</div>
{vid('vFg', 'assets/fg.webm', a.dur, 3, 2)}<div id="spot"></div><div id="dots"></div>"""
    js = f"""tl.fromTo('#dots',{{'--r':'10px'}},{{'--r':'0px',duration:.9,ease:'power2.in'}},0);
tl.fromTo('#neon',{{opacity:0}},{{opacity:1,duration:.08,repeat:3,yoyo:true,ease:'none'}},.7);tl.set('#neon',{{opacity:1}},1.1);
tl.fromTo('#neon',{{scale:1.08}},{{scale:1,duration:{a.dur},ease:'none'}},0);
tl.fromTo(['#vFull','#vFg'],{{scale:1.06}},{{scale:1.0,duration:{a.dur},ease:'none',transformOrigin:'50% 40%'}},0);"""
    return css, body + caps(a.ph, a.dur, 1500), js

def checklist(a):
    steps = ["Found your face", "Cut every pause", "Added the captions", "Graded the colour", "Rendered in 4K"]
    li = "".join(f'<div class="st" id="s{i}"><span class="ck"><svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></svg></span>{t}</div>' for i, t in enumerate(steps))
    css = f"""#vFull{{z-index:1}}#vDot{{z-index:2;filter:sepia(1) hue-rotate(-30deg) saturate(3) brightness(.9);{DOTMASK}}}
#card{{position:absolute;z-index:5;left:90px;right:90px;top:1180px;padding:34px 40px;border-radius:34px;background:rgba(28,20,18,.82);border:1.5px solid rgba(255,255,255,.18);box-shadow:0 30px 80px rgba(0,0,0,.5);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);opacity:0}}
#card .hd{{display:flex;justify-content:space-between;align-items:center;font-family:IBo;font-size:32px;color:{CREAM};margin-bottom:22px}}
#card .hd b{{color:{ACC};font-size:38px;margin-right:12px}}#card .hd small{{font-family:IS;font-size:24px;opacity:.6}}
.st{{display:flex;align-items:center;gap:22px;font-family:IBo;font-size:36px;color:{CREAM};padding:12px 0;opacity:.35}}
.ck{{width:46px;height:46px;border-radius:50%;border:3px solid rgba(255,255,255,.4);display:flex;align-items:center;justify-content:center;box-sizing:border-box}}
.ck svg{{width:30px;opacity:0}}"""
    body = f"""{vid('vFull', 'assets/cam.mp4', a.dur, 1, 1)}{vid('vDot', 'assets/cam.mp4', a.dur, 2, 2)}
<div id="card"><div class="hd"><span><b>✳</b>Claude is editing your clip</span><small id="ct">0 of 5</small></div>{li}</div>"""
    gap = (a.dur - 1.4) / 5
    js = f"""tl.fromTo('#vDot',{{'--r':'12px',opacity:1}},{{'--r':'0px',duration:{a.dur - .6:.2f},ease:'power1.in'}},0);
tl.fromTo('#card',{{opacity:0,y:60,filter:'blur(16px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.45,ease:'power3.out'}},.2);
for(let i=0;i<5;i++){{const t=.7+i*{gap:.3f};
 tl.to('#s'+i,{{opacity:1,duration:.15}},t-.15);
 tl.to('#s'+i+' .ck',{{background:'#2FA65A',borderColor:'#2FA65A',duration:.18}},t);
 tl.fromTo('#s'+i+' .ck svg',{{opacity:0,scale:.4}},{{opacity:1,scale:1,duration:.25,ease:'back.out(2.5)'}},t);
 tl.set('#ct',{{textContent:(i+1)+' of 5'}},t);}}"""
    return css, body, js

def timeline(a):
    import math
    n = max(1, len(a.ph))
    blocks = "".join(f'<div class="cb" style="left:{s / a.dur * 100:.2f}%;width:{max(1.5, (e - s) / a.dur * 100 - .6):.2f}%" data-t="{s:.2f}">{t}</div>' for s, e, t in a.ph)
    css = f"""#root{{background:#141010}}
#win{{position:absolute;left:150px;top:250px;width:780px;height:1040px;border-radius:30px;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.6);z-index:2}}
#win video{{position:absolute;left:0;top:-140px;width:780px;height:1387px}}
#vDot{{filter:sepia(1) hue-rotate(-30deg) saturate(3);{DOTMASK}}}
#tc{{position:absolute;left:150px;top:1320px;font-family:IBo;font-size:30px;color:{CREAM};opacity:.75;z-index:3;font-variant-numeric:tabular-nums}}
#ed{{position:absolute;left:60px;right:60px;top:1390px;height:300px;border-radius:24px;background:#1f1816;border:1.5px solid #3a2b26;z-index:3;overflow:hidden}}
.tr{{position:absolute;left:24px;right:24px;height:64px;border-radius:12px;background:#2a201d}}
#t1{{top:30px}}#t2{{top:116px}}#t3{{top:202px}}
.cl{{position:absolute;top:0;bottom:0;border-radius:12px}}
.cb{{position:absolute;top:0;height:64px;border-radius:10px;background:{ACC};color:#fff;font-family:IBo;font-size:20px;line-height:64px;padding:0 10px;box-sizing:border-box;white-space:nowrap;overflow:hidden;opacity:0}}
#ph{{position:absolute;top:10px;bottom:10px;width:4px;left:24px;background:#fff;z-index:5;box-shadow:0 0 12px #fff}}
#ph:before{{content:"";position:absolute;top:-6px;left:-9px;border:11px solid transparent;border-top:14px solid #fff}}"""
    film = "".join(f'<div class="cl" style="left:{i * 12.5 + .3:.1f}%;width:12%;background:linear-gradient(135deg,#5b3a33,#3a2723)"></div>' for i in range(8))
    body = f"""<div id="win">{vid('vFull', 'assets/cam.mp4', a.dur, 1, 1)}{vid('vDot', 'assets/cam.mp4', a.dur, 2, 2)}</div>
<div id="tc">00:00:00</div>
<div id="ed"><div class="tr" id="t1">{film}</div><div class="tr" id="t2">{blocks}</div><div class="tr" id="t3"><div class="cl" style="left:0;width:100%;background:repeating-linear-gradient(90deg,#5d4a43 0 3px,transparent 3px 9px);opacity:.8"></div></div><div id="ph"></div></div>"""
    js = f"""tl.fromTo('#vDot',{{'--r':'11px'}},{{'--r':'0px',duration:1.2,ease:'power2.in'}},0);tl.set('#vDot',{{opacity:0}},1.25);
tl.from('#win',{{scale:.9,opacity:0,duration:.5,ease:'power3.out'}},0);tl.from('#ed',{{y:120,opacity:0,duration:.5,ease:'power3.out'}},.15);
const W=document.getElementById('ed').clientWidth-48;const pp={{v:0}};
tl.to(pp,{{v:1,duration:{a.dur},ease:'none',onUpdate:()=>{{document.getElementById('ph').style.left=(24+pp.v*W)+'px';const s=pp.v*{a.dur};document.getElementById('tc').textContent='00:00:'+String(Math.floor(s)).padStart(2,'0')+':'+String(Math.floor((s%1)*30)).padStart(2,'0');}}}},0);
document.querySelectorAll('.cb').forEach(b=>tl.fromTo(b,{{opacity:0,scaleX:.3}},{{opacity:1,scaleX:1,duration:.2,transformOrigin:'left'}},+b.dataset.t));"""
    return css, body, js


def phone_mockup(a):
    css = f"""#root{{background:radial-gradient(70% 45% at 50% 55%,#5a1418 0,{BG} 70%)}}
#ph{{position:absolute;left:220px;top:260px;width:640px;height:1300px;border-radius:92px;background:#0c0c0c;padding:22px;box-sizing:border-box;box-shadow:0 60px 120px rgba(0,0,0,.6),inset 0 0 0 3px #3a3a3a;z-index:2}}
#scr{{position:relative;width:100%;height:100%;border-radius:72px;overflow:hidden}}
#scr video{{width:100%;height:100%}}
#isl{{position:absolute;left:50%;top:44px;width:190px;height:54px;margin-left:-95px;border-radius:30px;background:#000;z-index:3}}
#ig{{position:absolute;right:26px;bottom:200px;z-index:3;display:flex;flex-direction:column;gap:34px;align-items:center;color:#fff;font-family:IBo;font-size:22px;text-align:center}}
#ig b{{display:block;width:54px;height:54px;border-radius:50%;background:rgba(255,255,255,.9);margin-bottom:6px}}
#hd{{position:absolute;left:34px;bottom:70px;z-index:3;color:#fff;font-family:IBo;font-size:28px}}
.cap span{{top:1640px}}"""
    body = f"""<div id="ph"><div id="scr">{vid('vFull', 'assets/cam.mp4', a.dur, 1, 1)}<div id="isl"></div>
<div id="ig"><div><b></b>12.4K</div><div><b></b>843</div><div><b></b>2.1K</div></div><div id="hd">{HANDLE} · Follow</div></div></div>"""
    js = f"""tl.fromTo('#ph',{{y:500,rotationY:-28,rotationX:12,scale:.85,transformPerspective:1600}},{{y:0,rotationY:-14,rotationX:6,scale:1,duration:.9,ease:'power3.out'}},0);
tl.to('#ph',{{rotationY:14,rotationX:-4,duration:{a.dur - .9:.2f},ease:'sine.inOut'}},.9);
tl.to('#ph',{{y:-30,duration:{a.dur},ease:'sine.inOut'}},0);"""
    return css, body + caps(a.ph, a.dur, 1640), js

def paper_cut(a):
    strips = "".join(f'<div class="pp" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{c};transform:rotate({r}deg)"></div>'
                     for x, y, w, h, c, r in ((-60, 220, 700, 260, ACC, -6), (500, 560, 700, 300, "#A9C6EA", 5), (-80, 1050, 1300, 380, "#E9DCC6", -3), (120, 1500, 900, 300, BG, 4)))
    css = f"""#root{{background:{CREAM}}}
.pp{{position:absolute;z-index:1;clip-path:polygon(0 6%,4% 0,9% 5%,15% 1%,22% 6%,30% 0,37% 5%,45% 1%,52% 6%,60% 0,68% 4%,75% 0,83% 6%,90% 1%,96% 5%,100% 2%,100% 94%,95% 100%,88% 95%,80% 100%,72% 94%,64% 100%,55% 95%,47% 100%,40% 94%,31% 100%,23% 95%,15% 100%,8% 94%,0 98%);box-shadow:0 8px 20px rgba(0,0,0,.2)}}
#vFg{{z-index:3;filter:drop-shadow(7px 0 0 #fff) drop-shadow(-7px 0 0 #fff) drop-shadow(0 7px 0 #fff) drop-shadow(0 -7px 0 #fff) drop-shadow(0 18px 18px rgba(0,0,0,.35))}}
#word{{position:absolute;z-index:4;left:70px;top:300px;font-family:IB;font-size:120px;letter-spacing:-.05em;color:{BG};background:#fff;padding:6px 26px;transform:rotate(-4deg);box-shadow:0 10px 24px rgba(0,0,0,.25)}}
#grain{{position:absolute;inset:0;z-index:6;opacity:.18;background:repeating-radial-gradient(circle at 30% 30%,rgba(0,0,0,.25) 0 1px,transparent 1px 3px)}}"""
    body = f"""{strips}{vid('vFg', 'assets/fg.webm', a.dur, 3, 2)}<div id="word">CUT IT OUT</div><div id="grain"></div>"""
    js = f"""tl.from('.pp',{{x:(i)=>i%2?900:-900,duration:.5,stagger:.1,ease:'steps(5)'}},0);
tl.from('#vFg',{{y:400,duration:.6,ease:'steps(6)'}},.25);
tl.from('#word',{{scale:0,rotation:-30,duration:.4,ease:'steps(4)'}},.7);
tl.to('#vFg',{{rotation:1.2,duration:.25,repeat:{int(a.dur / .25)},yoyo:true,ease:'steps(1)',transformOrigin:'50% 100%'}},0);"""
    return css, body + caps(a.ph, a.dur, 1640), js

def zoom_through(a):
    css = f"""#vA{{z-index:1}}#vB{{z-index:2;opacity:0;filter:grayscale(1) contrast(1.25)}}
#flash{{position:absolute;inset:0;background:#fff;z-index:5;opacity:0}}
#t2{{position:absolute;z-index:6;left:0;right:0;top:330px;text-align:center;font-family:IB;font-size:170px;letter-spacing:-.05em;color:{CREAM};opacity:0;mix-blend-mode:difference}}"""
    m = a.dur * .42
    body = f"""{vid('vA', 'assets/cam.mp4', a.dur, 1, 1)}{vid('vB', 'assets/cam.mp4', a.dur, 2, 2)}<div id="flash"></div><div id="t2">DAY {a.day}</div>"""
    js = f"""tl.fromTo('#vA',{{scale:1}},{{scale:1.08,duration:{m - .35:.2f},ease:'none',transformOrigin:'50% {a.eyes}%'}},0);
tl.to('#vA',{{scale:9,filter:'blur(14px)',duration:.35,ease:'power4.in',transformOrigin:'50% {a.eyes}%'}},{m - .35:.2f});
tl.fromTo('#flash',{{opacity:0}},{{opacity:.9,duration:.06}},{m - .05:.2f});tl.to('#flash',{{opacity:0,duration:.25}},{m + .02:.2f});
tl.fromTo('#vB',{{opacity:1,scale:5,filter:'grayscale(1) contrast(1.25) blur(14px)'}},{{scale:1,filter:'grayscale(1) contrast(1.25) blur(0px)',duration:.45,ease:'power4.out',transformOrigin:'50% {a.eyes}%'}},{m:.2f});
tl.set('#vA',{{opacity:0}},{m:.2f});
tl.fromTo('#t2',{{opacity:0,scale:2.4}},{{opacity:1,scale:1,duration:.45,ease:'power4.out'}},{m + .15:.2f});"""
    return css, body + caps(a.ph, a.dur, 1500), js

def magazine(a):
    css = f"""#root{{background:{CREAM}}}
#frame{{position:absolute;inset:40px;overflow:hidden;z-index:1}}
#frame video{{left:-40px;top:-40px}}
#mast{{position:absolute;z-index:2;left:0;right:0;top:70px;text-align:center;font-family:IB;font-size:215px;letter-spacing:-.07em;line-height:1;color:{ACC};white-space:nowrap}}
#vFg{{z-index:3}}
.cl{{position:absolute;z-index:4;color:#fff;text-shadow:0 2px 6px rgba(0,0,0,.85),0 0 30px rgba(0,0,0,.6);font-family:IB;letter-spacing:-.03em;line-height:1}}
.cl em{{font-family:CG;font-style:normal;color:#ff8a92;font-size:1.25em}}
#iss{{position:absolute;z-index:4;right:80px;top:330px;font-family:IBo;font-size:26px;color:#fff;text-shadow:0 2px 8px rgba(0,0,0,.8);text-align:right}}
#bc{{position:absolute;z-index:4;right:80px;bottom:90px;width:150px;height:90px;background:#fff;padding:10px;box-sizing:border-box}}
#bc i{{display:block;height:100%;background:repeating-linear-gradient(90deg,#000 0 3px,#fff 3px 5px,#000 5px 6px,#fff 6px 10px)}}
#border{{position:absolute;inset:0;border:40px solid {CREAM};z-index:5;pointer-events:none}}"""
    body = f"""<div id="frame">{vid('vFull', 'assets/cam.mp4', a.dur, 1, 1)}</div><div id="mast">{NAME}</div>
{vid('vFg', 'assets/fg.webm', a.dur, 3, 2, 'left:-40px;top:-40px;width:1160px;height:2000px')}
<div class="cl" id="c1" style="left:80px;top:760px;font-size:64px">The <em>AI</em><br>issue</div>
<div class="cl" id="c2" style="left:80px;top:1260px;font-size:44px">67 reels.<br>Zero editors.</div>
<div class="cl" id="c3" style="right:80px;top:1080px;font-size:44px;text-align:right">Claude did<br>the edit</div>
<div id="iss">ISSUE {a.day}<br>{a.issue}</div><div id="bc"><i></i></div><div id="border"></div>"""
    js = f"""{{const m=document.getElementById('mast'),w=m.scrollWidth;if(w>960)m.style.fontSize=(215*960/w)+'px';}}   // long names shrink to fit
tl.fromTo('#border',{{borderWidth:0}},{{borderWidth:40,duration:.4,ease:'power3.out'}},0);
tl.from('#mast',{{yPercent:-40,opacity:0,duration:.5,ease:'power3.out'}},.15);
tl.from(['#c1','#c2','#c3'],{{opacity:0,x:(i)=>i==2?60:-60,duration:.4,stagger:.3,ease:'power3.out'}},.6);
tl.from(['#iss','#bc'],{{opacity:0,duration:.3,stagger:.1}},1.4);
tl.fromTo(['#frame video','#vFg'],{{scale:1.05}},{{scale:1,duration:{a.dur},ease:'none',transformOrigin:'50% 40%'}},0);"""
    return css, body, js

def polaroid(a):
    css = f"""#vFull{{z-index:1}}
#flash{{position:absolute;inset:0;background:#fff;z-index:9;opacity:0}}
.pol{{position:absolute;z-index:5;width:420px;padding:22px 22px 90px;background:#fbf8f2;box-shadow:0 30px 60px rgba(0,0,0,.45);opacity:0;box-sizing:border-box}}
.pol img{{display:block;width:100%;height:470px;object-fit:cover}}
.pol p{{position:absolute;left:0;right:0;bottom:22px;margin:0;text-align:center;font-family:CG;font-size:46px;color:{BG}}}"""
    body = f"""{vid('vFull', 'assets/cam.mp4', a.dur, 1, 1)}
<div class="pol" id="p1" style="left:60px;top:300px"><img src="assets/still1.jpg"><p>take one</p></div>
<div class="pol" id="p2" style="left:600px;top:420px"><img src="assets/still2.jpg"><p>take two</p></div>
<div id="flash"></div>"""
    t1, t2 = a.dur * .25, a.dur * .6
    js = f"""for(const [t,id,r] of [[{t1:.2f},'#p1',-8],[{t2:.2f},'#p2',7]]){{
 tl.fromTo('#flash',{{opacity:0}},{{opacity:1,duration:.05}},t);tl.to('#flash',{{opacity:0,duration:.35}},t+.06);
 tl.set('#vFull',{{filter:'brightness(.55)'}},t);
 tl.fromTo(id,{{opacity:0,scale:1.9,rotation:0,y:200}},{{opacity:1,scale:1,rotation:r,y:0,duration:.55,ease:'power3.out'}},t+.05);}}
tl.to('#vFull',{{filter:'brightness(1)',duration:.4}},{t1 + .6:.2f});tl.to('#vFull',{{filter:'brightness(1)',duration:.4}},{t2 + .6:.2f});
tl.to(['#p1','#p2'],{{y:'+=20',duration:{a.dur},ease:'sine.inOut'}},0);"""
    return css, body + caps(a.ph, a.dur, 1500), js

def glitch(a):
    css = f"""#vFull{{z-index:1}}
.gl{{opacity:0;mix-blend-mode:screen}}#vR{{z-index:2;filter:url(#r)}}#vC{{z-index:3;filter:url(#c)}}
.sl{{position:absolute;inset:0;z-index:4;opacity:0}}
.sl video{{position:absolute}}
#scan{{position:absolute;inset:0;z-index:6;background:repeating-linear-gradient(0deg,rgba(0,0,0,.18) 0 2px,transparent 2px 5px);pointer-events:none}}
#tag{{position:absolute;z-index:7;left:60px;top:300px;font-family:IB;font-size:44px;color:#fff;background:{ACC};padding:8px 18px;letter-spacing:.06em}}"""
    sl = "".join(f'<div class="sl" id="s{i}" style="clip-path:inset({y}% 0 {100 - y - h}% 0)">{vid(f"vs{i}", "assets/cam.mp4", a.dur, 1, 10 + i)}</div>' for i, (y, h) in enumerate(((18, 7), (44, 5), (63, 9))))
    body = f"""<svg width="0" height="0" style="position:absolute"><filter id="r"><feColorMatrix type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0"/></filter><filter id="c"><feColorMatrix type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 1 0"/></filter></svg>
{vid('vFull', 'assets/cam.mp4', a.dur, 1, 1)}{vid('vR', 'assets/cam.mp4', a.dur, 2, 2, '')}{vid('vC', 'assets/cam.mp4', a.dur, 3, 3, '')}{sl}<div id="scan"></div><div id="tag">REC ● LIVE</div>"""
    hits = [w[0] for w in a.words][::2][:8] or [0.5, 1.5, 2.5]
    js = "document.getElementById('vR').classList.add('gl');document.getElementById('vC').classList.add('gl');\n"
    for k, t in enumerate(hits):
        dx = 18 + 8 * (k % 3)
        js += f"""tl.set('#vR',{{opacity:.8,x:{dx}}},{t:.2f});tl.set('#vC',{{opacity:.8,x:-{dx}}},{t:.2f});tl.set('#vR,#vC',{{opacity:0,x:0}},{t + .12:.2f});
tl.set('#s{k % 3}',{{opacity:1,x:{(-1) ** k * 60}}},{t:.2f});tl.set('#s{k % 3}',{{opacity:0,x:0}},{t + .1:.2f});\n"""
    js += f"tl.to('#tag',{{opacity:.2,duration:.5,repeat:{int(a.dur / .5)},yoyo:true,ease:'steps(1)'}},0);"
    return css, body + caps(a.ph, a.dur, 1500), js

def kinetic(a):
    ws = [w for w in a.words if w[0] > .02][:12]
    css = f"""#vFull{{z-index:1;filter:brightness(.45) saturate(.7)}}
#tint{{position:absolute;inset:0;z-index:2;background:linear-gradient(180deg,rgba(28,20,18,.2),rgba(193,18,31,.35))}}
#stack{{position:absolute;z-index:3;left:60px;right:60px;top:250px;height:420px}}
.kw{{position:absolute;left:0;right:0;top:0;text-align:center;font-family:IB;font-size:250px;line-height:1;letter-spacing:-.06em;color:{CREAM};text-transform:uppercase;opacity:0;white-space:nowrap}}
.kw.e{{font-family:CG;text-transform:none;color:#ff8a92;font-size:290px;letter-spacing:-.02em}}
#vFg{{z-index:4}}"""
    clean = [re.sub(r"[^A-Za-z0-9 ']", "", w[2]) for w in ws]
    items = "".join(f'<div class="kw{" e" if i % 3 == 2 else ""}" id="k{i}">{clean[i]}</div>' for i in range(len(ws)))
    body = f"""{vid('vFull', 'assets/cam.mp4', a.dur, 1, 1)}<div id="tint"></div><div id="stack">{items}</div>{vid('vFg', 'assets/fg.webm', a.dur, 4, 2)}"""
    js = "const fit=e=>{const w=e.scrollWidth;if(w>960)e.style.fontSize=(parseFloat(getComputedStyle(e).fontSize)*960/w)+'px'};document.querySelectorAll('.kw').forEach(fit);\n"
    for i, w in enumerate(ws):
        js += f"tl.fromTo('#k{i}',{{opacity:0,scale:1.8,filter:'blur(10px)'}},{{opacity:1,scale:1,filter:'blur(0px)',duration:.18,ease:'power4.out'}},{max(0, w[0] - .05):.2f});\n"
        if i + 1 < len(ws): js += f"tl.set('#k{i}',{{opacity:0}},{max(0, ws[i + 1][0] - .05):.2f});\n"
    return css, body, js

BUILD = {"glass-widgets": glass_widgets, "documentary": documentary, "orbit": orbit, "split": split,
         "spotlight": spotlight, "checklist": checklist, "timeline": timeline,
         "phone-mockup": phone_mockup, "paper-cut": paper_cut, "zoom-through": zoom_through, "magazine": magazine,
         "polaroid": polaroid, "glitch": glitch, "kinetic-type": kinetic}
NEEDS_FG = {"documentary", "orbit", "spotlight", "paper-cut", "magazine", "kinetic-type"}

def make(style, a):
    proj = f"{WORK}/fx-{style}"; a.proj = proj
    os.makedirs(f"{proj}/assets", exist_ok=True)
    stage_fonts(f"{proj}/assets/fonts")
    sh("ffmpeg", "-v", "error", "-y", "-ss", str(a.t0), "-i", a.cam, "-t", str(a.dur), "-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-r", "30", f"{proj}/assets/cam.mp4")
    if style in NEEDS_FG:
        if not a.fg: sys.exit(f"{style} needs --fg (the cut-out)")
        sh("ffmpeg", "-v", "error", "-y", "-c:v", "libvpx-vp9", "-ss", str(a.t0), "-i", a.fg, "-t", str(a.dur), "-an", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "4M", "-r", "30", f"{proj}/assets/fg.webm")
    if style == "polaroid":
        for k, f in ((1, .25), (2, .6)):
            sh("ffmpeg", "-v", "error", "-y", "-ss", str(a.t0 + a.dur * f), "-i", a.cam, "-frames:v", "1", "-vf", "crop=1080:1210:0:250,scale=600:-2", "-q:v", "2", f"{proj}/assets/still{k}.jpg")
    if style == "orbit":
        shutil.rmtree(f"{proj}/assets/covers", ignore_errors=True); os.makedirs(f"{proj}/assets/covers")
        src = a.images or f"{PDIR}/assets/reels"
        pics = sorted(f for f in glob.glob(f"{src}/*") if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))[:8]
        for i, f in enumerate(pics):
            sh("ffmpeg", "-v", "error", "-y", "-i", f, "-vf", "scale=360:-2", f"{proj}/assets/covers/c{i}.jpg")
        if not pics:   # no pictures given: stills from the clip itself
            for i in range(8):
                sh("ffmpeg", "-v", "error", "-y", "-ss", str(a.t0 + a.dur * i / 8), "-i", a.cam, "-frames:v", "1", "-vf", "scale=360:-2", "-q:v", "3", f"{proj}/assets/covers/c{i}.jpg")
    for f, c in (("hyperframes.json", '{"paths":{"assets":"assets"}}'), ("meta.json", json.dumps({"id": f"fx-{style}", "name": f"fx-{style}"}))):
        open(f"{proj}/{f}", "w").write(c)
    css, body, js = BUILD[style](a)
    html = HEAD.replace("@@CSS@@", css).replace("@@JS@@", js).replace("@@DUR@@", str(a.dur)).replace("@@BG@@", BG).replace("@@ACC@@", ACC)
    for k, v in TINTS.items(): html = html.replace(k, v)
    html = html.replace("@@BODY@@", body)   # last, so names and captions are never read as tokens
    open(f"{proj}/index.html", "w").write(html)
    out = a.out if a.out.endswith(".mp4") and len(a.styles) == 1 else os.path.join(a.out, f"{style}.mp4")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    tmp = f"{proj}/_v.mp4"
    r = subprocess.run(["npx", "--yes", HF, "render", "-o", tmp, "--fps", "30"], cwd=proj, capture_output=True, text=True)
    if r.returncode or not os.path.exists(tmp): print(r.stdout[-1500:], r.stderr[-1500:]); sys.exit(f"render failed: {style}")
    if a.audio:
        sh("ffmpeg", "-v", "error", "-y", "-i", tmp, "-ss", str(a.t0), "-t", str(a.dur), "-i", a.audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", out)
    else: shutil.move(tmp, out)
    print("done", style, "->", out)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("style"); ap.add_argument("--cam", required=True); ap.add_argument("--fg")
    ap.add_argument("--words", required=True); ap.add_argument("--t0", type=float, default=0); ap.add_argument("--dur", type=float, default=4)
    ap.add_argument("--out", required=True); ap.add_argument("--audio"); ap.add_argument("--eyes", type=float, default=33, help="eye height in %% of the frame, for zoom-through")
    ap.add_argument("--images", help="folder of pictures that circle in orbit (default: the profile's reel covers, else stills from the clip)")
    ap.add_argument("--day", default="01", help="number on the DAY tile / zoom-through title / magazine issue")
    ap.add_argument("--issue", default="THIS WEEK", help="second line of the magazine issue tag")
    a = ap.parse_args(); a.styles = STYLES if a.style == "all" else a.style.split(",")
    a.words = words_in(a.words, a.t0, a.dur); a.ph = phrases(a.words)
    for s in a.styles: make(s, a)
