"""Carrossel ADCON (feed 1080x1350 lógico, render 1440x1800) no padrão do modelo3."""
import json, os, sys
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
import modelo3 as m
from modelo3 import P, F, Tela, rico, grad, sombra_logo, AZUL, AZUL_CARD, CIANO, OURO, BRANCO

W, H = 1080, 1350
M = 80  # margem


def fundo_foto(path):
    return m.foto(path, W, H)


def fundo_escuro(path):
    im = m.foto(path, W, H)
    im = im.filter(ImageFilter.GaussianBlur(P(18)))
    im = ImageEnhance.Brightness(im.convert("RGB")).enhance(0.55).convert("RGBA")
    lay = Image.new("RGBA", im.size, AZUL + (205,))
    im.alpha_composite(lay)
    return im


def selo(t, x, y, txt, cor=OURO, cort=AZUL):
    f = F("osw", "SemiBold", 34)
    w = t.w(txt, f)
    t.caixa((x, y, x + w + 36, y + 56), cor + (255,), 6)
    t.d.text((P(x + 18), P(y + 28)), txt, font=f, fill=cort, anchor="lm")
    return y + 56


def paragrafo(t, x, y, texto, maxw, s=38, cor=BRANCO, corb=OURO, lh=1.38):
    fn, fb = F("mont", "Medium", s), F("mont", "ExtraBold", s)
    for l in t.quebra(rico(texto, True), fn, fb, maxw):
        t.escreve(x, y, l, fn, fb, cor, corb, s * lh)
        y += s * lh
    return y


def caixa_texto(t, x, y, w, texto, cor_fundo=CIANO, cor=AZUL, corb=AZUL, s=38, pad=40):
    fn, fb = F("mont", "Medium", s), F("mont", "ExtraBold", s)
    ls = t.quebra(rico(texto, True), fn, fb, w - 2 * pad)
    h = len(ls) * s * 1.36 + 2 * pad - s * 0.2
    t.caixa((x, y, x + w, y + h), cor_fundo + (255,), 26)
    yy = y + pad
    for l in ls:
        t.escreve(x + pad, yy, l, fn, fb, cor, corb, s * 1.36)
        yy += s * 1.36
    return y + h


def rodape(img, t, n, tot):
    sombra_logo(img, (W - 230) / 2, H - 70 - 72, 230)
    f = F("mont", "Bold", 28)
    t.d.text((P(W - M), P(H - 70 - 36)), f"{n}/{tot}", font=f, fill=BRANCO + (200,), anchor="rm")
    if n < tot:
        t.d.text((P(M), P(H - 70 - 36)), "ARRASTE  →", font=F("mont", "Bold", 26), fill=OURO, anchor="lm")


def numero(t, x, y, n):
    f = F("osw", "Bold", 120)
    t.d.text((P(x), P(y)), f"{n:02d}", font=f, fill=OURO, anchor="lt")


def lista(t, x, y, w, itens, s=36, marcador="check"):
    fn, fb = F("mont", "SemiBold", s), F("mont", "ExtraBold", s)
    for it in itens:
        ls = t.quebra(rico(it, True), fn, fb, w - 90)
        h = len(ls) * s * 1.34 + 56
        t.caixa((x, y, x + w, y + h), AZUL_CARD + (240,), 22)
        cx, cy = x + 46, y + 28 + s * 0.67
        t.d.ellipse([P(cx - 22), P(cy - 22), P(cx + 22), P(cy + 22)], fill=OURO)
        if marcador == "check":
            t.d.line([(P(cx - 10), P(cy + 1)), (P(cx - 2), P(cy + 9)), (P(cx + 11), P(cy - 8))], fill=AZUL, width=P(6), joint="curve")
        else:
            t.d.text((P(cx), P(cy)), marcador, font=F("mont", "ExtraBold", 26), fill=AZUL, anchor="mm")
        yy = y + 28
        for l in ls:
            t.escreve(x + 90, yy, l, fn, fb, BRANCO, OURO, s * 1.34)
            yy += s * 1.34
        y += h + 22
    return y


def slide(sl, foto, n, tot):
    m.OCUP.clear()
    if sl.get("tipo") == "capa":
        img = fundo_foto(foto)
        # degradê lateral esquerdo para o texto
        g = Image.new("RGBA", img.size)
        d = ImageDraw.Draw(g)
        for x in range(img.size[0]):
            a = max(0, 225 - int(225 * (x / (img.size[0] * 0.66)) ** 1.8))
            d.line([(x, 0), (x, img.size[1])], fill=AZUL + (a,))
        img.alpha_composite(g)
        grad(img, 980, 1350, 0, 200)
        t = Tela(img)
        sombra_logo(img, M, 70, 240)
        y = selo(t, M, 430, sl["selo"]) + 34
        y = t.titulo_cond(M, y, sl["titulo"], 124, BRANCO, OURO, lh=1.0)
        y = paragrafo(t, M, y + 30, sl["sub"], 590, s=40)
        t.d.text((P(M), P(H - 70 - 36)), "ARRASTE  →", font=F("mont", "Bold", 30), fill=OURO, anchor="lm")
        t.d.text((P(W - M), P(H - 70 - 36)), f"{n}/{tot}", font=F("mont", "Bold", 28), fill=BRANCO, anchor="rm")
        return img
    img = fundo_escuro(foto)
    t = Tela(img)
    y = 110
    if sl.get("num"):
        numero(t, M, y - 10, sl["num"])
        selo(t, M + 170, y + 38, sl["selo"], CIANO, AZUL)
        y += 170
    else:
        y = selo(t, M, y, sl["selo"]) + 40
    y = t.titulo_cond(M, y, sl["titulo"], sl.get("ts", 96), BRANCO, OURO, lh=1.04) + 40
    if sl.get("texto"):
        y = paragrafo(t, M, y, sl["texto"], W - 2 * M, s=sl.get("s", 38)) + 34
    if sl.get("caixa"):
        y = caixa_texto(t, M, y, W - 2 * M, sl["caixa"]) + 30
    if sl.get("itens"):
        y = lista(t, M, y, W - 2 * M, sl["itens"], s=sl.get("s", 36), marcador=sl.get("marcador", "check"))
    if y > H - 170:
        raise ValueError(f"slide {n} estourou: y={y:.0f}")
    rodape(img, t, n, tot)
    return img


if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1]))
    out = os.environ.get("OUT", "carrossel")
    os.makedirs(out, exist_ok=True)
    tot = len(cfg["slides"])
    for i, sl in enumerate(cfg["slides"], 1):
        img = slide(sl, cfg["foto"], i, tot)
        nome = f"{out}/{cfg['prefixo']}-{i:02d}.jpg"
        img.convert("RGB").save(nome, quality=95, subsampling=0, optimize=True)
        print("ok", nome)
