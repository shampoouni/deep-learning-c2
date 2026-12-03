"""Regras do jogo "Esquiva de Tinta" (demonstracao do modo controle, C3).

Nao usa pygame nem visao computacional: recebe uma `Entrada` por quadro
(direcoes, foco, escudo, pausa...) e atualiza o estado do jogo. A tela fica
em visual.py e a leitura do teclado em main.py, a mesma separacao usada no
resto do projeto. Assim as regras podem ser testadas sem abrir janela.

Regras:
  * o jogador e uma gota de tinta que desvia das gotas lancadas pelo Borrao
    dentro da arena; cada fase acaba quando a paciencia do Borrao acaba
  * Z segurado (foco): movimento lento e preciso, mostra o ponto de colisao
  * X: escudo que absorve gotas por um instante (com tempo de recarga)
  * gotas douradas dao pontos e aumentam o multiplicador; levar dano o zera
  * C ou Esc alternam a pausa; P so pausa (o controle aperta P quando a mao
    some) e o jogo tambem pausa se a janela perder o foco
  * sobreviver as 5 fases vence o Borrao; o recorde de cada dificuldade fica salvo
"""
import math
import random
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

from .ataques import FASES

ARENA_L, ARENA_A = 560, 330    # tamanho da arena (coordenadas do jogo)
DURACAO_FASE = 20.0
TEMPO_INTERVALO = 2.8
ESPERA_FIM = 1.2               # segundos antes de aceitar comandos na tela final

VEL_JOGADOR = 230.0
VEL_FOCO = 105.0
RAIO_JOGADOR = 10.0            # tamanho desenhado da gota do jogador
RAIO_COLISAO = 4.5             # so o centro da gota conta para levar dano
RAIO_COLETA = 22.0
RAIO_ESCUDO = 34.0
TEMPO_ESCUDO = 0.8
RECARGA_ESCUDO = 5.0
TEMPO_INVENCIVEL = 1.6
RAIO_LIMPEZA = 70.0            # ao levar dano, a tinta em volta do jogador some
MULT_MAX = 5
MARGEM_GOTAS = 90              # gotas mais longe que isso da arena sao descartadas

FALAS_DANO = ("Te peguei!", "Manchou!", "Hehehe!", "Respingou em você!")
FALAS_ESTRELA = ("Ei, essa tinta é minha!", "Devolve a minha tinta dourada!")
FALAS_ESCUDO = ("Isso não vale!", "Que escudo chato...")


@dataclass(frozen=True)
class Dificuldade:
    nome: str
    vidas: int
    velocidade: float          # multiplica a velocidade das gotas
    densidade: float           # multiplica a frequencia dos ataques
    dica: str = ""


DIFICULDADES = (
    Dificuldade("Fácil", 5, 0.75, 0.7, "bom para jogar com gestos"),
    Dificuldade("Normal", 3, 1.0, 1.0),
    Dificuldade("Difícil", 2, 1.2, 1.25),
)


class Estado(Enum):
    TITULO = "titulo"
    JOGANDO = "jogando"
    INTERVALO = "intervalo"
    PAUSADO = "pausado"
    FIM = "fim"
    VITORIA = "vitoria"


@dataclass
class Entrada:
    """Comandos de um quadro. Direcoes e foco: tecla segurada.
    Os demais: tecla apertada neste quadro."""
    cima: bool = False
    baixo: bool = False
    esquerda: bool = False
    direita: bool = False
    foco: bool = False
    confirmar: bool = False
    escudo: bool = False
    voltar: bool = False
    pausa: bool = False          # alterna a pausa (C, Esc)
    pausa_fixa: bool = False     # so pausa, nunca despausa (P)
    menu_cima: bool = False
    menu_baixo: bool = False


@dataclass
class Jogador:
    x: float
    y: float
    vidas: int
    invencivel: float = 0.0    # tempo restante sem levar dano depois de um acerto
    escudo: float = 0.0        # tempo restante do escudo ativo
    recarga: float = 0.0       # tempo ate o escudo poder ser usado de novo
    foco: bool = False


@dataclass
class Gota:
    x: float
    y: float
    vx: float
    vy: float
    raio: float = 7.0
    cor: str = "chuva"
    ax: float = 0.0
    ay: float = 0.0
    grupo: Optional[int] = None    # gotas da mesma pincelada


@dataclass
class Aviso:
    """Marca onde um ataque vai acontecer; ao terminar, chama `disparar`."""
    x: float
    y: float
    duracao: float
    disparar: Callable
    forma: str = "circulo"         # "circulo" (no meio da arena) ou "borda"
    cor: str = "respingo"
    raio: float = 26.0
    t: float = 0.0

    @property
    def progresso(self):
        return min(self.t / self.duracao, 1.0)


@dataclass
class Estrela:
    x: float
    y: float
    vida: float = 7.0


@dataclass
class Efeito:
    """Efeito so visual (respingo, brilho, texto subindo)."""
    x: float
    y: float
    tipo: str
    cor: str
    duracao: float
    texto: str = ""
    t: float = 0.0

    @property
    def progresso(self):
        return min(self.t / self.duracao, 1.0)


class Jogo:
    def __init__(self, recordes=None, semente=None):
        self.rng = random.Random(semente)
        self.arena = (ARENA_L, ARENA_A)
        self.recordes = dict(recordes or {})
        self.indice_dif = 0
        self.estado = Estado.TITULO
        self.t = 0.0                   # relogio geral (animacoes)
        self.t_estado = 0.0            # tempo desde a ultima troca de estado
        self.eventos = []              # para main.py tocar sons (ex.: "dano")
        self.fala, self.t_fala = "", 0.0
        self.humor, self.t_humor = "neutro", 0.0
        self._antes_pausa = Estado.JOGANDO
        self._reiniciar()

    # ------------------------------------------------------------ propriedades
    @property
    def dificuldade(self):
        return DIFICULDADES[self.indice_dif]

    @property
    def velocidade(self):
        """Multiplicador da velocidade das gotas: dificuldade + 5% por fase."""
        return self.dificuldade.velocidade * (1 + 0.05 * self.fase)

    @property
    def densidade(self):
        return self.dificuldade.densidade

    @property
    def recorde(self):
        return self.recordes.get(self.dificuldade.nome, 0)

    @property
    def paciencia(self):
        """Fracao da fase que ainda falta (a barra de paciencia do Borrao)."""
        return max(0.0, 1 - self.t_fase / DURACAO_FASE)

    # ------------------------------------------- criacao (usada pelos ataques)
    def criar_gota(self, x, y, vx, vy, **kw):
        self.gotas.append(Gota(x, y, vx, vy, **kw))

    def criar_aviso(self, x, y, duracao, disparar, **kw):
        self.avisos.append(Aviso(x, y, duracao, disparar, **kw))

    def novo_grupo(self):
        self._grupos += 1
        return self._grupos

    # ------------------------------------------------------------ estado geral
    def _reiniciar(self):
        self.jogador = Jogador(ARENA_L / 2, ARENA_A / 2, self.dificuldade.vidas)
        self.gotas, self.avisos, self.efeitos, self.ataques = [], [], [], []
        self.estrela = None
        self.prox_estrela = 4.0
        self.pontos = 0.0
        self.mult = 1
        self.fase = 0
        self.t_fase = 0.0
        self.t_intervalo = 0.0
        self.tremor = 0.0
        self.bonus_fase = 0
        self.novo_recorde = False
        self._grupos = 0
        self._falou_escudo = False

    def _mudar(self, estado):
        self.estado, self.t_estado = estado, 0.0

    def _falar(self, texto, duracao=2.4):
        self.fala, self.t_fala = texto, duracao

    def _sentir(self, humor, duracao=1.2):
        self.humor, self.t_humor = humor, duracao

    def _efeito(self, x, y, tipo, cor, duracao, texto=""):
        self.efeitos.append(Efeito(x, y, tipo, cor, duracao, texto))

    def perdeu_foco(self):
        """A janela perdeu o foco: as teclas pararam de chegar, entao pausa."""
        if self.estado in (Estado.JOGANDO, Estado.INTERVALO):
            self._pausar()

    # ---------------------------------------------------------- laco principal
    def atualizar(self, e, dt):
        self.t += dt
        self.t_estado += dt
        if self.estado == Estado.PAUSADO:      # tudo congelado
            self._pausado(e)
            return
        self.t_fala = max(0.0, self.t_fala - dt)
        self.t_humor = max(0.0, self.t_humor - dt)
        if self.t_humor == 0:
            self.humor = "neutro"
        self.tremor = max(0.0, self.tremor - dt)
        for ef in self.efeitos:
            ef.t += dt
        self.efeitos = [ef for ef in self.efeitos if ef.t < ef.duracao]
        {
            Estado.TITULO: self._titulo,
            Estado.JOGANDO: self._jogando,
            Estado.INTERVALO: self._intervalo,
            Estado.FIM: self._final,
            Estado.VITORIA: self._final,
        }[self.estado](e, dt)

    # ---------------------------------------------------------------- estados
    def _titulo(self, e, dt):
        if e.menu_cima or e.menu_baixo:
            passo = 1 if e.menu_baixo else -1
            self.indice_dif = (self.indice_dif + passo) % len(DIFICULDADES)
            self.eventos.append("menu")
        if e.confirmar:
            self._comecar()

    def _comecar(self):
        self._reiniciar()
        self._mudar(Estado.JOGANDO)
        self._iniciar_fase(0)
        self.eventos.append("confirmar")

    def _iniciar_fase(self, indice):
        self.fase = indice
        self.t_fase = 0.0
        self.ataques = FASES[indice].criar()
        self._falar(FASES[indice].fala, 3.0)
        self.humor, self.t_humor = "neutro", 0.0

    def _jogando(self, e, dt):
        if e.pausa or e.pausa_fixa:
            self._pausar()
            return
        self.t_fase += dt
        self._mover(e, dt)
        if e.escudo:
            self._usar_escudo()
        for ataque in self.ataques:
            ataque.atualizar(self, dt)
        self._atualizar_avisos(dt)
        self._atualizar_gotas(dt)
        self._atualizar_estrela(dt)
        self._colisoes()
        self.pontos += 10 * dt * self.mult
        if self.jogador.vidas <= 0:
            self._terminar(vitoria=False)
        elif self.t_fase >= DURACAO_FASE:
            self._concluir_fase()

    def _intervalo(self, e, dt):
        if e.pausa or e.pausa_fixa:
            self._pausar()
            return
        self._mover(e, dt)
        self.t_intervalo += dt
        if self.t_intervalo >= TEMPO_INTERVALO:
            self._mudar(Estado.JOGANDO)
            self._iniciar_fase(self.fase + 1)

    def _pausar(self):
        self._antes_pausa = self.estado
        self._mudar(Estado.PAUSADO)
        self.eventos.append("pausa")

    def _pausado(self, e):
        if e.pausa or e.confirmar:
            self._mudar(self._antes_pausa)
            self.eventos.append("confirmar")
        elif e.voltar:
            self._ir_ao_titulo()

    def _final(self, e, dt):
        if self.t_estado < ESPERA_FIM:     # evita recomecar com um Z ainda segurado
            return
        if e.confirmar:
            self._comecar()
        elif e.voltar:
            self._ir_ao_titulo()

    def _ir_ao_titulo(self):
        self._mudar(Estado.TITULO)
        self.fala, self.t_fala = "", 0.0
        self.humor, self.t_humor = "neutro", 0.0
        self.eventos.append("menu")

    def _concluir_fase(self):
        self.t_fase = DURACAO_FASE
        for g in self.gotas[:30]:          # a tinta que sobrou se desfaz
            if 0 <= g.x <= ARENA_L and 0 <= g.y <= ARENA_A:
                self._efeito(g.x, g.y, "absorvido", g.cor, 0.35)
        self.gotas.clear()
        self.avisos.clear()
        self.estrela = None
        self.prox_estrela = 3.0
        self.bonus_fase = 250 * (self.fase + 1)
        self.pontos += self.bonus_fase
        if self.fase + 1 >= len(FASES):
            self._terminar(vitoria=True)
            return
        self._mudar(Estado.INTERVALO)
        self.t_intervalo = 0.0
        self._falar("Ufa... Mas ainda não acabou!", TEMPO_INTERVALO)
        self._sentir("tonto", TEMPO_INTERVALO)
        self.eventos.append("fase")

    def _terminar(self, vitoria):
        if vitoria:
            self.pontos += 1000 + 300 * self.jogador.vidas
            self._mudar(Estado.VITORIA)
            self._falar("Tá bom, tá bom... você venceu.", 999)
            self._sentir("tonto", 999)
            self.eventos.append("vitoria")
        else:
            self._mudar(Estado.FIM)
            self._falar("A tela é toda minha!", 999)
            self._sentir("rindo", 999)
            self.eventos.append("fim")
        pontos = int(self.pontos)
        if pontos > self.recorde:
            self.recordes[self.dificuldade.nome] = pontos
            self.novo_recorde = True
            self.eventos.append("recorde")

    # -------------------------------------------------------- partes do quadro
    def _mover(self, e, dt):
        j = self.jogador
        j.invencivel = max(0.0, j.invencivel - dt)
        j.escudo = max(0.0, j.escudo - dt)
        j.recarga = max(0.0, j.recarga - dt)
        j.foco = e.foco
        dx = int(e.direita) - int(e.esquerda)
        dy = int(e.baixo) - int(e.cima)
        if dx and dy:                       # diagonal com a mesma velocidade
            dx, dy = dx * 0.7071, dy * 0.7071
        v = VEL_FOCO if e.foco else VEL_JOGADOR
        j.x = min(max(j.x + dx * v * dt, RAIO_JOGADOR), ARENA_L - RAIO_JOGADOR)
        j.y = min(max(j.y + dy * v * dt, RAIO_JOGADOR), ARENA_A - RAIO_JOGADOR)

    def _usar_escudo(self):
        j = self.jogador
        if j.recarga > 0:
            self.eventos.append("negado")
            return
        j.escudo, j.recarga = TEMPO_ESCUDO, RECARGA_ESCUDO
        self._falou_escudo = False
        self.eventos.append("escudo")

    def _atualizar_avisos(self, dt):
        atuais, self.avisos = self.avisos, []
        for a in atuais:
            a.t += dt
            if a.t >= a.duracao:
                a.disparar(self)
            else:
                self.avisos.append(a)

    def _atualizar_gotas(self, dt):
        m = MARGEM_GOTAS
        vivas = []
        for g in self.gotas:
            g.vx += g.ax * dt
            g.vy += g.ay * dt
            g.x += g.vx * dt
            g.y += g.vy * dt
            if -m < g.x < ARENA_L + m and -m < g.y < ARENA_A + m:
                vivas.append(g)
        self.gotas = vivas

    def _atualizar_estrela(self, dt):
        if self.estrela is None:
            self.prox_estrela -= dt
            if self.prox_estrela <= 0:
                self.estrela = self._posicionar_estrela()
            return
        s, j = self.estrela, self.jogador
        s.vida -= dt
        if math.hypot(s.x - j.x, s.y - j.y) < RAIO_COLETA:
            ganho = 100 * self.mult
            self.pontos += ganho
            self._efeito(s.x, s.y, "brilho", "dourado", 0.5)
            self._efeito(s.x, s.y - 14, "texto", "dourado", 0.9, "+%d" % ganho)
            self.mult = min(self.mult + 1, MULT_MAX)
            self.eventos.append("coleta")
            if self.rng.random() < 0.5:
                self._falar(self.rng.choice(FALAS_ESTRELA))
                self._sentir("bravo")
            self.estrela = None
            self.prox_estrela = self.rng.uniform(5, 8)
        elif s.vida <= 0:
            self.estrela = None
            self.prox_estrela = self.rng.uniform(3, 6)

    def _posicionar_estrela(self):
        """Longe do jogador, para valer a pena ir buscar."""
        j = self.jogador
        for _ in range(12):
            x = self.rng.uniform(30, ARENA_L - 30)
            y = self.rng.uniform(30, ARENA_A - 30)
            if math.hypot(x - j.x, y - j.y) > 130:
                break
        return Estrela(x, y)

    def _colisoes(self):
        j = self.jogador
        atingido = absorveu = False
        restantes = []
        for g in self.gotas:
            d = math.hypot(g.x - j.x, g.y - j.y)
            if j.escudo > 0 and d < RAIO_ESCUDO + g.raio:
                absorveu = True
                self.pontos += 5 * self.mult
                self._efeito(g.x, g.y, "absorvido", g.cor, 0.3)
                continue
            if d < RAIO_COLISAO + g.raio and j.invencivel <= 0:
                atingido = True
                continue
            restantes.append(g)
        self.gotas = restantes
        if absorveu:
            self.eventos.append("absorvido")
            if not self._falou_escudo:
                self._falou_escudo = True
                self._falar(self.rng.choice(FALAS_ESCUDO))
                self._sentir("bravo")
        if atingido:
            self._sofrer_dano()

    def _sofrer_dano(self):
        j = self.jogador
        j.vidas -= 1
        j.invencivel = TEMPO_INVENCIVEL
        self.mult = 1
        self.tremor = 0.35
        self._efeito(j.x, j.y, "respingo", "tinta", 0.6)
        self.gotas = [g for g in self.gotas
                      if math.hypot(g.x - j.x, g.y - j.y) > RAIO_LIMPEZA]
        self.eventos.append("dano")
        self._falar(self.rng.choice(FALAS_DANO), 1.6)
        self._sentir("rindo")
