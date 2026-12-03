"""Esquiva de Tinta - jogo de demonstracao do modo controle.

Execucao (dentro de desenho_no_ar/):
    python main.py --modo jogo              (teclado ou controle por gestos)
    python main.py --modo jogo --mudo       (sem som)
    python main.py --modo controle --jogo   (abre o controle e o jogo juntos)

O jogo so le o teclado, como qualquer outro jogo: setas ou WASD movem,
Z (ou Shift) foca, X ativa o escudo, C ou Esc pausam e P so pausa.
Ele nao sabe nada sobre a camera; quem transforma a mao em teclas e o
modo controle (pasta controle/).
"""
import argparse
import json
import os
import sys

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")   # esconde a mensagem do pygame
import pygame  # noqa: E402

from . import sons, visual
from .logica import Entrada, Estado, Jogo

# ao lado do executavel quando empacotado (a pasta do modulo e so leitura/temporaria)
PASTA_RECORDES = (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
                  else os.path.dirname(os.path.abspath(__file__)))
ARQUIVO_RECORDES = os.path.join(PASTA_RECORDES, "recordes.json")

CIMA = (pygame.K_UP, pygame.K_w)
BAIXO = (pygame.K_DOWN, pygame.K_s)
ESQUERDA = (pygame.K_LEFT, pygame.K_a)
DIREITA = (pygame.K_RIGHT, pygame.K_d)
FOCO = (pygame.K_z, pygame.K_LSHIFT, pygame.K_RSHIFT)
CONFIRMAR = (pygame.K_z, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
ESCUDO = (pygame.K_x,)
VOLTAR = (pygame.K_x, pygame.K_BACKSPACE)
PAUSA = (pygame.K_c, pygame.K_ESCAPE)
PAUSA_FIXA = (pygame.K_p,)


def carregar_recordes():
    try:
        with open(ARQUIVO_RECORDES, encoding="utf-8") as f:
            return {k: int(v) for k, v in json.load(f).items()}
    except (OSError, ValueError, AttributeError):
        return {}


def salvar_recordes(recordes):
    try:
        with open(ARQUIVO_RECORDES, "w", encoding="utf-8") as f:
            json.dump(recordes, f, ensure_ascii=False, indent=2)
    except OSError as erro:
        print("Nao foi possivel salvar o recorde: %s" % erro)


def ler_entrada(apertadas, seguradas):
    """`apertadas`: teclas que desceram neste quadro; `seguradas`: estado atual."""
    def segura(teclas):
        return any(seguradas[k] for k in teclas)

    def apertou(teclas):
        return any(k in apertadas for k in teclas)

    return Entrada(
        cima=segura(CIMA), baixo=segura(BAIXO),
        esquerda=segura(ESQUERDA), direita=segura(DIREITA),
        foco=segura(FOCO), confirmar=apertou(CONFIRMAR), escudo=apertou(ESCUDO),
        voltar=apertou(VOLTAR), pausa=apertou(PAUSA), pausa_fixa=apertou(PAUSA_FIXA),
        menu_cima=apertou(CIMA), menu_baixo=apertou(BAIXO))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Esquiva de Tinta")
    ap.add_argument("--mudo", action="store_true", help="sem efeitos sonoros")
    ap.add_argument("--semente", type=int, default=None, help="repete a mesma sequencia de ataques")
    args = ap.parse_args(argv)

    # O controle por gestos envia teclas pelo X11 (pynput). No Linux com Wayland,
    # abrir a janela pelo XWayland garante que essas teclas cheguem ao jogo.
    if sys.platform.startswith("linux") and os.environ.get("DISPLAY"):
        os.environ.setdefault("SDL_VIDEODRIVER", "x11")

    pygame.mixer.pre_init(sons.TAXA, -16, 2, 512)
    pygame.init()
    tela = pygame.display.set_mode((visual.LARGURA, visual.ALTURA))
    pygame.display.set_caption("Esquiva de Tinta")
    relogio = pygame.time.Clock()
    efeitos = sons.Sons(ativo=not args.mudo)
    jogo = Jogo(recordes=carregar_recordes(), semente=args.semente)

    rodando = True
    try:
        while rodando:
            dt = min(relogio.tick(60) / 1000.0, 1 / 30)   # evita saltos se travar
            apertadas = set()
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    rodando = False
                elif evento.type == pygame.WINDOWFOCUSLOST:
                    jogo.perdeu_foco()
                elif evento.type == pygame.KEYDOWN:
                    if evento.key == pygame.K_ESCAPE and jogo.estado == Estado.TITULO:
                        rodando = False
                    apertadas.add(evento.key)
            jogo.atualizar(ler_entrada(apertadas, pygame.key.get_pressed()), dt)
            for nome in jogo.eventos:
                efeitos.tocar(nome)
                if nome == "recorde":
                    salvar_recordes(jogo.recordes)
            jogo.eventos.clear()
            visual.desenhar(tela, jogo)
            pygame.display.flip()
    except KeyboardInterrupt:   # Ctrl+C no terminal (chega junto ao controle com --jogo)
        pass
    finally:
        pygame.quit()

