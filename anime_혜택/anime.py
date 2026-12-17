# -*- coding: utf-8 -*-
# 민경력회 가입혜택 — 3편 만화 스타일 숏츠 렌더러 (조종사 캐릭터)
# 1080x1920 · 24fps · 2x 슈퍼샘플링
import math, random, re, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont

W, H, SS, FPS = 1080, 1920, 2, 24
OUT = "/tmp/mkr_anime.mp4"

# ---------- 타임라인 (M4 나레이션 실측) ----------
SENT = [
    ("대한항공 민경력 조종사회입니다. 가입하시면 어떤 혜택이 있는지 짧게 정리해 드릴게요.", 0.48, 6.00),
    ("회비는 정회원은 매월 3만 원, 준회원은 만 원입니다.", 6.96, 10.32),
    ("경조사 지원도 있습니다. 본인 결혼에는 화환과 축의금 20만 원, 자녀 출산에는 현금 10만 원을 드립니다.", 11.28, 19.20),
    ("조사에는 조화와 조의금 20만 원을 드리고, 경조사의 신청은 발생일로부터 12개월 안에 하시면 됩니다.", 20.08, 27.20),
    ("복지 사업도 있습니다. 최초 부기장 임명과 대형기 전환 때 기념품을 드리고, 퇴직하실 때는 50만 원 상당의 퇴직 기념품을 드립니다.", 28.00, 37.76),
    ("특히 기장 승격 축하 선물은 상한이 100만 원에서 지급되며, 가입 7년 이상이면 전액, 6년이면 75%, 5년이면 50%를 드립니다.", 39.36, 49.44),
    ("자세한 내용은 회칙 원문을 확인해 주시고, 궁금한 점은 민경력 총무에게 문의해 주세요. 감사합니다.", 51.28, 58.64),
]
TOTAL = 59.16

# 장면 구간
SCENES = [
    (0.0, 6.6, "인트로"),
    (6.6, 11.0, "회비"),
    (11.0, 19.8, "경사"),
    (19.8, 27.6, "조사"),
    (27.6, 38.6, "복지"),
    (38.6, 50.6, "기장 승격"),
    (50.6, TOTAL, "마무리"),
]

# ---------- 팔레트 (3편과 동일 — 무광·웜톤) ----------
BG    = (62, 54, 47)
BG2   = (74, 66, 57)
PANEL = (222, 208, 188)
CREAM = (242, 232, 216)
TERRA = (224, 122, 95)
SAGE  = (129, 178, 154)
MUST  = (242, 204, 143)
SKIN  = (240, 205, 180)
HAIR  = (58, 48, 42)
RED   = (214, 87, 70)
INK   = (44, 38, 33)
SUBC  = (255, 250, 240)
NAVY  = (30, 44, 70)
GOLD  = (226, 184, 92)
WHITE = (240, 238, 232)

FONT_PATHS = [
    "/Users/kim/Library/Fonts/BMHANNAPro.otf",
    "/Users/kim/Library/Fonts/Ownglyph_2022_UWY_Joo_Bin-Rg.ttf",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
]
FP = next((p for p in FONT_PATHS if os.path.exists(p)), FONT_PATHS[-1])
_fc = {}
def F(sz):
    if sz not in _fc:
        _fc[sz] = ImageFont.truetype(FP, max(1, int(round(sz * SS))))
    return _fc[sz]

# ---------- 드로잉 헬퍼 ----------
def E(d, box, fill=None, outline=None, w=0):
    d.ellipse([box[0]*SS, box[1]*SS, box[2]*SS, box[3]*SS], fill=fill,
              outline=outline, width=int(w*SS))
def RR(d, box, r, fill=None, outline=None, w=0):
    d.rounded_rectangle([box[0]*SS, box[1]*SS, box[2]*SS, box[3]*SS],
                        radius=r*SS, fill=fill, outline=outline, width=int(w*SS))
def PL(d, box, fill=None, outline=None, w=0):
    d.polygon([(x*SS, y*SS) for x, y in box], fill=fill, outline=outline, width=int(w*SS))
def LN(d, pts, w, fill):
    d.line([(x*SS, y*SS) for x, y in pts], fill=fill, width=int(w*SS), joint="curve")
    for x, y in pts:
        E(d, (x-w/2, y-w/2, x+w/2, y+w/2), fill=fill)
def TX(d, xy, s, sz, fill=CREAM, outline=None, ow=0, anchor="mm", font=None):
    f = font or F(sz)
    kw = dict(font=f, fill=fill, anchor=anchor)
    if outline:
        kw.update(stroke_width=int(ow*SS), stroke_fill=outline)
    d.text((xy[0]*SS, xy[1]*SS), s, **kw)
def TW(s, sz, font=None):
    f = font or F(sz)
    return f.getlength(s) / SS

def pop(lt, at, ln=0.45):
    if lt < at: return 0.0
    x = min(1.0, (lt - at) / ln)
    c1, c3 = 1.70158, 2.70158
    xm = x - 1
    return c3*xm*xm*xm + c1*xm*xm + 1
def scl(lt, at, ln=0.45):
    return max(0.0, pop(lt, at, ln))
def fade(lt, at, ln=0.3):
    return min(1.0, max(0.0, (lt - at) / ln))
def with_scl(box, s):
    cx, cy = (box[0]+box[2])/2, (box[1]+box[3])/2
    w2, h2 = (box[2]-box[0])/2*s, (box[3]-box[1])/2*s
    return (cx-w2, cy-h2, cx+w2, cy+h2)
def pill(d, cx, cy, text, sz, fg=INK, bg=MUST, padx=28, pady=14, s=1.0):
    if s <= 0: return
    w = TW(text, sz) + padx*2
    h = sz*1.5 + pady
    RR(d, with_scl((cx-w/2, cy-h/2, cx+w/2, cy+h/2), s), h/2, fill=bg)
    TX(d, (cx, cy-2), text, sz*s, fill=fg)

# ---------- 조종사 캐릭터 (플랫 치비, 상반신) ----------
def character(im, cx, hy, s=1.0, expr="smile", pose="stand", t=0.0, cap=True):
    d = ImageDraw.Draw(im)
    br = math.sin(t*2.6)*4*s
    bob = math.sin(t*1.8)*5*s
    hy = hy + bob
    R = 118*s

    # --- 몸통 (흰 셔츠) ---
    bw, bh = 170*s, 210*s
    by = hy + R*0.75 + br
    RR(d, (cx-bw/2, by, cx+bw/2, by+bh), 60*s, fill=WHITE)
    # 넥타이
    PL(d, [(cx-16*s, by+18*s), (cx+16*s, by+18*s), (cx+22*s, by+150*s), (cx, by+176*s), (cx-22*s, by+150*s)], fill=NAVY)
    # 어깨 견장 (4줄 금색)
    for side in (-1, 1):
        ex0 = cx + side*bw*0.42 - (0 if side > 0 else 12*s)*0
        x0 = cx + side*bw*0.42
        RR(d, (x0-46*s, by+10*s, x0+46*s, by+40*s), 10*s, fill=NAVY)
        for k in range(4):
            xx = x0 - 36*s + k*20*s
            RR(d, (xx, by+16*s, xx+9*s, by+34*s), 3*s, fill=GOLD)

    # --- 팔 ---
    sh_y = by + 34*s
    sw = 30*s
    def arm(side, e, h):
        sx = cx + side*bw*0.42
        LN(d, [(sx, sh_y), e, h], sw, fill=WHITE)
        E(d, (h[0]-26*s, h[1]-26*s, h[0]+26*s, h[1]+26*s), fill=SKIN)
    if pose == "stand":
        arm(-1, (cx-125*s, sh_y+70*s), (cx-132*s, sh_y+150*s))
        arm(+1, (cx+125*s, sh_y+70*s), (cx+132*s, sh_y+150*s))
    elif pose == "point":
        arm(-1, (cx-125*s, sh_y+70*s), (cx-132*s, sh_y+150*s))
        arm(+1, (cx+150*s, hy-100*s), (cx+135*s, hy-195*s))
    elif pose == "worry":
        arm(-1, (cx-120*s, sh_y+20*s), (cx-95*s, hy+55*s))
        arm(+1, (cx+120*s, sh_y+20*s), (cx+95*s, hy+55*s))
    elif pose == "thumbs":
        arm(-1, (cx-125*s, sh_y+70*s), (cx-132*s, sh_y+150*s))
        arm(+1, (cx+150*s, sh_y-30*s), (cx+150*s, hy+30*s))
        E(d, (cx+138*s, hy-8*s, cx+162*s, hy+16*s), fill=SKIN)
    elif pose == "shrug":
        arm(-1, (cx-155*s, sh_y-5*s), (cx-150*s, sh_y+65*s))
        arm(+1, (cx+155*s, sh_y-5*s), (cx+150*s, sh_y+65*s))

    # --- 머리 ---
    E(d, (cx-R*1.12, hy-R*1.15, cx+R*1.12, hy+R*0.95), fill=HAIR)
    E(d, (cx-R, hy-R, cx+R, hy+R), fill=SKIN)
    PL(d, [(cx-R, hy-R*0.25), (cx-R, hy-R*0.9),
           (cx-R*0.45, hy-R*0.55), (cx, hy-R*0.8),
           (cx+R*0.45, hy-R*0.55), (cx+R, hy-R*0.9), (cx+R, hy-R*0.25)], fill=HAIR)
    E(d, (cx-R-14*s, hy-12*s, cx-R+12*s, hy+26*s), fill=SKIN)
    E(d, (cx+R-12*s, hy-12*s, cx+R+14*s, hy+26*s), fill=SKIN)

    # --- 조종사 모자 ---
    if cap:
        RR(d, (cx-R*0.98, hy-R*1.62, cx+R*0.98, hy-R*0.88), 40*s, fill=WHITE)      # 크라운
        RR(d, (cx-R*0.98, hy-R*1.05, cx+R*0.98, hy-R*0.80), 12*s, fill=NAVY)       # 밴드
        E(d, (cx-R*0.82, hy-R*0.80, cx+R*0.82, hy-R*0.52), fill=NAVY)              # 챙
        E(d, (cx-26*s, hy-R*1.42, cx+26*s, hy-R*1.14), fill=GOLD)                  # 배지
        PL(d, [(cx-58*s, hy-R*1.26), (cx-26*s, hy-R*1.32), (cx-26*s, hy-R*1.18)], fill=GOLD)
        PL(d, [(cx+58*s, hy-R*1.26), (cx+26*s, hy-R*1.32), (cx+26*s, hy-R*1.18)], fill=GOLD)

    ey = hy + R*0.05
    ex = R*0.42
    if expr in ("smile", "thumbs", "proud"):
        for sd in (-1, 1):
            bx = cx + sd*ex
            d.arc([(bx-22*s)*SS, (ey-10*s)*SS, (bx+22*s)*SS, (ey+26*s)*SS],
                  200, 340, fill=INK, width=int(7*s*SS))
    elif expr == "shock":
        for sd in (-1, 1):
            E(d, (cx+sd*ex-15*s, ey-15*s, cx+sd*ex+15*s, ey+15*s), fill=(255,255,255))
            E(d, (cx+sd*ex-7*s, ey-7*s, cx+sd*ex+7*s, ey+7*s), fill=INK)
    else:
        for sd in (-1, 1):
            E(d, (cx+sd*ex-11*s, ey-13*s, cx+sd*ex+11*s, ey+13*s), fill=INK)
    if expr == "worry":
        LN(d, [(cx-ex-18*s, ey-48*s), (cx-ex+14*s, ey-38*s)], 6*s, fill=INK)
        LN(d, [(cx+ex+18*s, ey-48*s), (cx+ex-14*s, ey-38*s)], 6*s, fill=INK)
    elif expr not in ("smile", "thumbs", "proud"):
        LN(d, [(cx-ex-18*s, ey-42*s), (cx-ex+16*s, ey-44*s)], 6*s, fill=INK)
        LN(d, [(cx+ex+18*s, ey-42*s), (cx+ex-16*s, ey-44*s)], 6*s, fill=INK)
    for sd in (-1, 1):
        E(d, (cx+sd*R*0.62-18*s, ey+22*s, cx+sd*R*0.62+18*s, ey+48*s), fill=(235,150,120))
    my = ey + R*0.42
    if expr in ("smile", "thumbs", "proud"):
        d.arc([(cx-26*s)*SS, (my-18*s)*SS, (cx+26*s)*SS, (my+22*s)*SS],
              15, 165, fill=INK, width=int(6*s*SS))
    elif expr == "shock":
        E(d, (cx-16*s, my-8*s, cx+16*s, my+26*s), fill=INK)
    elif expr == "worry":
        d.arc([(cx-24*s)*SS, (my+8*s)*SS, (cx+24*s)*SS, (my+34*s)*SS],
              195, 345, fill=INK, width=int(6*s*SS))
    else:
        LN(d, [(cx-18*s, my+4*s), (cx+18*s, my+4*s)], 6*s, fill=INK)
    return d

def bubble(d, cx, cy, text, sz=44, s=1.0, tail=True):
    if s <= 0: return
    w = TW(text, sz)+70
    h = sz*2.0
    RR(d, with_scl((cx-w/2, cy-h/2, cx+w/2, cy+h/2), s), 26, fill=(255,252,245))
    if tail and s > 0.3:
        bx = cx-w/2*s+40
        PL(d, [(bx, cy+h/2*s-4), (bx+34*s, cy+h/2*s-4), (bx+6*s, cy+h/2*s+42*s)], fill=(255,252,245))
    TX(d, (cx, cy-3), text, sz*s, fill=INK)

def bg_base(im, col=BG):
    im.paste(Image.new("RGB", (W*SS, H*SS), col))

def panel_card(d, box, pop_s):
    if pop_s <= 0: return
    RR(d, with_scl(box, pop_s), 44, fill=PANEL)

def confetti(d, t, vy=430):
    for x0, y0, sz, ph, col in CONF:
        y = (y0 + vy*t) % (H+200) - 100
        x = x0 + math.sin(t*1.5+ph)*30
        rr = with_scl((x-sz, y-sz, x+sz, y+sz), 1)
        d.rounded_rectangle([rr[0]*SS, rr[1]*SS, rr[2]*SS, rr[3]*SS], radius=3*SS, fill=col)

random.seed(7)
CONF = [(random.uniform(0, W), random.uniform(-H, 0), random.uniform(6, 13),
         random.uniform(0, 360), random.choice([TERRA, SAGE, MUST, CREAM]))
        for _ in range(90)]

# ---------- 캡션 ----------
CAP_W = 17
def make_cues():
    out = []
    for text, st, en in SENT:
        # 문장부호 기준으로 1차 분할, 긴 조각은 쉼표에서 한 번 더
        parts = [x.strip() for x in re.split(r'(?<=[.!?])\s+', text) if x.strip()]
        chunks = []
        for pt in parts:
            if len(pt) <= 34:
                chunks.append(pt)
                continue
            subs = [x.strip() for x in re.split(r'(?<=,)\s*', pt) if x.strip()]
            cur = ""
            for sp in subs:
                if cur and len(cur) + 1 + len(sp) > 34:
                    chunks.append(cur); cur = sp
                else:
                    cur = (cur + " " + sp).strip()
            if cur: chunks.append(cur)
        tot = sum(len(c) for c in chunks) or 1
        t = st
        for c in chunks:
            d = (en - st) * len(c) / tot
            out.append((t, t + d, c))
            t += d
    return out
CUES = make_cues()

def caption(im, gt):
    d = ImageDraw.Draw(im)
    for st, en, txt in CUES:
        if st <= gt < en:
            lines = []
            if len(txt) > CAP_W:
                # 단어 경계 중 가장 균형 잡힌 분할점 선택
                best = None
                for i, ch in enumerate(txt):
                    if ch == " " and 0 < i < len(txt) - 1:
                        a, b = txt[:i].strip(), txt[i:].strip()
                        score = max(len(a), len(b)) - 0.1 * abs(len(a) - len(b))
                        if best is None or score < best[0]:
                            best = (score, a, b)
                lines = [best[1], best[2]] if best else [txt]
            else:
                lines = [txt]
            y = int(H * 0.60) - (len(lines)-1)*41
            ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            od.rounded_rectangle([(W*0.07)*SS, (y-58)*SS, (W*0.93)*SS, (y + 82*(len(lines)-1) + 58)*SS],
                                 radius=36*SS, fill=(24, 20, 16, 118))
            im.paste(Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"))
            d = ImageDraw.Draw(im)
            for ln in lines:
                TX(d, (W/2, y), ln, 62, fill=SUBC, outline=INK, ow=7)
                y += 82
            return

# ==================================================================
# 장면 1 — 인트로
# ==================================================================
def scene1(im, lt, dur, gt):
    d = ImageDraw.Draw(im)
    bg_base(im, BG)
    s = scl(lt, 0.2, 0.5)
    TX(d, (W/2, 600), "가입 혜택", int(140*s), fill=MUST, outline=INK, ow=9)
    pill(d, W/2, 760, "한눈에 보기", 64, bg=TERRA, fg=(255,252,245), s=scl(lt, 0.9))
    pill(d, W/2, 880, "2026. 5. 13. 회칙 기준", 38, bg=(255,252,245), s=scl(lt, 1.4))
    character(im, W/2, 1610, 1.45, expr="smile", pose="stand", t=lt)

# ==================================================================
# 장면 2 — 월 회비
# ==================================================================
def scene2(im, lt, dur, gt):
    d = ImageDraw.Draw(im)
    bg_base(im, BG)
    pill(d, W/2, 420, "월 회비", 56, bg=TERRA, fg=(255,252,245), s=scl(lt, 0.05))
    s1 = scl(lt, 0.35, 0.45)
    panel_card(d, (90, 510, W-90, 760), s1)
    if s1 > 0:
        TX(d, (170, 635), "정회원", 60, fill=INK, anchor="lm")
        TX(d, (W-170, 635), "3만원", 112*s1, fill=TERRA, anchor="rm")
    s2 = scl(lt, 1.9, 0.45)
    panel_card(d, (90, 800, W-90, 1050), s2)
    if s2 > 0:
        TX(d, (170, 925), "준회원", 60, fill=INK, anchor="lm")
        TX(d, (W-170, 925), "1만원", 112*s2, fill=SAGE, anchor="rm")
    character(im, 230, 1620, 1.15, expr="smile", pose="point", t=lt)

# ==================================================================
# 장면 3 — 경조사 (경사)
# ==================================================================
def scene3(im, lt, dur, gt):
    d = ImageDraw.Draw(im)
    bg_base(im, BG)
    pill(d, W/2, 420, "경조사 지원 — 경사", 48, bg=SAGE, fg=(255,255,255), s=scl(lt, 0.1))
    s1 = scl(lt, 0.5, 0.45)
    panel_card(d, (90, 510, W-90, 770), s1)
    if s1 > 0:
        TX(d, (150, 600), "본인 결혼", 54, fill=INK, anchor="lm")
        TX(d, (W-150, 700), "화환 + 축의금 20만원", 54*s1, fill=TERRA, anchor="rm")
    s2 = scl(lt, 3.2, 0.45)
    panel_card(d, (90, 820, W-90, 1070), s2)
    if s2 > 0:
        TX(d, (150, 945), "자녀 출산", 54, fill=INK, anchor="lm")
        TX(d, (W-150, 945), "현금 10만원", 62*s2, fill=SAGE, anchor="rm")
    character(im, W-230, 1620, 1.15, expr="smile", pose="thumbs", t=lt)

# ==================================================================
# 장면 4 — 조사 + 신청 기한
# ==================================================================
def scene4(im, lt, dur, gt):
    d = ImageDraw.Draw(im)
    bg_base(im, BG)
    pill(d, W/2, 420, "조사 + 신청 기한", 52, bg=MUST, s=scl(lt, 0.05))
    s = scl(lt, 0.4, 0.45)
    panel_card(d, (90, 510, W-90, 860), s)
    if s > 0:
        TX(d, (150, 600), "조사", 62, fill=INK, anchor="lm")
        TX(d, (W-150, 600), "조화 + 조의금 20만원", 52*s, fill=TERRA, anchor="rm")
        TX(d, (W/2, 780), "본인 · 배우자 · 부모 · 자녀 · 형제자매", 40, fill=INK)
    pill(d, W/2, 960, "신청 기한 12개월", 56, bg=TERRA, fg=(255,252,245), s=scl(lt, 2.9))
    character(im, 230, 1620, 1.15, expr="smile", pose="point", t=lt)

# ==================================================================
# 장면 5 — 복지 사업
# ==================================================================
def scene5(im, lt, dur, gt):
    d = ImageDraw.Draw(im)
    bg_base(im, BG)
    pill(d, W/2, 420, "복지 사업", 56, bg=SAGE, fg=(255,255,255), s=scl(lt, 0.1))
    s1 = scl(lt, 2.2, 0.45)
    panel_card(d, (90, 510, W-90, 780), s1)
    if s1 > 0:
        TX(d, (150, 600), "최초 부기장 임명", 50, fill=INK, anchor="lm")
        TX(d, (150, 690), "대형기 전환", 50, fill=INK, anchor="lm")
        TX(d, (W-160, 645), "기념품", 72*s1, fill=SAGE, anchor="rm")
    s2 = scl(lt, 6.3, 0.45)
    panel_card(d, (90, 820, W-90, 1080), s2)
    if s2 > 0:
        TX(d, (150, 945), "퇴직", 58, fill=INK, anchor="lm")
        TX(d, (W-160, 945), "50만원 상당", 58*s2, fill=TERRA, anchor="rm")
    character(im, W-230, 1620, 1.15, expr="smile", pose="stand", t=lt)

# ==================================================================
# 장면 6 — 기장 승격
# ==================================================================
def scene6(im, lt, dur, gt):
    d = ImageDraw.Draw(im)
    bg_base(im, BG)
    pill(d, W/2, 410, "기장 승격 축하 선물", 50, bg=MUST, s=scl(lt, 0.1))
    s = scl(lt, 0.75, 0.5)
    TX(d, (W/2, 600), "100만원", int(160*s), fill=TERRA, outline=INK, ow=8)
    TX(d, (W/2, 740), "지급 상한", 44, fill=CREAM)
    rows = [("가입 7년 이상", "100%", 1.00, 3.5),
            ("가입 6년", "75%", 0.75, 6.2),
            ("가입 5년", "50%", 0.50, 8.3)]
    for i, (lab, pct, ratio, t0) in enumerate(rows):
        y = 860 + i*105
        if lt < t0: continue
        srow = scl(lt, t0, 0.4)
        TX(d, (120, y), lab, 54, fill=CREAM, anchor="lm")
        TX(d, (W-120, y), pct, 70*srow, fill=MUST, anchor="rm")
        RR(d, (120, y+34, W-120, y+66), 16, fill=(96, 86, 75))
        wfull = (W-240) * ratio * min(1.0, max(0.0, (lt - t0 - 0.15) / 0.7))
        if wfull > 4:
            RR(d, (120, y+34, 120+wfull, y+66), 16, fill=SAGE)
    character(im, W/2, 1650, 1.3, expr="smile", pose="thumbs", t=lt)

# ==================================================================
# 장면 7 — 마무리
# ==================================================================
def scene7(im, lt, dur, gt):
    d = ImageDraw.Draw(im)
    bg_base(im, BG)
    confetti(d, lt)
    s = scl(lt, 0.2, 0.5)
    TX(d, (W/2, 560), "회칙 원문 확인", int(96*s), fill=MUST, outline=INK, ow=8)
    pill(d, W/2, 740, "문의 : 민경력 총무", 52, bg=SAGE, fg=(255,255,255), s=scl(lt, 2.4))
    TX(d, (W/2, 950), "감사합니다", 120, fill=CREAM, outline=INK, ow=8)
    character(im, W/2, 1640, 1.4, expr="proud", pose="thumbs", t=lt)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def render_frame(gt):
    im = Image.new("RGB", (W*SS, H*SS), BG)
    idx = 0
    for i, (st, en, _) in enumerate(SCENES):
        if st <= gt < en: idx = i; break
        if gt >= en: idx = i
    st, en, label = SCENES[idx]
    SCENE_FN[idx](im, gt-st, en-st, gt)
    d = ImageDraw.Draw(im)
    caption(im, gt)
    # 상단 고정 문구
    pill(d, W/2, 140, "민경력회 가입혜택", 44, bg=(255,252,245), fg=INK, padx=30, pady=12)
    return im.resize((W, H), Image.LANCZOS)

def main():
    if len(sys.argv) > 1 and sys.argv[1] == "png":
        for ts in sys.argv[2].split(","):
            g = float(ts)
            p = f"/tmp/mkr_prev_{g:.0f}.png"
            render_frame(g).save(p)
            print(p)
        return
    n = int(TOTAL*FPS)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", OUT]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for i in range(n):
        gt = i / FPS
        proc.stdin.write(render_frame(gt).tobytes())
        if i % 240 == 0:
            print(f"frame {i}/{n} ({gt:.1f}s)", flush=True)
    proc.stdin.close()
    proc.wait()
    print("완료:", OUT, f"{TOTAL:.2f}s · {n}frames")

if __name__ == "__main__":
    main()
