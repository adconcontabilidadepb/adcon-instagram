"""ADCON – 3 modelos de arte no estilo do perfil @adconcontabilidade.pb.
CARD   : foto limpa + cartão azul arredondado (título condensado) + caixa dourada + logo embaixo
FAIXAS : logo no topo + título condensado à esquerda + textos em faixas azuis (marca-texto)
TOPO   : título Montserrat no topo + foto no meio + logo + lista em faixas embaixo
Coordenadas lógicas em largura 1080; render em 1440."""
import json, os, re, sys, zlib
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageOps, ImageFilter

S = 1440 / 1080
AQUI = os.path.dirname(os.path.abspath(__file__))
def _fonte(nome, padrao):
    local = os.path.join(AQUI, "fontes", nome)
    return local if os.path.exists(local) else padrao


FONTES = {
    "mont": _fonte("Montserrat[wght].ttf", "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"),
    "osw": _fonte("Oswald.ttf", "/home/claude/fonts/Oswald.ttf"),
}
AZUL = (11, 46, 74)
AZUL_CARD = (16, 54, 92)
AZUL_FAIXA = (34, 112, 178)
CIANO = (88, 190, 240)
OURO = (214, 162, 58)
BRANCO = (255, 255, 255)
LOGO = Image.open(os.path.join(AQUI, "logo-white.png")).convert("RGBA")
_c = {}
OCUP = []  # áreas com texto/logo da arte atual (coordenadas lógicas)


def F(nome, peso, s):
    k = (nome, peso, round(s * S))
    if k not in _c:
        f = ImageFont.truetype(FONTES[nome], k[2])
        f.set_variation_by_name(peso)
        _c[k] = f
    return _c[k]


def P(v):
    return round(v * S)


def foto(path, W, H, espelhar=False):
    W, H = P(W), P(H)
    hd = path.replace(".jpg", "_hd.jpg")
    im = Image.open(hd if os.path.exists(hd) else path).convert("RGB")
    if espelhar:
        im = ImageOps.mirror(im)
    im = ImageOps.fit(im, (W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=3))
    im = ImageEnhance.Contrast(im).enhance(1.05)
    return im.convert("RGBA")


def grad(img, y0, y1, a0, a1, cor=AZUL):
    """degradê vertical de y0 a y1 (lógico) indo de alpha a0 a a1; abaixo de y1 mantém a1."""
    W, H = img.size
    g = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(g)
    Y0, Y1 = P(y0), P(y1)
    for y in range(H):
        if y < min(Y0, Y1) and Y0 < Y1:
            a = a0
        if Y1 > Y0:
            t = 0 if y <= Y0 else 1 if y >= Y1 else (y - Y0) / (Y1 - Y0)
        else:  # degradê de cima: forte em cima
            t = 0 if y >= Y0 else 1 if y <= Y1 else (Y0 - y) / (Y0 - Y1)
        a = a0 + (a1 - a0) * (t ** 1.2)
        if a > 0:
            d.line([(0, y), (W, y)], fill=cor + (int(a),))
    img.alpha_composite(g)


def sombra_logo(img, x, y, w):
    lg = LOGO.resize((P(w), round(LOGO.height * P(w) / LOGO.width)), Image.LANCZOS)
    sh = Image.new("RGBA", lg.size, (0, 0, 0, 0))
    sh.putalpha(lg.getchannel("A").point(lambda v: int(v * 0.55)))
    sh = sh.filter(ImageFilter.GaussianBlur(P(6)))
    img.alpha_composite(sh, (P(x), P(y) + P(3)))
    img.alpha_composite(lg, (P(x), P(y)))
    OCUP.append((x, y, x + w, y + lg.height / S))
    return lg.height / S


def nbsp(t):
    t = re.sub(r"R\$ (?=\d)", "R$\u00a0", t)
    return re.sub(r"(\d) (mil|horas|dias|meses)\b", "\\1\u00a0\\2", t)


AUTO = re.compile(r"(?<![\d/º])(R\$\u00a0[\d.,]+(?:\u00a0mil)?|\d+%|\d{1,2}º?/\d{1,2}(?:/\d{2,4})?|\d+\u00a0(?:horas|dias|meses))(?![\d/])")


def rico(t, auto=False):
    t = nbsp(t)
    if auto and "**" not in t:
        t = AUTO.sub(lambda m: f"**{m.group(1)}**", t)
    out = []
    for i, parte in enumerate(re.split(r"\*\*(.+?)\*\*", t)):
        if parte:
            out.append((parte, bool(i % 2)))
    return out


class Tela:
    def __init__(self, img):
        self.img = img
        self.d = ImageDraw.Draw(img)
        self.ocup = OCUP

    def w(self, t, f):
        return self.d.textlength(t, font=f) / S

    def quebra(self, partes, fn, fb, maxw):
        """partes [(texto, forte)] -> linhas [[(texto, forte)]]"""
        pal = []
        for t, b in partes:
            pal += [(x, b) for x in re.findall(r"[^ ]+ *| +", t)]
        linhas, cur, larg = [], [], 0
        for x, b in pal:
            f = fb if b else fn
            lw = self.w(x.rstrip(), f)
            if cur and larg + lw > maxw:
                linhas.append(cur)
                cur, larg = [], 0
                x = x.lstrip()
            cur.append((x, b))
            larg += self.w(x, f)
        if cur:
            linhas.append(cur)
        return [[(t.rstrip() if i == len(l) - 1 else t, b) for i, (t, b) in enumerate(l)] for l in linhas]

    def larg_linha(self, l, fn, fb):
        return sum(self.w(t, fb if b else fn) for t, b in l)

    def escreve(self, x, y, l, fn, fb, cn, cb, alt):
        self.ocup.append((x, y, x + self.larg_linha(l, fn, fb), y + alt))
        for t, b in l:
            f = fb if b else fn
            self.d.text((P(x), P(y + alt / 2)), t, font=f, fill=cb if b else cn, anchor="lm")
            x += self.w(t, f)

    def caixa(self, box, cor, r=0):
        x0, y0, x1, y1 = box
        self.ocup.append((x0, y0, x1, y1))
        lay = Image.new("RGBA", self.img.size)
        ImageDraw.Draw(lay).rounded_rectangle([P(x0), P(y0), P(x1), P(y1)], radius=P(r), fill=cor)
        self.img.alpha_composite(lay)
        self.d = ImageDraw.Draw(self.img)

    def titulo_cond(self, x, y, linhas, s, cor=BRANCO, cor2=None, lh=1.04, alinhar="esq", cx=None):
        f = F("osw", "Bold", s)
        for t, destaque in linhas:
            c = (cor2 or cor) if destaque else cor
            tw = self.w(t, f)
            x0 = cx - tw / 2 if alinhar == "centro" else x
            self.ocup.append((x0, y, x0 + tw, y + s * lh))
            if alinhar == "centro":
                self.d.text((P(cx), P(y + s * lh / 2)), t, font=f, fill=c, anchor="mm")
            else:
                self.d.text((P(x), P(y + s * lh / 2)), t, font=f, fill=c, anchor="lm")
            y += s * lh
        return y


def var(p, n, sal=""):
    """variação estável por peça (para não ficar tudo igual)."""
    return zlib.crc32((p["id"] + sal).encode()) % n


def linhas_titulo(p):
    return [(t, tuple(c) != BRANCO) for t, c in p.get("titulo", [])]


def corpo(p):
    """textos de apoio da peça, em formato rico."""
    if p["formato"] == "feed":
        return p.get("sub", ""), ["• " + x for x in (p.get("faixas") or [i[1] for i in p.get("itens", [])])]
    itens = [f"**{n}**  {t}" for n, t in p.get("itens") or []]
    return p.get("texto", ""), itens


# --------------------------------------------------------------------------- CARD
def card(p, W, H, topo, base, vert="topo", lado="esq"):
    img = foto(p["foto"], W, H, p.get("espelhar", False))
    grad(img, H - 560, H, 0, 170)
    t = Tela(img)
    x, y, cw, pad = 56, topo, (690 if H > 1500 else 650), 44
    if lado == "dir":
        x = W - 56 - cw
    s = 104 if H > 1500 else 92
    if p.get("tipo", "") == "mito":
        tit = [("MITO OU VERDADE?", True)]
        frase = "“" + p["frase"] + "”"
        fq = F("osw", "SemiBold", 62 if H > 1500 else 54)
        lq = t.quebra([(frase.upper(), False)], fq, fq, cw - 2 * pad)
        alt = 54 + 14 + len(lq) * (fq.size / S) * 1.08
    else:
        tit = linhas_titulo(p)
        while max(t.w(l, F("osw", "Bold", s)) for l, _ in tit) > cw - 2 * pad:
            s -= 2
        alt = len(tit) * s * 1.1
    # caixa dourada
    sub, itens = corpo(p)
    fz = 42 if H > 1500 else 38
    fn, fb = F("mont", "SemiBold", fz), F("mont", "ExtraBold", fz)
    gw = cw - 40
    gl = []
    if p.get("destaque") and p.get("tipo", "") != "mito":
        gl += t.quebra([(nbsp(p["destaque"]), True)], fb, fb, gw - 2 * 34)
    if p.get("tipo", "") == "mito":
        gl += t.quebra([("É MITO! ", True)] + rico(sub, True), fn, fb, gw - 2 * 34)
    elif sub:
        gl += t.quebra(rico(sub, True), fn, fb, gw - 2 * 34)
    for it in itens:
        gl += t.quebra(rico(it), fn, fb, gw - 2 * 34)
    lhz = fz * 1.32
    galt = len(gl) * lhz + 2 * 30
    if vert == "baixo":
        lw0 = 300 if H > 1500 else 270
        fundo_bloco = H - base - LOGO.height * lw0 / LOGO.width - 40
        y = fundo_bloco - (alt + 2 * pad + 20 - 26 + (galt if gl else 26))
        if y < topo:
            raise ValueError("card alto")
    # cartão azul
    t.caixa((x, y, x + cw, y + alt + 2 * pad + 20), [AZUL_CARD, AZUL, (22, 72, 120)][var(p, 3, "card")] + (250,), r=[46, 30, 56][var(p, 3, "r")])
    yy = y + pad
    if p.get("tipo", "") == "mito":
        f1 = F("mont", "ExtraBold", 34)
        t.d.text((P(x + pad), P(yy + 27)), "MITO OU VERDADE?", font=f1, fill=CIANO, anchor="lm")
        yy += 54 + 14
        for l in lq:
            t.d.text((P(x + pad), P(yy + fq.size / S * 1.08 / 2)), "".join(a for a, _ in l), font=fq, fill=BRANCO, anchor="lm")
            yy += fq.size / S * 1.08
    else:
        t.titulo_cond(x + pad, yy, tit, s, BRANCO, [CIANO, OURO][var(p, 2, "tit")], lh=1.1)
    gy = y + alt + 2 * pad + 20 - 26
    if gl:
        gx = x + 34
        cx_cor = [OURO, CIANO, BRANCO][var(p, 3, "caixa")]
        t.caixa((gx, gy, gx + gw, gy + galt), cx_cor + (255,), r=[38, 24, 46][var(p, 3, "r")])
        yy = gy + 30
        for l in gl:
            t.escreve(gx + 34, yy, l, fn, fb, AZUL, AZUL, lhz)
            yy += lhz
        gy += galt
    if vert == "topo" and gy > H - base - 200:
        raise ValueError("card alto")
    lw = 300 if H > 1500 else 270
    lh = LOGO.height * lw / LOGO.width
    sombra_logo(img, (W - lw) / 2, H - base - lh, lw)
    return img


# --------------------------------------------------------------------------- FAIXAS
def faixas(p, W, H, topo, base, logo="topo", k=1.0):
    img = foto(p["foto"], W, H, p.get("espelhar", False))
    t = Tela(img)
    lw = 260 if H > 1500 else 240
    lh = LOGO.height * lw / LOGO.width
    x = 60
    sub, itens = corpo(p)
    fz = (42 if H > 1500 else 38) * k
    fn, fb = F("mont", "SemiBold", fz), F("mont", "ExtraBold", fz)
    maxw = W - 2 * x - 40
    tl = []
    if p.get("tipo", "") == "mito":
        tl += t.quebra(rico("É MITO! " + sub, True), fn, fb, maxw)
    elif sub:
        tl += t.quebra(rico(sub, True), fn, fb, maxw)
    bars = [(l, False) for l in tl] + [(l, True) for it in itens for l in t.quebra(rico(it), fn, fb, maxw)]
    bh = fz + 22
    # título
    if p.get("tipo", "") == "mito":
        selo = "MITO OU VERDADE?"
        tit = [(l.upper(), False) for l in []]
        fq = F("osw", "Bold", 70 if H > 1500 else 62)
        ql = t.quebra([("“" + p["frase"].upper() + "”", False)], fq, fq, W - 2 * x)
        tit = [("".join(a for a, _ in l), False) for l in ql]
        s = fq.size / S
    else:
        selo = p.get("selo", "")
        tit = linhas_titulo(p)
        s = (132 if H > 1500 else 116) * k
        while max(t.w(l, F("osw", "Bold", s)) for l, _ in tit) > W - 2 * x:
            s -= 2
    sf = 44 * k
    alt = (sf + 18) + 18 + len(tit) * s * 1.1
    if p.get("destaque") and p.get("tipo", "") != "mito":
        alt += 20 + 64 + 18
    alt += 26 + len(bars) * (bh + 6)
    if logo == "base":
        alt += 36 + lh
    y = H - base - alt
    grad(img, y - 380, y + 120, 0, 225)
    if logo == "topo":
        grad(img, topo + lh + 120, 0, 0, 120, AZUL)
    t.d = ImageDraw.Draw(img)
    if logo == "topo":
        sombra_logo(img, (W - lw) / 2, topo, lw)
    else:
        sombra_logo(img, x, H - base - lh, lw)
    t.d = ImageDraw.Draw(img)
    # selo em faixa azul
    fs = F("osw", "Medium", sf)
    sw = t.w(selo.upper(), fs)
    sc = var(p, 2, "selo")
    t.caixa((x, y, x + sw + 32, y + sf + 18), [AZUL_FAIXA, OURO][sc] + (255,))
    t.d.text((P(x + 16), P(y + (sf + 18) / 2)), selo.upper(), font=fs, fill=[BRANCO, AZUL][sc], anchor="lm")
    y += sf + 18 + 18
    y = t.titulo_cond(x, y, tit, s, BRANCO, [BRANCO, CIANO][var(p, 2, "ft")], lh=1.1)
    if p.get("destaque") and p.get("tipo", "") != "mito":
        y += 20
        fd = F("osw", "Bold", 52)
        dw = t.w(nbsp(p["destaque"]), fd)
        t.caixa((x, y, x + dw + 36, y + 64), CIANO + (255,))
        t.d.text((P(x + 18), P(y + 32)), nbsp(p["destaque"]), font=fd, fill=AZUL, anchor="lm")
        y += 64 + 18
    y += 26
    for l, item in bars:
        w = t.larg_linha(l, fn, fb) + 28
        t.caixa((x, y, x + w, y + bh), (AZUL_FAIXA if item else AZUL_CARD) + (250,))
        t.escreve(x + 14, y, l, fn, fb, BRANCO, BRANCO if item else CIANO, bh)
        y += bh + 6
    return img


# --------------------------------------------------------------------------- TOPO
def topo_(p, W, H, topo, base):
    img = foto(p["foto"], W, H, p.get("espelhar", False))
    t = Tela(img)
    cx = W / 2
    sub, itens = corpo(p)
    # bloco de cima
    tit = linhas_titulo(p) if p.get("tipo", "") != "mito" else [("MITO OU", False), ("VERDADE?", True)]
    s = 78 if H > 1500 else 70
    while max(t.w(l, F("mont", "ExtraBold", s)) for l, _ in tit) > W - 120:
        s -= 2
    fsz = 36 if H > 1500 else 34
    fn, fb = F("mont", "Medium", fsz), F("mont", "ExtraBold", fsz)
    subt = ("“" + p["frase"] + "”") if p.get("tipo", "") == "mito" else sub
    sl = t.quebra(rico(subt, True), fn, fb, W - 160) if subt and (p.get("tipo", "") == "mito" or p["formato"] == "feed") else []
    alt_top = len(tit) * s * 1.1 + (20 + len(sl) * fsz * 1.3 if sl else 0)
    if p.get("destaque"):
        alt_top += 22 + 70
    grad(img, topo + alt_top + 320, topo + alt_top + 30, 0, 238, AZUL)
    t.d = ImageDraw.Draw(img)
    y = topo
    for l, dest in tit:
        tw = t.w(l, F("mont", "ExtraBold", s))
        OCUP.append((cx - tw / 2, y, cx + tw / 2, y + s * 1.1))
        t.d.text((P(cx), P(y + s * 1.1 / 2)), l, font=F("mont", "ExtraBold", s), fill=CIANO if dest else BRANCO, anchor="mm")
        y += s * 1.1
    if sl:
        y += 20
        for l in sl:
            t.escreve(cx - t.larg_linha(l, fn, fb) / 2, y, l, fn, fb, BRANCO, CIANO, fsz * 1.3)
            y += fsz * 1.3
    if p.get("destaque"):
        y += 22
        d = nbsp(p["destaque"]) if p.get("tipo", "") != "mito" else "É MITO!"
        fd = F("mont", "ExtraBold", 44)
        dw = t.w(d, fd) + 44
        t.caixa((cx - dw / 2, y, cx + dw / 2, y + 70), [CIANO, OURO][var(p, 2, "td")] + (255,), r=[0, 35][var(p, 2, "tr")])
        t.d.text((P(cx), P(y + 35)), d, font=fd, fill=AZUL, anchor="mm")
    # bloco de baixo: logo + faixas
    fz = 31 if H > 1500 else 29
    fn2, fb2 = F("mont", "Medium", fz), F("mont", "ExtraBold", fz)
    bars = []
    if itens:
        for it in itens:
            bars.append(t.quebra(rico(it), fn2, fb2, W - 200))
    elif p.get("tipo", "") != "mito" and sub and p["formato"] != "feed":
        bars = [[l] for l in t.quebra(rico(sub, True), fn2, fb2, W - 200)]
    elif p.get("tipo", "") == "mito":
        bars = [[l] for l in t.quebra(rico(sub, True), fn2, fb2, W - 200)]
    bh = fz * 1.3
    alt_b = sum(len(b) * bh + 20 + 8 for b in bars)
    lw = 260 if H > 1500 else 240
    lh = LOGO.height * lw / LOGO.width
    yb = H - base - alt_b
    grad(img, yb - lh - 260, yb, 0, 225)
    t.d = ImageDraw.Draw(img)
    sombra_logo(img, cx - lw / 2, yb - lh - 34, lw)
    t.d = ImageDraw.Draw(img)
    wmax = max((t.larg_linha(l, fn2, fb2) for b in bars for l in b), default=0) + 40
    for b in bars:
        h = len(b) * bh + 20
        t.caixa((cx - wmax / 2, yb, cx + wmax / 2, yb + h), AZUL_CARD + (235,))
        yy = yb + 10
        for l in b:
            t.escreve(cx - wmax / 2 + 20, yy, l, fn2, fb2, BRANCO, CIANO, bh)
            yy += bh
        yb += h + 8
    return img


MODELOS = {"card": card, "faixas": faixas, "topo": topo_}


def escolhe(p, i):
    if p.get("modelo"):
        return p["modelo"]
    if p["formato"] == "feed":
        return ["card", "faixas"][i % 2]
    if p.get("tipo", "") == "mito":
        return "card"
    return ["faixas", "card"][var(p, 2, "modelo")]


FACES = json.load(open(os.path.join(AQUI, "faces.json"))) if os.path.exists(os.path.join(AQUI, "faces.json")) else {}
SEM_ESPELHO = {"A", "C", "F", "T"}  # fotos com números/letras


def rostos(p, W):
    out = []
    for x, y, w, h in FACES.get(os.path.basename(p["foto"]), []):
        if p.get("espelhar"):
            x = W - x - w
        m = 0.12
        out.append((x - w * m, y - h * m, x + w * (1 + m), y + h * (1 + m)))
    return out


def colisao(rects, faces):
    tot = 0
    for fx0, fy0, fx1, fy1 in faces:
        for x0, y0, x1, y1 in rects:
            iw, ih = min(x1, fx1) - max(x0, fx0), min(y1, fy1) - max(y0, fy0)
            if iw > 0 and ih > 0:
                tot += iw * ih / ((fx1 - fx0) * (fy1 - fy0))
    return tot


def tenta(p, m, kw, W, H, topo, base):
    OCUP.clear()
    img = MODELOS[m](p, W, H, topo, base, **kw)
    return img, colisao(list(OCUP), rostos(p, W))


def render(p, i, out):
    W, H = (1080, 1350) if p["formato"] == "feed" else (1080, 1920)
    topo, base = (70, 70) if p["formato"] == "feed" else (230, 290)
    m = escolhe(p, i)
    def variantes_de(mm):
        if mm == "card":
            return [("card", {"vert": v, "lado": l}) for v in ("topo", "baixo") for l in ("esq", "dir")]
        if mm == "faixas":
            return [("faixas", {}), ("faixas", {"k": 0.86}), ("faixas", {"logo": "base"}), ("faixas", {"logo": "base", "k": 0.82})]
        return [(mm, {})]
    pref = variantes_de(m)
    if p.get("kw"):
        pref = [(m, p["kw"])] + pref
    outros = [c for mm in ("card", "faixas") if mm != m for c in variantes_de(mm)]
    fotos = [p]
    if os.path.basename(p["foto"])[0] not in SEM_ESPELHO and FACES.get(os.path.basename(p["foto"])):
        q = dict(p)
        q["espelhar"] = not p.get("espelhar", False)
        fotos.append(q)
    ordem = [(pv, c) for pv in fotos for c in pref] + [(pv, c) for pv in fotos for c in outros]
    melhor = None
    for pv, (mm, kw) in ordem:
        try:
            img, c = tenta(pv, mm, kw, W, H, topo, base)
        except ValueError:
            continue
        if melhor is None or c < melhor[1] - 1e-6:
            melhor = (img, c, mm, kw, pv.get("espelhar", False))
        if c == 0:
            break
    img, c, mm, kw, esp = melhor
    img.convert("RGB").save(f"{out}/{p['arquivo']}", quality=95, subsampling=0, optimize=True)
    return f"{mm} {kw} espelho={esp} colisao={c:.2f}"


if __name__ == "__main__":
    out = os.environ.get("OUT", "modelo3")
    os.makedirs(out, exist_ok=True)
    pecas = json.load(open(sys.argv[1]))
    ids = sys.argv[2:]
    feeds = 0
    for p in pecas:
        if ids and p["id"] not in ids:
            continue
        i = feeds if p["formato"] == "feed" else 0
        print("ok", p["id"], render(p, i, out))
        if p["formato"] == "feed":
            feeds += 1
