"""Tela do modo "Mouse por gestos": uma janela pequena com a camera, a area
ativa, a bolinha que segue a mao e o estado. Nao toma decisoes: so mostra o
estado de `MouseGestos`. A janela e pequena de proposito, para nao cobrir o
programa em que se esta desenhando.
"""
import cv2

from desenho.visual import BRANCO, CINZA, FONTE, VERDE, _caixa, _texto

LARGURA_JANELA = 640
AMARELO, VERMELHO = (0, 220, 255), (60, 60, 255)


def desenhar(frame, ms, mao, fps, saida_nome, cor=None):
    h, w = frame.shape[:2]
    k = LARGURA_JANELA / float(w)
    img = cv2.resize(frame, (LARGURA_JANELA, int(h * k)), interpolation=cv2.INTER_AREA)
    H = img.shape[0]

    x0, y0, x1, y1 = (int(c * k) for c in ms.area)
    cv2.rectangle(img, (x0, y0), (x1, y1), VERDE if ms.ativo else CINZA, 1, cv2.LINE_AA)

    if mao is not None and ms.mao_presente:
        p = (mao.pontos * k).astype(int)
        cv2.line(img, tuple(p[4]), tuple(p[8]), VERDE if ms.pinca else CINZA, 1, cv2.LINE_AA)
    if ms.ponto is not None:
        c = (int(ms.ponto[0] * k), int(ms.ponto[1] * k))
        if ms.pinca:
            cv2.circle(img, c, 9, AMARELO if ms.pintando else VERDE, -1, cv2.LINE_AA)
        else:
            cv2.circle(img, c, 9, BRANCO, 2, cv2.LINE_AA)
        if ms.paz:
            cv2.circle(img, c, 15, AMARELO, 2, cv2.LINE_AA)

    _caixa(img, 0, H - 58, LARGURA_JANELA, H, 0.65)
    if not ms.ativo:
        estado, cor_estado = "PAUSADO (so visualiza)", CINZA
    elif ms.pintando:
        estado, cor_estado = "PINTANDO NA TELA", AMARELO
    else:
        estado, cor_estado = "MOUSE ATIVO", VERDE
    _texto(img, estado, (10, H - 36), 0.6, cor_estado, 2)
    if ms.pintando:
        _texto(img, "cor: %s | pincel %s | %.0f fps" % (
            cor, "pintando" if ms.pincel else "apagando" if ms.borracha else "-", fps),
            (250, H - 36), 0.45)
        dica = "pinca: pinta | paz: borracha | 3 dedos: cor | z desfaz | c limpa | s salva | q sai"
    else:
        botoes = " + ".join(sorted(ms.botoes)) or "-"
        _texto(img, "botao: %s | cliques E %d D %d | %.0f fps" % (
            botoes, ms.cliques["esquerdo"], ms.cliques["direito"], fps), (250, H - 36), 0.45)
        dica = "pinca: clique | paz: clique direito | p: pintar | a: pausa | q: sai | via %s" % saida_nome
    _texto(img, dica, (10, H - 12), 0.4, CINZA)
    if ms.msg_tempo > 0:
        _texto(img, ms.mensagem, (10, 24), 0.6, VERDE, 2)
    if not ms.mao_presente:
        msg = "Mao nao detectada - o mouse esta livre"
        (tw, th), _ = cv2.getTextSize(msg, FONTE, 0.6, 2)
        x, y = (LARGURA_JANELA - tw) // 2, H // 2
        _caixa(img, x - 10, y - th - 10, x + tw + 10, y + 10, 0.7)
        cv2.putText(img, msg, (x, y), FONTE, 0.6, VERMELHO, 2, cv2.LINE_AA)
    return img
