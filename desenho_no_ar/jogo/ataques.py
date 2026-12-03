"""Ataques do Borrao e o roteiro das fases do jogo.

Cada ataque e uma classe com `atualizar(jogo, dt)` que cria gotas de tinta
(os projeteis) e avisos na arena usando `jogo.criar_gota` e
`jogo.criar_aviso`. Para inventar um ataque novo, basta escrever uma classe
aqui e coloca-la em alguma fase de FASES.

Coordenadas: (0, 0) e o canto superior esquerdo da arena e `jogo.arena`
da a largura e a altura dela. Velocidades em pixels por segundo.
"""
import math
from dataclasses import dataclass
from typing import Callable, List


class Ataque:
    nome = "ataque"
    intervalo = 1.0          # segundos entre disparos com intensidade 1
    primeira_espera = 0.6    # respiro no comeco da fase

    def __init__(self, intensidade=1.0):
        self.intensidade = intensidade
        self.espera = self.primeira_espera
        self.t = 0.0

    def atualizar(self, jogo, dt):
        self.t += dt
        self.espera -= dt
        while self.espera <= 0:
            self.espera += self.intervalo / (self.intensidade * jogo.densidade)
            self.disparar(jogo)

    def disparar(self, jogo):
        raise NotImplementedError


class Chuva(Ataque):
    """Gotas caem do alto em posicoes aleatorias e aceleram com a gravidade."""
    nome = "Chuva de tinta"
    intervalo = 0.2

    def disparar(self, jogo):
        largura, _ = jogo.arena
        v = jogo.rng.uniform(80, 120) * jogo.velocidade
        jogo.criar_gota(jogo.rng.uniform(8, largura - 8), -10, 0, v,
                        raio=6, cor="chuva", ay=70 * jogo.velocidade)


class Mira(Ataque):
    """Uma seta pisca na borda e, em seguida, sai um tiro na direcao do jogador."""
    nome = "Tiros certeiros"
    intervalo = 1.1
    primeira_espera = 1.0
    AVISO = 0.55             # segundos de aviso antes do tiro

    def __init__(self, intensidade=1.0, leque=1):
        super().__init__(intensidade)
        self.leque = leque   # quantos tiros saem juntos, abertos em leque

    def disparar(self, jogo):
        largura, altura = jogo.arena
        rng = jogo.rng
        lado = rng.randrange(4)
        if lado == 0:
            x, y = rng.uniform(20, largura - 20), 0.0
        elif lado == 1:
            x, y = float(largura), rng.uniform(20, altura - 20)
        elif lado == 2:
            x, y = rng.uniform(20, largura - 20), float(altura)
        else:
            x, y = 0.0, rng.uniform(20, altura - 20)
        leque = self.leque

        def atirar(j):
            # mira na posicao do jogador no momento do tiro, nao na do aviso
            angulo = math.atan2(j.jogador.y - y, j.jogador.x - x)
            v = 175 * j.velocidade
            for k in range(leque):
                a = angulo + (k - (leque - 1) / 2) * 0.22
                j.criar_gota(x, y, math.cos(a) * v, math.sin(a) * v, raio=8, cor="mira")

        jogo.criar_aviso(x, y, self.AVISO, atirar, forma="borda", cor="mira")


class Pinceladas(Ataque):
    """Uma pincelada (fileira de gotas) atravessa a arena com uma abertura."""
    nome = "Pinceladas"
    intervalo = 2.4
    primeira_espera = 0.8
    ESPACO = 16      # distancia entre as gotas: menor que o jogador, nao da para furar
    ABERTURA = 96    # tamanho do buraco por onde o jogador deve passar

    def disparar(self, jogo):
        largura, altura = jogo.arena
        rng = jogo.rng
        v = 85 * jogo.velocidade
        grupo = jogo.novo_grupo()
        sentido = rng.choice((1, -1))
        horizontal = rng.random() < 0.5      # fileira deitada, andando na vertical
        comprimento = largura if horizontal else altura
        limite = altura if horizontal else largura
        inicio = -12 if sentido > 0 else limite + 12
        meio = self.ABERTURA / 2
        centro = rng.uniform(meio + 12, comprimento - meio - 12)
        pos = 4.0
        while pos <= comprimento - 4:
            if abs(pos - centro) > meio:
                if horizontal:
                    jogo.criar_gota(pos, inicio, 0, v * sentido, raio=7, cor="pincel", grupo=grupo)
                else:
                    jogo.criar_gota(inicio, pos, v * sentido, 0, raio=7, cor="pincel", grupo=grupo)
            pos += self.ESPACO


class Respingos(Ataque):
    """Um alvo cresce em um ponto da arena e explode em gotas para todos os lados."""
    nome = "Respingos"
    intervalo = 1.6
    primeira_espera = 0.8
    AVISO = 0.9
    GOTAS = 12

    def disparar(self, jogo):
        largura, altura = jogo.arena
        rng = jogo.rng
        x, y = rng.uniform(40, largura - 40), rng.uniform(40, altura - 40)
        giro = rng.uniform(0, 2 * math.pi)
        n = self.GOTAS

        def explodir(j):
            v = 110 * j.velocidade
            for k in range(n):
                a = giro + 2 * math.pi * k / n
                j.criar_gota(x, y, math.cos(a) * v, math.sin(a) * v, raio=7, cor="respingo")

        jogo.criar_aviso(x, y, self.AVISO, explodir, forma="circulo", cor="respingo", raio=30)


class Espiral(Ataque):
    """Do alto da arena saem dois bracos de gotas que balancam como um pendulo."""
    nome = "Redemoinho"
    intervalo = 0.13
    primeira_espera = 0.5
    LIGADO, CICLO = 3.2, 4.6     # atira por 3,2 s e descansa ate completar 4,6 s
    AMPLITUDE = math.radians(75)

    def disparar(self, jogo):
        if self.t % self.CICLO > self.LIGADO:
            return
        largura, _ = jogo.arena
        x, y = largura / 2, -14
        abertura = self.AMPLITUDE * math.sin(self.t * 1.25)
        v = 120 * jogo.velocidade
        for a in (math.pi / 2 + abertura, math.pi / 2 - abertura):
            jogo.criar_gota(x, y, math.cos(a) * v, math.sin(a) * v, raio=6, cor="espiral")


@dataclass
class Fase:
    nome: str
    fala: str                          # o que o Borrao diz ao comecar a fase
    criar: Callable[[], List[Ataque]]  # ataques novos (com timers zerados)


FASES = [
    Fase("Garoa", "Só uma garoa de tinta... por enquanto.",
         lambda: [Chuva(0.7)]),
    Fase("Na mira", "Eu sei exatamente onde você está!",
         lambda: [Chuva(0.5), Mira()]),
    Fase("Pinceladas", "Hora de pintar esta tela inteira!",
         lambda: [Pinceladas(), Respingos(0.6)]),
    Fase("Redemoinho", "Gira, gira, tinta!",
         lambda: [Espiral(), Mira(0.6, leque=3)]),
    Fase("Obra-prima", "Agora, a minha obra-prima!",
         lambda: [Pinceladas(0.8), Respingos(0.8), Chuva(0.5)]),
]
