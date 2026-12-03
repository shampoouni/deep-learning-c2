"""Desenho da tela: camera + tela de desenho + barra de ferramentas + HUD.

Nao toma decisoes: apenas mostra o estado de `Aplicacao` e a `Mao` detectada,
para o usuario perceber o que a aplicacao entendeu. (Texto sem acentos porque
as fontes do OpenCV nao os suportam.)
"""
import cv2
import numpy as np

from desenho import logica
from desenho.logica import ALTURA_BARRA, Estado

FONTE = cv2.FONT_HERSHEY_SIMPLEX
VERDE, CINZA, BRANCO = (80, 220, 80), (170, 170, 170), (255, 255, 255)
COR_ESTADO = {
    Estado.SEM_MAO: (60, 60, 255),
    Estado.PARADO: (200, 200, 200),
    Estado.DESENHANDO: (80, 220, 80),
    Estado.APAGANDO: (0, 165, 255),
}


def _texto(img, txt, pos, escala=0.6, cor=BRANCO, esp=1):
    cv2.putText(img, txt, pos, FONTE, escala, (0, 0, 0), esp + 2, cv2.LINE_AA)
    cv2.putText(img, txt, pos, FONTE, escala, cor, esp, cv2.LINE_AA)


def _caixa(img, x0, y0, x1, y1, alfa=0.55):
    roi = img[y0:y1, x0:x1]
    img[y0:y1, x0:x1] = cv2.addWeighted(roi, 1 - alfa, np.zeros_like(roi), alfa, 0)


def _barra(img, app):
    _caixa(img, 0, 0, app.w, ALTURA_BARRA, 0.6)
    for b in app.botoes:
        x0, y0, x1, y1 = b.rect
        if b.cor is not None:
            cv2.rectangle(img, (x0, y0), (x1, y1), b.cor, -1)
            selecionado = b.acao == "cor:%d" % app.indice_cor
        else:
            cv2.rectangle(img, (x0, y0), (x1, y1), (70, 70, 70), -1)
            (tw, th), _ = cv2.getTextSize(b.rotulo, FONTE, 0.65, 2)
            cv2.putText(img, b.rotulo, ((x0 + x1 - tw) // 2, (y0 + y1 + th) // 2),
                        FONTE, 0.65, BRANCO, 2, cv2.LINE_AA)
            selecionado = False
        cv2.rectangle(img, (x0, y0), (x1, y1), BRANCO if selecionado else (30, 30, 30),
                      4 if selecionado else 1)
        # anel de progresso do "dwell" sobre o botao
        if b.acao == app.botao_dwell and app.dwell > 0:
            centro = ((x0 + x1) // 2, (y0 + y1) // 2)
            raio = min(x1 - x0, y1 - y0) // 2 - 4
            cv2.ellipse(img, centro, (raio, raio), 0, -90,
                        -90 + 360 * app.progresso_dwell, VERDE, 4, cv2.LINE_AA)


def _mao(img, mao, app):
    """Mostra o que a aplicacao entendeu: pinca, dedos e cursor."""
    if mao is not None and app.estado != Estado.SEM_MAO:
        p = mao.pontos.astype(int)
        cor_linha = VERDE if app.pinca else CINZA
        cv2.line(img, tuple(p[4]), tuple(p[8]), cor_linha, 2, cv2.LINE_AA)
        for i in (4, 8, 12):
            cv2.circle(img, tuple(p[i]), 6, cor_linha, -1, cv2.LINE_AA)
    if app.cursor is None:
        return
    c = (int(app.cursor[0]), int(app.cursor[1]))
    if app.estado == Estado.DESENHANDO:
        cv2.circle(img, c, app.espessura // 2 + 6, BRANCO, 2, cv2.LINE_AA)
        cv2.circle(img, c, max(1, app.espessura // 2), app.cor, -1, cv2.LINE_AA)
    elif app.estado == Estado.APAGANDO:
        cv2.circle(img, c, app.raio_borracha, (0, 165, 255), 2, cv2.LINE_AA)
    else:
        cv2.circle(img, c, 14, app.cor, 3, cv2.LINE_AA)
        cv2.circle(img, c, 2, BRANCO, -1, cv2.LINE_AA)


def _hud(img, app, fps):
    h = app.h
    _caixa(img, 0, h - 62, app.w, h, 0.6)
    _texto(img, app.estado.value, (14, h - 36), 0.8, COR_ESTADO[app.estado], 2)
    _texto(img, "espessura %d | tracos %d | salvos %d | %.0f fps"
           % (app.espessura, app.tracos, app.salvos, fps), (260, h - 36), 0.6)
    _texto(img, "PINCA: desenhar | PAZ (2 dedos): borracha | cursor parado no botao: acionar"
                " | teclas: z desfaz, c limpa, s salva, q sai",
           (14, h - 12), 0.45, CINZA)
    if app.msg_tempo > 0:
        _texto(img, app.mensagem, (14, ALTURA_BARRA + 30), 0.8, VERDE, 2)


def _miniatura(img, app):
    """Confirmacao do Salvar: miniatura do desenho salvo no canto da tela."""
    if app.t_miniatura <= 0 or app.miniatura is None:
        return
    mw, mh = app.w // 4, app.h // 4
    mini = cv2.resize(app.miniatura, (mw, mh), interpolation=cv2.INTER_AREA)
    quadro = np.full_like(mini, 45)                 # fundo cinza: tinta branca aparece
    tinta = mini.max(axis=2) > 10
    quadro[tinta] = mini[tinta]
    x1, y1 = app.w - 16, app.h - 62 - 16            # logo acima do HUD
    x0, y0 = x1 - mw, y1 - mh
    img[y0:y1, x0:x1] = quadro
    cv2.rectangle(img, (x0 - 2, y0 - 2), (x1 + 1, y1 + 1), BRANCO, 2)
    _texto(img, "desenho salvo (%d)" % app.salvos, (x0, y0 - 10), 0.55, VERDE, 1)


def _aviso_sem_mao(img, app):
    msg = "Mao nao detectada - mostre a mao para a camera"
    (tw, th), _ = cv2.getTextSize(msg, FONTE, 0.9, 2)
    x, y = (app.w - tw) // 2, app.h // 2
    _caixa(img, x - 20, y - th - 20, x + tw + 20, y + 20, 0.7)
    cv2.putText(img, msg, (x, y), FONTE, 0.9, (60, 60, 255), 2, cv2.LINE_AA)


def desenhar(frame, app, mao, fps):
    saida = frame.copy()
    mascara = app.canvas.max(axis=2) > 30        # onde ha tinta
    saida[mascara] = app.canvas[mascara]
    _barra(saida, app)
    _mao(saida, mao, app)
    _hud(saida, app, fps)
    _miniatura(saida, app)
    if app.estado == Estado.SEM_MAO:
        _aviso_sem_mao(saida, app)
    if app.t_flash > 0:                            # "flash" de foto ao salvar
        a = 0.6 * app.t_flash / logica.TEMPO_FLASH
        saida = cv2.addWeighted(saida, 1 - a, np.full_like(saida, 255), a, 0)
    return saida
