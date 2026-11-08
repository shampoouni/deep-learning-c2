"""Regras da aplicacao "Desenho no Ar".

Recebe um `Mao` (ou None) por quadro e atualiza o estado: gesto atual, cor,
espessura, tela de desenho, historico para desfazer etc. Nao desenha nada
na janela (isso e visual.py) e nao usa MediaPipe (isso e maos.py).

Interacoes:
  * PINCA (polegar + indicador juntos) ........ desenha com a ponta do indicador
  * PAZ (indicador + medio estendidos) ........ borracha
  * mao aberta / qualquer outra pose .......... apenas move o cursor
  * cursor parado sobre um botao da barra ..... aciona o botao (dwell de 0,9 s)
  * mao some do video ......................... traco e encerrado, cursor some
"""
from collections import deque
from dataclasses import dataclass
from enum import Enum

import cv2
import numpy as np

ALTURA_BARRA = 80
TOLERANCIA_QUADROS = 6        # quadros sem mao antes de declarar "mao perdida"
TEMPO_DWELL = 0.9             # segundos sobre o botao para aciona-lo
SUAVIZACAO = 0.55             # 0..1, maior = segue a mao mais de perto
PINCA_FECHAR = 0.32           # histerese: fecha abaixo deste valor...
PINCA_ABRIR = 0.50            # ...e so abre acima deste (evita tremer)

CORES = [
    ("vermelho", (60, 60, 255)),
    ("laranja", (0, 165, 255)),
    ("amarelo", (0, 230, 255)),
    ("verde", (80, 220, 80)),
    ("azul", (255, 150, 40)),
    ("roxo", (200, 80, 200)),
    ("branco", (255, 255, 255)),
]


class Estado(Enum):
    SEM_MAO = "SEM MAO"
    PARADO = "CURSOR"
    DESENHANDO = "DESENHANDO"
    APAGANDO = "APAGANDO"


@dataclass
class Botao:
    acao: str
    rotulo: str
    rect: tuple            # x0, y0, x1, y1
    cor: tuple = None

    def contem(self, p):
        x0, y0, x1, y1 = self.rect
        return x0 <= p[0] <= x1 and y0 <= p[1] <= y1


class Aplicacao:
    def __init__(self, largura, altura):
        self.w, self.h = largura, altura
        self.canvas = np.zeros((altura, largura, 3), np.uint8)  # preto = vazio
        self.historico = deque(maxlen=20)                       # para desfazer
        self.indice_cor = 0
        self.espessura = 8
        self.estado = Estado.SEM_MAO
        self.cursor = None          # posicao suavizada (x, y)
        self.pinca = False
        self.paz = False
        self.sem_mao = 0
        self.ultimo = None          # ultimo ponto do traco em andamento
        self.modo = None            # "desenhar" ou "apagar" (traco em andamento)
        self.tracos = 0
        self.botao_dwell = None
        self.dwell = 0.0
        self.travado = False        # evita repetir a acao sem sair do botao
        self.mensagem = ""
        self.msg_tempo = 0.0
        self.botoes = self._criar_botoes()

    # ------------------------------------------------------------ propriedades
    @property
    def cor(self):
        return CORES[self.indice_cor][1]

    @property
    def raio_borracha(self):
        return self.espessura * 2 + 12

    @property
    def progresso_dwell(self):
        return min(self.dwell / TEMPO_DWELL, 1.0)

    # ------------------------------------------------------------------ botoes
    def _criar_botoes(self):
        itens = [("cor:%d" % i, "", c) for i, (_, c) in enumerate(CORES)]
        itens += [("menos", "-", None), ("mais", "+", None),
                  ("desfazer", "Desf.", None), ("limpar", "Limpar", None)]
        largura = self.w / len(itens)
        m = 6
        botoes = []
        for i, (acao, rotulo, cor) in enumerate(itens):
            x0, x1 = int(i * largura) + m, int((i + 1) * largura) - m
            botoes.append(Botao(acao, rotulo, (x0, m, x1, ALTURA_BARRA - m), cor))
        return botoes

    def _executar(self, acao):
        if acao.startswith("cor:"):
            self.indice_cor = int(acao.split(":")[1])
            self._avisar("Cor: " + CORES[self.indice_cor][0])
        elif acao == "mais":
            self.espessura = min(40, self.espessura + 3)
            self._avisar("Espessura %d" % self.espessura)
        elif acao == "menos":
            self.espessura = max(2, self.espessura - 3)
            self._avisar("Espessura %d" % self.espessura)
        elif acao == "desfazer":
            self.desfazer()
        elif acao == "limpar":
            self.limpar()

    def _avisar(self, texto):
        self.mensagem, self.msg_tempo = texto, 1.5

    # ------------------------------------------------------------ acoes na tela
    def _salvar_historico(self):
        self.historico.append(self.canvas.copy())

    def desfazer(self):
        if self.historico:
            self.canvas = self.historico.pop()
            self._avisar("Desfeito")
        else:
            self._avisar("Nada para desfazer")

    def limpar(self):
        if self.canvas.any():
            self._salvar_historico()
            self.canvas[:] = 0
            self._avisar("Tela limpa (desfaca para voltar)")

    def mais_espessura(self, delta):
        self.espessura = int(np.clip(self.espessura + delta, 2, 40))

    # ------------------------------------------------------------------ tracos
    def _encerrar_traco(self):
        self.ultimo = None
        self.modo = None

    def _tracar(self, modo):
        if self.modo != modo:               # novo traco
            self._encerrar_traco()
            self._salvar_historico()
            self.modo = modo
            if modo == "desenhar":
                self.tracos += 1
        ponto = (int(self.cursor[0]), int(self.cursor[1]))
        if modo == "desenhar":
            cor, esp, tipo = self.cor, self.espessura, cv2.LINE_AA
            raio = max(1, esp // 2)
        else:
            cor, esp, tipo = (0, 0, 0), self.raio_borracha * 2, cv2.LINE_8
            raio = self.raio_borracha
        if self.ultimo is not None:
            cv2.line(self.canvas, self.ultimo, ponto, cor, esp, tipo)
        cv2.circle(self.canvas, ponto, raio, cor, -1, tipo)
        self.ultimo = ponto

    # --------------------------------------------------------- laco principal
    def _suavizar(self, alvo):
        alvo = np.asarray(alvo, dtype=np.float32)
        if self.cursor is None:
            self.cursor = alvo
        else:
            self.cursor = SUAVIZACAO * alvo + (1 - SUAVIZACAO) * self.cursor

    def _reset_dwell(self):
        self.botao_dwell, self.dwell, self.travado = None, 0.0, False

    def atualizar(self, mao, dt):
        self.msg_tempo = max(0.0, self.msg_tempo - dt)

        # ---- comportamento quando a mao NAO e detectada
        if mao is None:
            self.sem_mao += 1
            # tolera falhas curtas do detector; depois disso, "mao perdida"
            if self.sem_mao > TOLERANCIA_QUADROS and self.estado != Estado.SEM_MAO:
                self._encerrar_traco()
                self._reset_dwell()
                self.cursor = None
                self.pinca = self.paz = False
                self.estado = Estado.SEM_MAO
            return
        self.sem_mao = 0

        # ---- interpretacao do gesto
        d = mao.distancia_pinca()
        self.pinca = d < (PINCA_ABRIR if self.pinca else PINCA_FECHAR)
        self.paz = (not self.pinca) and mao.dedos == (True, True, False, False)

        if self.paz:
            self._suavizar((mao.indicador + mao.medio) / 2)
        else:
            self._suavizar(mao.indicador)

        # ---- cursor sobre a barra de ferramentas: so seleciona botoes
        if self.cursor[1] < ALTURA_BARRA:
            self._encerrar_traco()
            self.estado = Estado.PARADO
            self._atualizar_dwell(dt)
            return
        self._reset_dwell()

        # ---- regras de desenho
        if self.pinca:
            self.estado = Estado.DESENHANDO
            self._tracar("desenhar")
        elif self.paz:
            self.estado = Estado.APAGANDO
            self._tracar("apagar")
        else:
            self.estado = Estado.PARADO
            self._encerrar_traco()

    def _atualizar_dwell(self, dt):
        alvo = next((b for b in self.botoes if b.contem(self.cursor)), None)
        if alvo is None or alvo.acao != self.botao_dwell:
            self.botao_dwell = alvo.acao if alvo else None
            self.dwell, self.travado = 0.0, False
            return
        if self.travado:
            return
        self.dwell += dt
        if self.dwell >= TEMPO_DWELL:
            self._executar(alvo.acao)
            self.travado = True
            self.dwell = TEMPO_DWELL
