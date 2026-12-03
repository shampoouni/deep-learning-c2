"""Tela do modo "Controle por gestos": joystick virtual, teclas e avisos.

Nao toma decisoes: so mostra o estado de `Controle` para o usuario perceber
o que a aplicacao entendeu e quais teclas estao sendo enviadas.
"""
import math

import cv2

from controle.logica import Estado, Gesto, TECLAS_ACAO
from desenho.visual import BRANCO, CINZA, FONTE, VERDE, _aviso_sem_mao, _caixa, _texto

AMARELO, VERMELHO, ESCURO = (0, 220, 255), (60, 60, 255), (60, 60, 60)
COR_ESTADO = {Estado.DESARMADO: CINZA, Estado.CONTAGEM: AMARELO, Estado.ARMADO: VERDE}
SETAS = {"cima": (0, -1), "baixo": (0, 1), "esquerda": (-1, 0), "direita": (1, 0)}


def _joystick(img, ctl):
    """Zona morta e alcance em volta do ponto neutro, com a mao como 'manche'."""
    c = (int(ctl.neutro[0]), int(ctl.neutro[1]))
    cv2.circle(img, c, int(ctl.raio_alcance), CINZA, 1, cv2.LINE_AA)
    cv2.circle(img, c, int(ctl.raio_zona_morta), BRANCO, 2, cv2.LINE_AA)
    cv2.drawMarker(img, c, BRANCO, cv2.MARKER_CROSS, 14, 1)
    if ctl.posicao is None:
        return
    p = (int(ctl.posicao[0]), int(ctl.posicao[1]))
    ativo = bool(ctl.direcoes)
    cor = VERDE if ativo else BRANCO
    cv2.line(img, c, p, cor, 3, cv2.LINE_AA)
    cv2.circle(img, p, 16, cor, -1 if ativo else 3, cv2.LINE_AA)


def _apontador(img, ctl, mao):
    """Modo apontar: seta saindo da base do indicador na direcao apontada."""
    if mao is None or ctl.apontamento is None:
        return
    base = mao.pontos[5]
    u = ctl.apontamento
    ponta = base + u * 2.2 * mao.tamanho
    cor = VERDE if ctl.direcoes else BRANCO
    cv2.arrowedLine(img, (int(base[0]), int(base[1])), (int(ponta[0]), int(ponta[1])),
                    cor, 4, cv2.LINE_AA, tipLength=0.25)


def _cruz(img, ctl, centro, tam=34):
    """Direcional na tela: acende a seta que esta pressionada."""
    cx, cy = centro
    for nome, (dx, dy) in SETAS.items():
        x, y = cx + dx * tam, cy + dy * tam
        ligada = nome in ctl.direcoes
        cv2.rectangle(img, (x - 15, y - 15), (x + 15, y + 15),
                      VERDE if ligada else ESCURO, -1)
        ponta = (x + dx * 9, y + dy * 9)
        base = (x - dx * 9, y - dy * 9)
        cv2.arrowedLine(img, base, ponta, BRANCO, 2, cv2.LINE_AA, tipLength=0.6)
    cv2.circle(img, (cx, cy), 8, ESCURO, -1)


def _botoes(img, ctl, x, y):
    nomes = {"confirmar": "PINCA", "cancelar": "PAZ", "menu": "PUNHO"}
    for i, (acao, tecla) in enumerate(TECLAS_ACAO.items()):
        x0 = x + i * 96
        ligado = ctl.acao == acao and ctl.mao_presente
        cv2.rectangle(img, (x0, y), (x0 + 86, y + 60), VERDE if ligado else ESCURO, -1)
        _texto(img, tecla.upper(), (x0 + 32, y + 30), 0.9, BRANCO, 2)
        _texto(img, nomes[acao], (x0 + 8, y + 52), 0.45, BRANCO)


def _painel(img, ctl, fps):
    h, w = ctl.h, ctl.w
    _caixa(img, 0, h - 150, w, h, 0.6)
    _cruz(img, ctl, (70, h - 80))
    _botoes(img, ctl, 150, h - 125)
    _texto(img, ctl.estado.value, (460, h - 110), 0.8, COR_ESTADO[ctl.estado], 2)
    gesto = ctl.gesto.value if ctl.mao_presente else "-"
    teclas = " ".join(sorted(ctl.teclas_do_gesto)) or "-"
    if ctl.estado != Estado.ARMADO and ctl.teclas_do_gesto:
        teclas += " (nao enviadas)"
    _texto(img, "gesto: %s | teclas: %s" % (gesto, teclas), (460, h - 80), 0.6)
    cont = " ".join("%s %d" % (TECLAS_ACAO[a].upper(), n) for a, n in ctl.acionamentos.items())
    _texto(img, "acionamentos: %s | armado %.0f s | %.0f fps" % (cont, ctl.tempo_armado, fps),
           (460, h - 52), 0.55, CINZA)
    if ctl.direcao == "apontar":
        dica = "a: armar/desarmar | aponte o indicador para mover | q: sair"
    elif ctl.direcao == "ambos":
        dica = "a: armar | aponte para mover | pinca/paz/punho arrastando tambem move | q: sair"
    else:
        dica = "a: armar/desarmar | k: calibrar centro na mao | q: sair"
    if ctl.tecla_sem_mao:
        dica += " | sem mao: tecla %s" % ctl.tecla_sem_mao.upper()
    _texto(img, dica, (460, h - 24), 0.5, CINZA)
    if ctl.msg_tempo > 0:
        _texto(img, ctl.mensagem, (14, 36), 0.8, VERDE, 2)


def _contagem(img, ctl):
    n = str(max(1, math.ceil(ctl.contagem)))
    (tw, th), _ = cv2.getTextSize(n, FONTE, 4, 8)
    cv2.putText(img, n, ((ctl.w - tw) // 2, (ctl.h + th) // 2 - 60), FONTE, 4,
                AMARELO, 8, cv2.LINE_AA)


def desenhar(frame, ctl, mao, fps):
    saida = frame.copy()
    if mao is not None and ctl.mao_presente:
        p = mao.pontos.astype(int)
        cor = VERDE if ctl.gesto == Gesto.PINCA else CINZA
        cv2.line(saida, tuple(p[4]), tuple(p[8]), cor, 2, cv2.LINE_AA)
        for i in (4, 8, 12, 16, 20):
            cv2.circle(saida, tuple(p[i]), 5, cor, -1, cv2.LINE_AA)
    if ctl.direcao == "posicao" or (ctl.direcao == "ambos" and ctl.ancorado):
        _joystick(saida, ctl)       # no ambos, o circulo nasce onde o gesto comecou
    else:
        _apontador(saida, ctl, mao)
    _painel(saida, ctl, fps)
    if ctl.estado == Estado.CONTAGEM:
        _contagem(saida, ctl)
    if not ctl.mao_presente:
        _aviso_sem_mao(saida, ctl)
    return saida

