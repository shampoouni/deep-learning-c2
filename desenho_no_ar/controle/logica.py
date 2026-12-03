"""Regras do modo "Controle por gestos".

Transforma a `Mao` de cada quadro em um conjunto de teclas que deveriam
estar pressionadas, como um joystick virtual. Nao envia teclas (isso e
controle/teclado.py), nao desenha (isso e controle/visual.py) e nao usa
MediaPipe.

Interacoes:
  * direcao "posicao": posicao da mao em relacao
    ao ponto neutro ............................. setas (8 direcoes)
  * direcao "apontar": indicador esticado
    (os outros dedos dobrados) apontando ........ setas (8 direcoes); a mao
                                                  fica parada, so o pulso gira
  * direcao "ambos": apontar move; pinca, paz e
    punho arrastados tambem movem, a partir de
    onde o gesto comecou ......................... mao aberta descansa
  * PINCA (polegar + indicador) ................. confirmar   (Z)
  * PAZ (indicador + medio estendidos) .......... cancelar    (X)
  * PUNHO (todos os dedos dobrados) ............. menu        (C)
  * mao aberta .................................. so move o joystick
  * mao some do video ........................... todas as teclas sao soltas e,
                                                  se configurado, a `tecla_sem_mao`
                                                  e tocada uma vez (o jogo usa P
                                                  para pausar)

O ponto neutro comeca no centro da imagem e pode ser recalibrado (tecla k)
para a posicao atual da mao. As teclas so sao enviadas com o controle
ARMADO; ao armar ha uma contagem regressiva para dar tempo de clicar na
janela do jogo.
"""
from enum import Enum

import numpy as np

from desenho.logica import PINCA_ABRIR, PINCA_FECHAR, TOLERANCIA_QUADROS

ZONA_MORTA = 0.04        # raio (fracao da menor dimensao da imagem) sem direcao
HISTERESE = 0.6          # solta a direcao abaixo de ZONA_MORTA * HISTERESE
ALCANCE = 0.22           # deslocamento que corresponde ao "fim de curso"
SUAVIZACAO = 0.6         # 0..1, maior = segue a mao mais de perto
QUADROS_GESTO = 3        # quadros seguidos para aceitar um gesto novo
TEMPO_CONTAGEM = 3.0     # segundos entre armar e comecar a enviar teclas
PONTO_REFERENCIA = 9     # base do dedo medio: quase nao se move com os gestos
DURACAO_TOQUE = 0.12     # quanto tempo a tecla_sem_mao fica apertada

# Direcao "apontar": o vetor base -> ponta do indicador vira a direcao.
LIMIAR_APONTAR = 0.38    # componente do vetor (unitario) que liga um eixo: ~22 graus
SOLTA_APONTAR = 0.25     # abaixo disso o eixo desliga (histerese): ~14 graus
DEDO_MINIMO = 0.45       # dedo mais curto que isso (x tamanho da mao) aponta
                         # para a camera e nao tem direcao confiavel
TOLERANCIA_APONTAR = 2   # quadros sem o gesto antes de soltar as setas

MAPAS = {
    "setas": {"cima": "up", "baixo": "down", "esquerda": "left", "direita": "right"},
    "wasd": {"cima": "w", "baixo": "s", "esquerda": "a", "direita": "d"},
}
TECLAS_ACAO = {"confirmar": "z", "cancelar": "x", "menu": "c"}


class Estado(Enum):
    DESARMADO = "DESARMADO (so visualiza)"
    CONTAGEM = "ARMANDO..."
    ARMADO = "ARMADO (enviando teclas)"


class Gesto(Enum):
    NENHUM = "mao aberta"
    PINCA = "pinca"
    PAZ = "paz"
    PUNHO = "punho"
    APONTAR = "apontando"


ACAO_DO_GESTO = {Gesto.PINCA: "confirmar", Gesto.PAZ: "cancelar", Gesto.PUNHO: "menu"}


class Controle:
    def __init__(self, largura, altura, mapa="setas", tecla_sem_mao=None, direcao="posicao"):
        self.w, self.h = largura, altura
        self.direcao = direcao          # "posicao", "apontar" ou "ambos"
        self.apontamento = None         # vetor unitario do indicador (modo apontar)
        self._sem_apontar = 0
        self.ancorado = False           # modo ambos: arrastando com pinca/paz/punho
        self._sem_acao = 0
        self.escala = float(min(largura, altura))
        self.mapa = MAPAS[mapa]
        self.tecla_sem_mao = tecla_sem_mao
        self._toque = 0.0               # tempo restante do toque da tecla_sem_mao
        self.neutro = np.array([largura / 2, altura / 2], np.float32)
        self.estado = Estado.DESARMADO
        self.contagem = 0.0
        self.posicao = None             # posicao suavizada da mao (pixels)
        self.sem_mao = TOLERANCIA_QUADROS + 1
        self.direcoes = set()           # {"cima", "esquerda", ...}
        self.gesto = Gesto.NENHUM
        self._candidato, self._quadros = Gesto.NENHUM, 0
        self._pinca = False
        self.acionamentos = {a: 0 for a in TECLAS_ACAO}   # quantas vezes cada acao
        self.tempo_armado = 0.0
        self.mensagem, self.msg_tempo = "", 0.0

    # ------------------------------------------------------------ propriedades
    @property
    def mao_presente(self):
        return self.sem_mao <= TOLERANCIA_QUADROS

    @property
    def raio_zona_morta(self):
        return ZONA_MORTA * self.escala

    @property
    def raio_alcance(self):
        return ALCANCE * self.escala

    @property
    def acao(self):
        return ACAO_DO_GESTO.get(self.gesto)

    @property
    def teclas_do_gesto(self):
        """Teclas que a mao atual pede, mesmo com o controle desarmado."""
        if not self.mao_presente:
            return set()
        teclas = {self.mapa[d] for d in self.direcoes}
        if self.acao:
            teclas.add(TECLAS_ACAO[self.acao])
        return teclas

    @property
    def teclas(self):
        """Teclas que devem estar pressionadas AGORA (vazio se desarmado)."""
        if self.estado != Estado.ARMADO:
            return set()
        teclas = set(self.teclas_do_gesto)
        if self._toque > 0:
            teclas.add(self.tecla_sem_mao)
        return teclas

    # ------------------------------------------------------------------ comandos
    def alternar_armado(self):
        if self.estado == Estado.DESARMADO:
            self.estado, self.contagem = Estado.CONTAGEM, TEMPO_CONTAGEM
            self._avisar("Clique na janela do jogo!")
        else:
            self.estado = Estado.DESARMADO
            self._avisar("Controle desarmado")

    def calibrar(self):
        if self.posicao is None:
            self._avisar("Mostre a mao para calibrar")
            return
        self.neutro = self.posicao.copy()
        self.direcoes.clear()
        self._avisar("Ponto neutro calibrado")

    def _avisar(self, texto):
        self.mensagem, self.msg_tempo = texto, 2.0

    # --------------------------------------------------------- laco principal
    def atualizar(self, mao, dt):
        self.msg_tempo = max(0.0, self.msg_tempo - dt)
        self._toque = max(0.0, self._toque - dt)
        if self.estado == Estado.CONTAGEM:
            self.contagem -= dt
            if self.contagem <= 0:
                self.estado = Estado.ARMADO
                self._avisar("Enviando teclas")
        elif self.estado == Estado.ARMADO:
            self.tempo_armado += dt

        # ---- comportamento quando a mao NAO e detectada
        if mao is None:
            self.sem_mao += 1
            if self.sem_mao == TOLERANCIA_QUADROS + 1:     # acabou de perder a mao
                if self.tecla_sem_mao and self.estado == Estado.ARMADO:
                    self._toque = DURACAO_TOQUE
            if not self.mao_presente:      # tolera falhas curtas do detector
                self.posicao = self.apontamento = None
                self._sem_apontar = self._sem_acao = 0
                self.ancorado = False
                self.direcoes.clear()
                self.gesto = self._candidato = Gesto.NENHUM
                self._quadros, self._pinca = 0, False
            return
        self.sem_mao = 0

        alvo = mao.pontos[PONTO_REFERENCIA]
        if self.posicao is None:
            self.posicao = alvo.astype(np.float32)
        else:
            self.posicao = SUAVIZACAO * alvo + (1 - SUAVIZACAO) * self.posicao
        bruto = self._classificar(mao)      # uma vez por quadro (a pinca tem histerese)
        if self.direcao == "apontar":
            self._atualizar_apontar(mao, bruto)
        elif self.direcao == "ambos":
            self._atualizar_ambos(mao, bruto)
        else:
            self._atualizar_direcoes()
        self._atualizar_gesto(bruto)

    def _atualizar_ambos(self, mao, bruto):
        """Apontar move; pinca, paz e punho apertam a tecla e, arrastando a
        mao, tambem movem. O centro do arrasto e onde o gesto comecou, entao
        comecar uma pinca nunca move nada sozinho. Mao aberta descansa."""
        if bruto in ACAO_DO_GESTO:
            self._sem_acao = 0
            if not self.ancorado:
                # ancora na posicao exata deste quadro (sem o atraso da
                # suavizacao), senao a mao "chegando" contaria como arrasto
                self.posicao = mao.pontos[PONTO_REFERENCIA].astype(np.float32)
                self.neutro = self.posicao.copy()
                self.ancorado = True
                self.direcoes.clear()
            self.apontamento = None
            self._atualizar_direcoes()
            return
        self._sem_acao += 1
        if self.ancorado:
            if bruto != Gesto.APONTAR and self._sem_acao <= TOLERANCIA_APONTAR:
                return              # falha curta do gesto: o arrasto continua
            self.ancorado = False
            self.direcoes.clear()
            self._sem_apontar = TOLERANCIA_APONTAR
        self._atualizar_apontar(mao, bruto)

    def deslocamento(self):
        """Vetor mao - neutro em unidades da imagem (None sem mao)."""
        if self.posicao is None:
            return None
        return (self.posicao - self.neutro) / self.escala

    def _atualizar_direcoes(self):
        dx, dy = self.deslocamento()
        self.direcoes = {d for d in (
            self._eixo(dx, "direita", "esquerda"),
            self._eixo(dy, "baixo", "cima")) if d}

    def _eixo(self, valor, positivo, negativo, liga=ZONA_MORTA, solta=ZONA_MORTA * HISTERESE):
        """Cada eixo tem histerese propria: liga acima de `liga` e so desliga
        abaixo de `solta`, para a direcao nao piscar na borda."""
        nome = positivo if valor > 0 else negativo
        limite = solta if nome in self.direcoes else liga
        return nome if abs(valor) > limite else None

    def _atualizar_apontar(self, mao, bruto):
        """Direcao para onde o indicador aponta (base -> ponta). As setas
        reagem na hora; so sao soltas depois de TOLERANCIA_APONTAR quadros
        sem o gesto, para uma falha do detector nao parar o movimento."""
        if bruto == Gesto.APONTAR:
            v = (mao.pontos[8] - mao.pontos[5]).astype(np.float32)
            n = float(np.linalg.norm(v))
            if n >= DEDO_MINIMO * mao.tamanho:
                u = v / n
                self.apontamento, self._sem_apontar = u, 0
                self.direcoes = {d for d in (
                    self._eixo(u[0], "direita", "esquerda", LIMIAR_APONTAR, SOLTA_APONTAR),
                    self._eixo(u[1], "baixo", "cima", LIMIAR_APONTAR, SOLTA_APONTAR)) if d}
                return
        self._sem_apontar += 1
        if self._sem_apontar > TOLERANCIA_APONTAR:
            self.direcoes.clear()
            self.apontamento = None

    def _classificar(self, mao):
        d = mao.distancia_pinca()
        self._pinca = d < (PINCA_ABRIR if self._pinca else PINCA_FECHAR)
        if self._pinca:
            return Gesto.PINCA
        if mao.dedos == (False, False, False, False):
            return Gesto.PUNHO
        if mao.dedos == (True, True, False, False):
            return Gesto.PAZ
        if self.direcao in ("apontar", "ambos") and mao.dedos == (True, False, False, False):
            return Gesto.APONTAR
        return Gesto.NENHUM

    def _atualizar_gesto(self, novo):
        """Um gesto so vale depois de QUADROS_GESTO quadros seguidos, para que
        poses de transicao (ex.: abrindo a mao) nao apertem teclas por engano."""
        if novo != self._candidato:
            self._candidato, self._quadros = novo, 1
        else:
            self._quadros += 1
        if self._quadros >= QUADROS_GESTO and novo != self.gesto:
            self.gesto = novo
            if self.acao and self.estado == Estado.ARMADO:
                self.acionamentos[self.acao] += 1
