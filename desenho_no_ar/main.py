"""Desenho no Ar - C2 de Visao Computacional (FAESA 2026/2)

Execucao:   pip install -r requirements.txt
            python main.py                  (webcam 0)
            python main.py --camera 1       (outra camera)
            python main.py --video clipe.mp4

Teclas: q/ESC sai | z desfaz | c limpa | + / - muda a espessura

Creditos: modelo hand_landmarker.task do MediaPipe (Google, Apache 2.0).
Estrutura inspirada no Fruit Ninja da Aula 12 (maos.py / logica.py / visual.py).
"""
import argparse
import sys
import time

import cv2

from logica import Aplicacao
from maos import RastreadorMao
from visual import desenhar


def abrir_camera(indice, largura, altura):
    """Tenta abrir a camera com varios backends (no Windows, o padrao falha
    em muitas webcams). Se o indice pedido nao funcionar, testa os outros."""
    if sys.platform.startswith("win"):
        backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
    else:
        backends = [cv2.CAP_ANY]
    indices = [indice] + [i for i in range(4) if i != indice]

    for i in indices:
        for backend in backends:
            cap = cv2.VideoCapture(i, backend)
            if not cap.isOpened():
                cap.release()
                continue
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, largura)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, altura)
            for _ in range(15):               # as primeiras leituras podem falhar
                ok, frame = cap.read()
                if ok and frame is not None:
                    print("Camera %d aberta (backend %d)" % (i, backend))
                    return cap, frame
                time.sleep(0.05)
            cap.release()
    return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--video", type=str, default=None)
    ap.add_argument("--largura", type=int, default=1280)
    ap.add_argument("--altura", type=int, default=720)
    args = ap.parse_args()

    if args.video:
        cap = cv2.VideoCapture(args.video)
        ok, frame = cap.read()
    else:
        cap, frame = abrir_camera(args.camera, args.largura, args.altura)
    if cap is None or frame is None:
        raise SystemExit("Nao foi possivel abrir a camera/video. Feche outros "
                         "programas que usam a camera e confira as permissoes "
                         "do Windows.")

    h, w = frame.shape[:2]
    app = Aplicacao(w, h)
    rastreador = RastreadorMao()
    t0 = anterior = time.monotonic()
    fps = 0.0

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if not args.video:
            frame = cv2.flip(frame, 1)        # efeito espelho para a camera

        agora = time.monotonic()
        dt = max(agora - anterior, 1e-3)
        anterior = agora
        fps = 0.9 * fps + 0.1 / dt if fps else 1 / dt

        mao = rastreador.processar(frame, (agora - t0) * 1000)   # visao
        app.atualizar(mao, dt)                                   # regras
        cv2.imshow("Desenho no Ar", desenhar(frame, app, mao, fps))  # tela

        tecla = cv2.waitKey(1) & 0xFF
        if tecla in (ord("q"), 27):
            break
        elif tecla == ord("z"):
            app.desfazer()
        elif tecla == ord("c"):
            app.limpar()
        elif tecla in (ord("+"), ord("=")):
            app.mais_espessura(+3)
        elif tecla in (ord("-"), ord("_")):
            app.mais_espessura(-3)

    rastreador.fechar()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
