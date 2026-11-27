"""Detecta rostos numa foto (coordenadas na largura lógica 1080) e grava em faces.json.
Uso: python3 detecta_rostos.py FOTO.jpg [FOTO2.jpg ...]   (requer opencv-python-headless<5)"""
import cv2, json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
arq = os.path.join(AQUI, "faces.json")
res = json.load(open(arq)) if os.path.exists(arq) else {}
for f in sys.argv[1:]:
    im = cv2.imread(f); h, w = im.shape[:2]
    det = cv2.FaceDetectorYN.create(os.path.join(AQUI, "yunet.onnx"), "", (w, h), 0.6)
    _, faces = det.detect(im); k = 1080 / w
    res[os.path.basename(f)] = [[int(v * k) for v in r[:4]] for r in (faces if faces is not None else [])]
    print(f, res[os.path.basename(f)])
json.dump(res, open(arq, "w"))
