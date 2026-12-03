"""Efeitos sonoros do jogo, sintetizados na hora com numpy (sem arquivos de audio).

Se o computador nao tiver saida de som (ou com --mudo), o jogo segue em silencio.
"""
import numpy as np
import pygame

TAXA = 44100


def _tom(freqs, dur, vol=0.3, onda="seno", queda=4.0):
    """Um tom que desliza entre as frequencias dadas, com volume decaindo."""
    n = int(dur * TAXA)
    t = np.arange(n) / TAXA
    f = np.interp(t, np.linspace(0, dur, len(freqs)), freqs)
    fase = 2 * np.pi * np.cumsum(f) / TAXA
    if onda == "quadrada":
        sinal = np.sign(np.sin(fase)) * 0.5
    elif onda == "ruido":
        sinal = np.random.default_rng(7).uniform(-1, 1, n)
    else:
        sinal = np.sin(fase)
    envelope = np.exp(-queda * t / dur) * np.minimum(1.0, t / 0.004)
    return sinal * envelope * vol


def _juntar(*partes):
    return np.concatenate(partes)


def _misturar(*partes):
    n = max(len(p) for p in partes)
    return sum(np.pad(p, (0, n - len(p))) for p in partes)


RECEITAS = {
    "dano": lambda: _misturar(_tom([0], 0.22, 0.35, "ruido", 5), _tom([240, 70], 0.3, 0.3, "quadrada", 3)),
    "coleta": lambda: _juntar(_tom([880], 0.07), _tom([1320], 0.14)),
    "escudo": lambda: _tom([300, 950], 0.22, 0.3),
    "negado": lambda: _tom([160], 0.08, 0.2, "quadrada"),
    "absorvido": lambda: _tom([1500, 1900], 0.05, 0.15),
    "fase": lambda: _juntar(_tom([660], 0.09), _tom([880], 0.09), _tom([1100], 0.2)),
    "fim": lambda: _juntar(_tom([440], 0.16, 0.3, "quadrada"), _tom([330], 0.16, 0.3, "quadrada"),
                           _tom([220], 0.4, 0.3, "quadrada")),
    "vitoria": lambda: _juntar(*(_tom([f], 0.11) for f in (523, 659, 784)), _tom([1046], 0.4)),
    "menu": lambda: _tom([700], 0.04, 0.2),
    "confirmar": lambda: _tom([600, 1000], 0.08, 0.25),
    "pausa": lambda: _tom([500, 330], 0.1, 0.25),
}


class Sons:
    INTERVALO_MIN = 60     # ms entre duas reproducoes do mesmo som

    def __init__(self, ativo=True):
        self.sons, self._ultimo = {}, {}
        if not ativo:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(TAXA, -16, 2, 512)
            _, _, canais = pygame.mixer.get_init()
            for nome, receita in RECEITAS.items():
                amostras = (np.clip(receita(), -1, 1) * 32767).astype(np.int16)
                if canais == 2:
                    amostras = np.column_stack([amostras, amostras])
                self.sons[nome] = pygame.sndarray.make_sound(np.ascontiguousarray(amostras))
        except (pygame.error, ValueError) as erro:
            print("Sem som (%s)" % erro)
            self.sons = {}

    def tocar(self, nome):
        som = self.sons.get(nome)
        if som is None:
            return
        agora = pygame.time.get_ticks()
        if agora - self._ultimo.get(nome, -10**6) >= self.INTERVALO_MIN:
            self._ultimo[nome] = agora
            som.play()
