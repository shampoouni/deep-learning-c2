"""Tela do jogo Esquiva de Tinta (pygame).

Nao toma decisoes: so desenha o estado de `Jogo` (logica.py). Toda a arte e
feita com formas geometricas, sem imagens externas.
"""
import math

import pygame

from .ataques import FASES
from .logica import (ARENA_A, ARENA_L, DIFICULDADES, ESPERA_FIM, RAIO_COLISAO,
                     RAIO_ESCUDO, RAIO_JOGADOR, RECARGA_ESCUDO, TEMPO_ESCUDO, Estado)

LARGURA, ALTURA = 960, 720
ARENA_X, ARENA_Y = (LARGURA - ARENA_L) // 2, 250
CENTRO_BORRAO = (LARGURA // 2, 122)

FUNDO = (22, 26, 44)
PAINEL = (32, 37, 62)
TELA_PINTURA = (246, 240, 228)
MOLDURA = (125, 86, 52)
TINTA = (28, 30, 42)
BRANCO = (250, 250, 250)
CINZA = (150, 156, 176)
DOURADO = (255, 196, 40)
CIANO = (80, 200, 255)
CORES = {
    "chuva": (40, 120, 230),
    "mira": (226, 46, 92),
    "pincel": (128, 64, 200),
    "respingo": (246, 128, 20),
    "espiral": (20, 170, 160),
    "tinta": TINTA,
    "dourado": DOURADO,
}

_fontes = {}
_fundo = None


# ------------------------------------------------------------------ utilitarios
def fonte(tam):
    if tam not in _fontes:
        _fontes[tam] = pygame.font.Font(None, tam)
    return _fontes[tam]


def texto(sup, msg, pos, tam=28, cor=BRANCO, ancora="center", sombra=True, alfa=255):
    img = fonte(tam).render(msg, True, cor)
    r = img.get_rect(**{ancora: (int(pos[0]), int(pos[1]))})
    if sombra:
        s = fonte(tam).render(msg, True, (0, 0, 0))
        if alfa < 255:
            s.set_alpha(alfa)
        sup.blit(s, r.move(2, 2))
    if alfa < 255:
        img.set_alpha(alfa)
    sup.blit(img, r)
    return r


def quebrar(msg, tam, largura):
    linhas, atual = [], ""
    for palavra in msg.split():
        teste = (atual + " " + palavra).strip()
        if fonte(tam).size(teste)[0] <= largura:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def escurecer(cor, f=0.6):
    return tuple(int(c * f) for c in cor)


def misturar(a, b, f):
    f = min(max(f, 0.0), 1.0)
    return tuple(int(x + (y - x) * f) for x, y in zip(a, b))


def circulo_alfa(sup, cor, centro, raio, alfa, largura=0):
    r = int(raio) + 2
    s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
    pygame.draw.circle(s, (*cor, int(alfa)), (r, r), raio, largura)
    sup.blit(s, (centro[0] - r, centro[1] - r))


def cobrir(sup, alfa, rect=None):
    rect = pygame.Rect(rect or (0, 0, LARGURA, ALTURA))
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    s.fill((0, 0, 0, alfa))
    sup.blit(s, rect.topleft)


def gota_de_tinta(sup, cx, cy, r, cor, contorno=None):
    """A forma do jogador: um circulo com um bico para cima."""
    bico = [(cx, cy - r * 1.9), (cx - r * 0.78, cy - r * 0.55), (cx + r * 0.78, cy - r * 0.55)]
    pygame.draw.polygon(sup, cor, bico)
    pygame.draw.circle(sup, cor, (cx, cy), r)
    if contorno:
        pygame.draw.circle(sup, contorno, (cx, cy), r, 2)
        pygame.draw.lines(sup, contorno, False, bico[1:2] + bico[:1] + bico[2:], 2)


# ------------------------------------------------------------------- cenario
def _desenhar_fundo(tela):
    global _fundo
    if _fundo is None:
        _fundo = pygame.Surface((LARGURA, ALTURA))
        _fundo.fill(FUNDO)
        for x in range(16, LARGURA, 32):
            for y in range(16, ALTURA, 32):
                pygame.draw.circle(_fundo, (32, 37, 60), (x, y), 1)
        for (x, y, r, cor) in ((90, 520, 120, "pincel"), (880, 380, 150, "chuva"),
                               (120, 120, 90, "respingo"), (840, 690, 110, "espiral")):
            circulo_alfa(_fundo, CORES[cor], (x, y), r, 18)
    tela.blit(_fundo, (0, 0))


def _borrao(tela, jogo, centro, escala, alvo=None):
    """O vilao: uma mancha de tinta que balanca, escorre e faz caretas."""
    cx, cy = centro
    t = jogo.t
    fase = jogo.fase if jogo.estado != Estado.TITULO else 0
    agito = 1 + 0.3 * fase
    pontos = []
    for k in range(40):
        a = 2 * math.pi * k / 40
        r = (64 + 5 * math.sin(3 * a + 2.1 * t * agito)
             + 3.5 * math.sin(5 * a - 2.9 * t * agito) + 2 * math.sin(7 * a + 1.3 * t)) * escala
        pontos.append((cx + r * math.cos(a), cy + r * 0.86 * math.sin(a)))
    cor = misturar((40, 52, 120), (120, 36, 90), fase / (len(FASES) - 1))
    borda = escurecer(cor)
    for i, ox in enumerate((-34, 4, 30)):            # pingos escorrendo
        comp = (12 + 7 * math.sin(t * 1.6 + i * 2.1)) * escala
        x0, y0 = cx + ox * escala, cy + 42 * escala
        pygame.draw.line(tela, cor, (x0, y0), (x0, y0 + comp), int(9 * escala))
        pygame.draw.circle(tela, cor, (x0, y0 + comp), 6 * escala)
    pygame.draw.polygon(tela, cor, pontos)
    pygame.draw.polygon(tela, borda, pontos, 3)
    pygame.draw.circle(tela, misturar(cor, BRANCO, 0.25),
                       (cx - 30 * escala, cy - 30 * escala), 9 * escala)   # brilho

    olhos = [(cx - 24 * escala, cy - 12 * escala), (cx + 24 * escala, cy - 12 * escala)]
    humor = jogo.humor
    if humor == "rindo":
        for ex, ey in olhos:
            pygame.draw.lines(tela, BRANCO, False, [(ex - 10 * escala, ey + 4 * escala),
                              (ex, ey - 6 * escala), (ex + 10 * escala, ey + 4 * escala)], 4)
        boca = pygame.Rect(0, 0, 40 * escala, 26 * escala)
        boca.center = (cx, cy + 18 * escala)
        pygame.draw.ellipse(tela, (70, 12, 34), boca)
        pygame.draw.ellipse(tela, BRANCO, boca, 2)
        return
    if humor == "tonto":
        for ex, ey in olhos:
            d = 8 * escala
            pygame.draw.line(tela, BRANCO, (ex - d, ey - d), (ex + d, ey + d), 4)
            pygame.draw.line(tela, BRANCO, (ex - d, ey + d), (ex + d, ey - d), 4)
        ondas = [(cx - 16 * escala + i * 4 * escala,
                  cy + 18 * escala + 3 * escala * math.sin(i * 1.6)) for i in range(9)]
        pygame.draw.lines(tela, BRANCO, False, ondas, 3)
        return

    piscando = (t % 3.7) < 0.12
    if alvo is None:                                   # olhar passeando
        alvo = (cx + 60 * math.cos(t * 0.8), cy + 30 * math.sin(t * 1.1))
    for ex, ey in olhos:
        if piscando:
            pygame.draw.line(tela, BRANCO, (ex - 9 * escala, ey), (ex + 9 * escala, ey), 3)
            continue
        olho = pygame.Rect(0, 0, 20 * escala, 24 * escala)
        olho.center = (ex, ey)
        pygame.draw.ellipse(tela, BRANCO, olho)
        dx, dy = alvo[0] - ex, alvo[1] - ey
        d = math.hypot(dx, dy) or 1
        pygame.draw.circle(tela, TINTA, (ex + dx / d * 4 * escala, ey + dy / d * 6 * escala),
                           5 * escala)
    if humor == "bravo":
        for lado, (ex, ey) in zip((-1, 1), olhos):
            pygame.draw.line(tela, borda, (ex - 12 * escala * lado, ey - 18 * escala),
                             (ex + 8 * escala * lado, ey - 11 * escala), 5)
        boca = pygame.Rect(0, 0, 30 * escala, 18 * escala)
        boca.center = (cx, cy + 24 * escala)
        pygame.draw.arc(tela, BRANCO, boca, 0.3, math.pi - 0.3, 3)       # careta
    else:
        boca = pygame.Rect(0, 0, 30 * escala, 18 * escala)
        boca.center = (cx, cy + 12 * escala)
        pygame.draw.arc(tela, BRANCO, boca, math.pi + 0.3, 2 * math.pi - 0.3, 3)  # sorriso


def _fala(tela, jogo):
    if jogo.t_fala <= 0 or not jogo.fala:
        return
    linhas = quebrar(jogo.fala, 28, 270)
    caixa = pygame.Rect(600, 62, 300, 22 + 24 * len(linhas))
    pygame.draw.polygon(tela, BRANCO, [(caixa.left + 2, caixa.top + 20),
                                       (caixa.left + 2, caixa.top + 40),
                                       (caixa.left - 34, caixa.top + 40)])
    pygame.draw.rect(tela, BRANCO, caixa, border_radius=12)
    for i, linha in enumerate(linhas):
        texto(tela, linha, (caixa.left + 16, caixa.top + 12 + i * 24), 28, TINTA,
              ancora="topleft", sombra=False)


def _paciencia(tela, jogo):
    barra = pygame.Rect(340, 218, 280, 12)
    texto(tela, "paciência do Borrão", (barra.left - 12, barra.centery), 24, CINZA, "midright")
    pygame.draw.rect(tela, PAINEL, barra, border_radius=6)
    cheio = barra.copy()
    cheio.width = int(barra.width * jogo.paciencia)
    if cheio.width > 0:
        pygame.draw.rect(tela, misturar(CORES["mira"], CORES["chuva"], jogo.paciencia),
                         cheio, border_radius=6)
    fase = FASES[jogo.fase]
    texto(tela, "Fase %d/%d · %s" % (jogo.fase + 1, len(FASES), fase.nome),
          (barra.right + 14, barra.centery), 24, CINZA, "midleft")


# ---------------------------------------------------------------------- arena
def _avisos(tela, jogo, x0, y0):
    for a in jogo.avisos:
        cor = CORES[a.cor]
        p = a.progresso
        x, y = x0 + a.x, y0 + a.y
        if a.forma == "circulo":
            r = a.raio * (0.35 + 0.65 * p)
            circulo_alfa(tela, cor, (x, y), r, 40 + 90 * p)
            if p < 0.7 or int(jogo.t * 16) % 2:
                pygame.draw.circle(tela, cor, (x, y), r, 3)
            pygame.draw.circle(tela, cor, (x, y), 3)
        else:   # seta piscando na borda, apontando para dentro da arena
            if int(jogo.t * 14) % 2 == 0:
                continue
            if a.x <= 0.5:
                dx, dy = 1, 0
            elif a.x >= ARENA_L - 0.5:
                dx, dy = -1, 0
            elif a.y <= 0.5:
                dx, dy = 0, 1
            else:
                dx, dy = 0, -1
            ponta = (x + dx * 22, y + dy * 22)
            lado = (-dy * 11, dx * 11)
            pygame.draw.polygon(tela, cor, [ponta, (x + lado[0], y + lado[1]),
                                            (x - lado[0], y - lado[1])])


def _gotas(tela, jogo, x0, y0):
    grupos = {}
    for g in jogo.gotas:
        if g.grupo is not None:
            grupos.setdefault(g.grupo, []).append(g)
    for membros in grupos.values():          # a pincelada: gotas ligadas por um traco
        for a, b in zip(membros, membros[1:]):
            if abs(a.x - b.x) + abs(a.y - b.y) < 20:
                pygame.draw.line(tela, CORES[a.cor], (x0 + a.x, y0 + a.y),
                                 (x0 + b.x, y0 + b.y), int(a.raio * 2))
    for g in jogo.gotas:
        cor = CORES[g.cor]
        x, y = x0 + g.x, y0 + g.y
        if g.grupo is None:                   # rastro: a gota fica com cara de pingo
            pygame.draw.circle(tela, cor, (x - g.vx * 0.035, y - g.vy * 0.035), g.raio * 0.7)
        pygame.draw.circle(tela, cor, (x, y), g.raio)
        pygame.draw.circle(tela, escurecer(cor), (x, y), g.raio, 2)
        pygame.draw.circle(tela, misturar(cor, BRANCO, 0.6),
                           (x - g.raio * 0.35, y - g.raio * 0.35), max(1.5, g.raio * 0.3))


def _estrela(tela, jogo, x0, y0):
    s = jogo.estrela
    if s is None or (s.vida < 2 and int(jogo.t * 8) % 2):
        return
    x, y = x0 + s.x, y0 + s.y
    for k in range(4):
        a = jogo.t * 3 + k * math.pi / 2
        pygame.draw.line(tela, DOURADO, (x + math.cos(a) * 13, y + math.sin(a) * 13),
                         (x + math.cos(a) * 19, y + math.sin(a) * 19), 3)
    gota_de_tinta(tela, x, y + 3, 8, DOURADO, (200, 140, 0))


def _jogador(tela, jogo, x0, y0):
    j = jogo.jogador
    x, y = x0 + j.x, y0 + j.y
    if j.escudo > 0 and (j.escudo > 0.2 or int(jogo.t * 20) % 2):
        circulo_alfa(tela, CIANO, (x, y), RAIO_ESCUDO, 60)
        circulo_alfa(tela, CIANO, (x, y), RAIO_ESCUDO, 200, 2)
    if j.invencivel > 0 and int(jogo.t * 12) % 2 == 0:
        return                                # piscando depois de levar dano
    gota_de_tinta(tela, x, y, RAIO_JOGADOR, TINTA)
    pygame.draw.circle(tela, (110, 116, 140), (x - 3.5, y - 3), 3)
    if j.foco:                                # mostra o ponto que realmente colide
        pygame.draw.circle(tela, BRANCO, (x, y), RAIO_COLISAO + 1)
        pygame.draw.circle(tela, CORES["mira"], (x, y), RAIO_COLISAO + 1, 1)


def _efeitos(tela, jogo, x0, y0):
    for ef in jogo.efeitos:
        p = ef.progresso
        cor = CORES[ef.cor]
        x, y = x0 + ef.x, y0 + ef.y
        if ef.tipo == "respingo":
            for k in range(10):
                a = k * 2 * math.pi / 10 + 0.3
                d = 6 + 48 * p
                pygame.draw.circle(tela, cor, (x + math.cos(a) * d, y + math.sin(a) * d),
                                   max(1.0, 6 * (1 - p)))
        elif ef.tipo == "absorvido":
            circulo_alfa(tela, cor, (x, y), 3 + 12 * p, 255 * (1 - p), 2)
        elif ef.tipo == "brilho":
            for k in range(8):
                a = k * math.pi / 4
                pygame.draw.line(tela, cor, (x + math.cos(a) * (6 + 20 * p), y + math.sin(a) * (6 + 20 * p)),
                                 (x + math.cos(a) * (12 + 26 * p), y + math.sin(a) * (12 + 26 * p)), 3)
        elif ef.tipo == "texto":
            texto(tela, ef.texto, (x, y - 30 * p), 30, escurecer(cor, 0.8), sombra=False,
                  alfa=int(255 * (1 - p)))


def _arena(tela, jogo, dx, dy):
    x0, y0 = ARENA_X + dx, ARENA_Y + dy
    moldura = pygame.Rect(x0 - 12, y0 - 12, ARENA_L + 24, ARENA_A + 24)
    pygame.draw.rect(tela, MOLDURA, moldura, border_radius=6)
    pygame.draw.rect(tela, escurecer(MOLDURA, 0.7), moldura, 3, border_radius=6)
    area = pygame.Rect(x0, y0, ARENA_L, ARENA_A)
    tela.fill(TELA_PINTURA, area)
    tela.set_clip(area)                       # a tinta so aparece dentro da tela
    _avisos(tela, jogo, x0, y0)
    _gotas(tela, jogo, x0, y0)
    _estrela(tela, jogo, x0, y0)
    _jogador(tela, jogo, x0, y0)
    _efeitos(tela, jogo, x0, y0)
    tela.set_clip(None)


# ------------------------------------------------------------------------ HUD
def _hud(tela, jogo):
    pygame.draw.rect(tela, PAINEL, (0, 604, LARGURA, ALTURA - 604))
    j = jogo.jogador
    texto(tela, "vidas", (40, 622), 24, CINZA, "midleft")
    for i in range(jogo.dificuldade.vidas):
        x = 52 + i * 30
        if i < j.vidas:
            gota_de_tinta(tela, x, 660, 9, BRANCO)
        else:
            gota_de_tinta(tela, x, 660, 9, PAINEL, CINZA)

    texto(tela, "pontos", (LARGURA // 2, 622), 24, CINZA)
    r = texto(tela, "%d" % int(jogo.pontos), (LARGURA // 2, 657), 56, BRANCO)
    if jogo.mult > 1:
        texto(tela, "x%d" % jogo.mult, (r.right + 10, r.centery), 40, DOURADO, "midleft")

    texto(tela, "escudo (X)", (760, 622), 24, CINZA, "midleft")
    if j.escudo > 0:
        frac, cor, situacao = j.escudo / TEMPO_ESCUDO, CIANO, "ativo!"
    elif j.recarga > 0:
        frac, cor, situacao = 1 - j.recarga / RECARGA_ESCUDO, CINZA, "recarregando"
    else:
        frac, cor, situacao = 1.0, CIANO, "pronto"
    barra = pygame.Rect(760, 640, 160, 14)
    pygame.draw.rect(tela, FUNDO, barra, border_radius=7)
    if frac > 0:
        pygame.draw.rect(tela, cor, (barra.x, barra.y, int(barra.w * frac), barra.h),
                         border_radius=7)
    texto(tela, situacao, (760, 672), 24, cor, "midleft")

    texto(tela, "recorde %d" % jogo.recorde, (40, 700), 22, CINZA, "midleft")
    texto(tela, "setas: mover   ·   Z: foco (lento)   ·   X: escudo   ·   C: pausa",
          (LARGURA // 2, 700), 22, CINZA)
    texto(tela, jogo.dificuldade.nome, (LARGURA - 40, 700), 22, CINZA, "midright")


# ---------------------------------------------------------------------- telas
def _titulo(tela, jogo):
    _borrao(tela, jogo, (LARGURA // 2, 175), 1.35)
    for x, y, r, cor in ((178, 310, 14, "mira"), (786, 298, 10, "chuva"),
                         (808, 340, 7, "respingo"), (160, 348, 8, "espiral")):
        pygame.draw.circle(tela, CORES[cor], (x, y), r)
    texto(tela, "Esquiva de Tinta", (LARGURA // 2, 330), 92, BRANCO)
    texto(tela, "Desvie da tinta do Borrão até a paciência dele acabar",
          (LARGURA // 2, 385), 30, CINZA)
    for i, dif in enumerate(DIFICULDADES):
        caixa = pygame.Rect(0, 0, 440, 44)
        caixa.center = (LARGURA // 2, 452 + i * 54)
        escolhida = i == jogo.indice_dif
        if escolhida:
            pygame.draw.rect(tela, PAINEL, caixa, border_radius=10)
            pygame.draw.rect(tela, DOURADO, caixa, 2, border_radius=10)
            texto(tela, ">", (caixa.left + 18, caixa.centery), 36, DOURADO, "midleft")
        r = texto(tela, dif.nome, (caixa.left + 42, caixa.centery), 36,
                  BRANCO if escolhida else CINZA, "midleft")
        if dif.dica:
            texto(tela, "(%s)" % dif.dica, (r.right + 10, caixa.centery + 1), 22, CINZA, "midleft")
        texto(tela, "recorde %d" % jogo.recordes.get(dif.nome, 0),
              (caixa.right - 16, caixa.centery), 22, CINZA, "midright")
    texto(tela, "setas: escolher   ·   Z ou Enter: começar   ·   Esc: sair",
          (LARGURA // 2, 640), 28, BRANCO)
    texto(tela, "Para jogar com a mão:  python main.py --modo controle --jogo",
          (LARGURA // 2, 678), 24, CINZA)


def _pausa(tela, jogo):
    cobrir(tela, 150)
    texto(tela, "Pausado", (LARGURA // 2, 320), 84, BRANCO)
    texto(tela, "Z ou C: continuar   ·   X: voltar ao título", (LARGURA // 2, 385), 32, BRANCO)
    texto(tela, "O jogo pausa sozinho quando a janela perde o foco ou a mão some da câmera.",
          (LARGURA // 2, 425), 24, CINZA)


def _intervalo(tela, jogo):
    area = pygame.Rect(ARENA_X, ARENA_Y, ARENA_L, ARENA_A)
    cobrir(tela, 120, area)
    cy = area.centery
    texto(tela, "Fase %d concluída!" % (jogo.fase + 1), (area.centerx, cy - 40), 60, BRANCO)
    texto(tela, "+%d pontos" % jogo.bonus_fase, (area.centerx, cy + 8), 40, DOURADO)
    proxima = FASES[jogo.fase + 1]
    texto(tela, "Próxima: %s" % proxima.nome, (area.centerx, cy + 50), 32, BRANCO)


def _final(tela, jogo):
    cobrir(tela, 160)
    if jogo.estado == Estado.VITORIA:
        texto(tela, "Você venceu o Borrão!", (LARGURA // 2, 300), 80, DOURADO)
    else:
        texto(tela, "A tinta venceu...", (LARGURA // 2, 300), 80, CORES["mira"])
    texto(tela, "Pontos: %d" % int(jogo.pontos), (LARGURA // 2, 370), 48, BRANCO)
    if jogo.novo_recorde:
        if int(jogo.t * 4) % 2:
            texto(tela, "Novo recorde!", (LARGURA // 2, 418), 38, DOURADO)
    else:
        texto(tela, "Recorde: %d" % jogo.recorde, (LARGURA // 2, 418), 34, CINZA)
    if jogo.t_estado >= ESPERA_FIM:
        texto(tela, "Z: jogar de novo   ·   X: título", (LARGURA // 2, 474), 32, BRANCO)


def desenhar(tela, jogo):
    _desenhar_fundo(tela)
    if jogo.estado == Estado.TITULO:
        _titulo(tela, jogo)
        return
    f = jogo.tremor / 0.35
    dx, dy = int(math.sin(jogo.t * 90) * 7 * f), int(math.cos(jogo.t * 70) * 5 * f)
    alvo = (ARENA_X + jogo.jogador.x, ARENA_Y + jogo.jogador.y)
    _borrao(tela, jogo, (CENTRO_BORRAO[0] + dx, CENTRO_BORRAO[1] + dy), 1.0, alvo)
    _fala(tela, jogo)
    _paciencia(tela, jogo)
    _arena(tela, jogo, dx, dy)
    _hud(tela, jogo)
    if jogo.estado == Estado.PAUSADO:
        _pausa(tela, jogo)
    elif jogo.estado == Estado.INTERVALO:
        _intervalo(tela, jogo)
    elif jogo.estado in (Estado.FIM, Estado.VITORIA):
        _final(tela, jogo)
