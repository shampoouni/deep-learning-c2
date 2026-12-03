"""Regras do modo "Mouse por gestos": a mao vira o mouse do computador.

Recebe a `Mao` de cada quadro e decide onde o cursor deve estar e quais
botoes devem estar apertados. Nao move o cursor (isso e mouse/ponteiro.py)
e nao desenha (isso e mouse/visual.py).

Interacoes:
  * mao na area ativa (retangulo na camera) ..... move o cursor pela tela toda
  * PINCA (polegar + indicador) ................. segura o botao esquerdo:
                                                  desenha em qualquer programa
                                                  e arrasta janelas
  * PAZ (indicador + medio estendidos) .......... um clique direito
  * mao some do video ........................... solta os botoes; o cursor
                                                  fica parado e o mouse de verdade
                                                  volta a ser usado normalmente
  * tecla a (janela da camera) .................. pausa / volta

Modo pintar (tecla p): a mao pinta numa camada transparente por cima de todas
as janelas (mouse/sobreposicao.py). So a bolinha aparece na tela, o cursor de
verdade nao e usado e nada e clicado: a pinca pinta, a paz e uma borracha
(apaga por onde a bolinha passa) e tres dedos (indicador, medio e anelar)
trocam a cor.

O cursor segue a base do indicador (ponto 5), que quase nao se move quando
os dedos fecham a pinca: assim o traco comeca exatamente onde o cursor estava.
O tremor e filtrado com um filtro "One Euro", que suaviza muito com a mao
parada e quase nada com a mao rapida (menos atraso que uma media simples).
"""
import math

from controle.logica import Estado
from desenho.logica import PINCA_ABRIR, PINCA_FECHAR, TOLERANCIA_QUADROS

MARGEM = 0.08            # borda da camera fora da area ativa (cada lado)
PONTO_CURSOR = 5         # base do indicador
QUADROS_PINCA = 2        # quadros seguidos para apertar/soltar o botao
QUADROS_PAZ = 3          # quadros seguidos para aceitar o clique direito
QUADROS_TRES = 3         # quadros seguidos para aceitar os tres dedos (troca a cor)
TRES_DEDOS = (True, True, True, False)   # indicador, medio e anelar esticados
DURACAO_CLIQUE = 0.08    # segundos que o botao direito fica apertado
# filtro One Euro (em pixels da tela): corte minimo e ganho com a velocidade
CORTE_MINIMO, GANHO_VELOCIDADE, CORTE_DERIVADA = 0.6, 0.015, 1.0


class _UmEuro:
    """Filtro One Euro (Casiez, Roussel e Vogel, CHI 2012) para um eixo."""

    def __init__(self):
        self.x = self.dx = None

    @staticmethod
    def _alfa(corte, dt):
        tau = 1.0 / (2 * math.pi * corte)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x, dt):
        if self.x is None:
            self.x, self.dx = x, 0.0
            return x
        dx = (x - self.x) / dt
        a = self._alfa(CORTE_DERIVADA, dt)
        self.dx = a * dx + (1 - a) * self.dx
        corte = CORTE_MINIMO + GANHO_VELOCIDADE * abs(self.dx)
        a = self._alfa(corte, dt)
        self.x = a * x + (1 - a) * self.x
        return self.x

    def reiniciar(self):
        self.x = self.dx = None


class MouseGestos:
    def __init__(self, largura, altura, tela=(1920, 1080)):
        self.w, self.h = largura, altura
        self.tela = tela                       # so para o filtro trabalhar em pixels
        self.estado = Estado.ARMADO            # comeca controlando o mouse
        self.cursor = None                     # (x, y) em 0..1 da tela
        self.ponto = None                      # ponto seguido, em pixels da camera
        self.sem_mao = TOLERANCIA_QUADROS + 1
        self.pinca = False                     # botao esquerdo apertado
        self._pinca_bruta, self._quadros_pinca = False, 0
        self.paz = False
        self._quadros_paz = 0
        self.tres = False
        self._quadros_tres = 0
        self._clique = 0.0                     # tempo restante do clique direito
        self.cliques = {"esquerdo": 0, "direito": 0}
        self._filtros = (_UmEuro(), _UmEuro())
        self.mensagem, self.msg_tempo = "", 0.0
        self.pintando = False                  # modo pintar (camada transparente)
        self.pedidos = []                      # acoes de gesto para o modo pintar

    # ------------------------------------------------------------ propriedades
    @property
    def mao_presente(self):
        return self.sem_mao <= TOLERANCIA_QUADROS

    @property
    def ativo(self):
        return self.estado == Estado.ARMADO

    @property
    def area(self):
        """Retangulo ativo na imagem da camera (x0, y0, x1, y1)."""
        return (int(self.w * MARGEM), int(self.h * MARGEM),
                int(self.w * (1 - MARGEM)), int(self.h * (1 - MARGEM)))

    @property
    def botoes(self):
        """Botoes que devem estar apertados agora."""
        if not self.ativo or not self.mao_presente or self.pintando:
            return set()
        b = set()
        if self.pinca:
            b.add("esquerdo")
        if self._clique > 0:
            b.add("direito")
        return b

    @property
    def pincel(self):
        """Modo pintar: a pinca esta pintando agora."""
        return self.pintando and self.ativo and self.mao_presente and self.pinca

    @property
    def borracha(self):
        """Modo pintar: a paz esta apagando agora."""
        return self.pintando and self.ativo and self.mao_presente and self.paz and not self.pinca

    # ------------------------------------------------------------------ comandos
    def alternar_pintura(self):
        self.pintando = not self.pintando
        self._avisar("Pintando na tela" if self.pintando else "Mouse normal")

    def alternar(self):
        if self.ativo:
            self.estado = Estado.DESARMADO
            self._avisar("Mouse pausado")
        else:
            self.estado = Estado.ARMADO
            self._avisar("Mouse ativo")

    def _avisar(self, texto):
        self.mensagem, self.msg_tempo = texto, 2.0

    # --------------------------------------------------------- laco principal
    def atualizar(self, mao, dt):
        dt = max(dt, 1e-3)
        self.msg_tempo = max(0.0, self.msg_tempo - dt)
        self._clique = max(0.0, self._clique - dt)

        if mao is None:
            self.sem_mao += 1
            if not self.mao_presente:          # o cursor fica onde estava
                self.ponto = None
                self.pinca = self._pinca_bruta = self.paz = self.tres = False
                self._quadros_pinca = self._quadros_paz = self._quadros_tres = 0
                for f in self._filtros:
                    f.reiniciar()
            return
        self.sem_mao = 0

        self.ponto = mao.pontos[PONTO_CURSOR]
        x0, y0, x1, y1 = self.area
        u = (float(self.ponto[0]) - x0) / (x1 - x0)
        v = (float(self.ponto[1]) - y0) / (y1 - y0)
        u = min(max(u, 0.0), 1.0) * self.tela[0]
        v = min(max(v, 0.0), 1.0) * self.tela[1]
        self.cursor = (self._filtros[0](u, dt) / self.tela[0],
                       self._filtros[1](v, dt) / self.tela[1])

        self._atualizar_pinca(mao)
        self._atualizar_paz(mao)
        self._atualizar_tres(mao)

    def _atualizar_pinca(self, mao):
        d = mao.distancia_pinca()
        self._pinca_bruta = d < (PINCA_ABRIR if self._pinca_bruta else PINCA_FECHAR)
        if self._pinca_bruta == self.pinca:
            self._quadros_pinca = 0
            return
        self._quadros_pinca += 1
        if self._quadros_pinca >= QUADROS_PINCA:
            self.pinca, self._quadros_pinca = self._pinca_bruta, 0
            if self.pinca and self.ativo and not self.pintando:
                self.cliques["esquerdo"] += 1

    def _atualizar_paz(self, mao):
        pose = not self._pinca_bruta and mao.dedos == (True, True, False, False)
        if pose == self.paz:
            self._quadros_paz = 0
            return
        self._quadros_paz += 1
        if self._quadros_paz >= QUADROS_PAZ:
            self.paz, self._quadros_paz = pose, 0
            if pose and self.ativo and not self.pintando:   # pintando, a paz e borracha
                self._clique = DURACAO_CLIQUE
                self.cliques["direito"] += 1

    def _atualizar_tres(self, mao):
        """Tres dedos esticados trocam a cor (uma vez por gesto, no modo pintar)."""
        pose = not self._pinca_bruta and mao.dedos == TRES_DEDOS
        if pose == self.tres:
            self._quadros_tres = 0
            return
        self._quadros_tres += 1
        if self._quadros_tres >= QUADROS_TRES:
            self.tres, self._quadros_tres = pose, 0
            if pose and self.ativo and self.pintando:
                self.pedidos.append("cor")
