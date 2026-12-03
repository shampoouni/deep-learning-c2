"""Desenho no Ar - Visao Computacional (FAESA 2026/2)

Execucao:   pip install -r requirements.txt
            python main.py                  (pinta por cima da tela, webcam 0)
            python main.py --debug          (desenho na janela da camera, com a imagem)
            python main.py --camera 1       (outra camera)
            python main.py --video clipe.mp4
            python main.py --modo controle  (mao vira teclado para jogos)
            python main.py --modo controle --sem-teclado   (so visualiza)
            python main.py --modo controle --jogo  (abre junto o jogo de demonstracao)
            python main.py --modo controle --direcao apontar  (aponta o indicador)
            python main.py --modo controle --direcao ambos    (aponta ou arrasta um gesto)
            python main.py --modo jogo      (so o jogo, pelo teclado; --mudo sem som)
            python main.py --modo mouse     (mao vira o mouse: desenhe em qualquer programa)
            python main.py --modo mouse --pintar  (pinta por cima da tela)

Teclas (desenho):  q/ESC sai | z desfaz | c limpa | s salva | + / - muda a espessura
Teclas (controle): q/ESC sai | a arma/desarma | k calibra o centro
Teclas (mouse):    q/ESC sai | a pausa/volta | p pinta na tela / mouse normal
                   (pintando: c limpa | z desfaz | n troca a cor | s salva)
Gestos (pintando): pinca pinta | paz e borracha | tres dedos trocam a cor

Creditos: modelo hand_landmarker.task do MediaPipe (Google, Apache 2.0).
Estrutura inspirada no Fruit Ninja da Aula 12: visao/ (maos.py) e, em cada
modo, logica.py (regras) e visual.py (tela): desenho/, controle/ e jogo/.
"""
import argparse
import os
import signal
import subprocess
import sys
import time

import cv2

from desenho import visual
from controle import visual as visual_controle
from controle.logica import Controle, MAPAS
from desenho.logica import Aplicacao
from visao.maos import RastreadorMao
from controle.teclado import Teclado
from mouse import visual as visual_mouse
from mouse.logica import MouseGestos
from mouse.pintura import Pintura, motivo_indisponivel
from mouse.ponteiro import Ponteiro


def formato(cap):
    """Codigo de 4 letras do formato da camera (ex.: MJPG, YUYV)."""
    v = int(cap.get(cv2.CAP_PROP_FOURCC))
    return "".join(chr((v >> 8 * k) & 0xFF) for k in range(4)).strip("\x00") or "?"


def abrir_camera(indice, largura, altura):
    """Tenta abrir a camera com varios backends (no Windows, o padrao falha
    em muitas webcams). Se o indice pedido nao funcionar, testa os outros."""
    if sys.platform.startswith("win"):
        backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
    else:
        backends = [cv2.CAP_ANY]
    indices = [indice] + [i for i in range(4) if i != indice]

    for i in indices:
        for backend in backends:
            cap = cv2.VideoCapture(i, backend)
            if not cap.isOpened():
                cap.release()
                continue
            # MJPG antes do tamanho: sem ele muitas webcams caem no formato YUYV,
            # que em 1280x720 entrega so 8-10 fps e deixa o controle atrasado
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, largura)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, altura)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)   # sempre o quadro mais novo
            for _ in range(15):               # as primeiras leituras podem falhar
                ok, frame = cap.read()
                if ok and frame is not None:
                    print("Camera %d aberta (backend %d, %s)" % (i, backend, formato(cap)))
                    return cap, frame
                time.sleep(0.05)
            cap.release()
    return None, None


def abrir_entrada(args):
    if args.video:
        cap = cv2.VideoCapture(args.video)
        ok, frame = cap.read()
    else:
        cap, frame = abrir_camera(args.camera, args.largura, args.altura)
    if cap is None or frame is None:
        if args.video:
            raise SystemExit("Nao foi possivel abrir o video '%s'." % args.video)
        raise SystemExit("Nao foi possivel abrir a camera. " + dica_camera())
    return cap, frame


def dica_camera():
    if sys.platform.startswith("win"):
        return ("Feche outros programas que usam a camera e confira as "
                "permissoes do Windows.")
    if sys.platform == "darwin":
        return ("Feche outros programas que usam a camera e libere a camera para "
                "o terminal em Ajustes > Privacidade e Seguranca.")
    return ("Confira se a webcam esta conectada (ls /dev/video*) e se nenhum "
            "outro programa, ou outra copia desta aplicacao, esta usando a camera.")


class ModoDesenho:
    titulo = "Desenho no Ar"

    def __init__(self, w, h, args):
        self.app = Aplicacao(w, h)

    def quadro(self, frame, mao, dt, fps):
        self.app.atualizar(mao, dt)
        return visual.desenhar(frame, self.app, mao, fps)

    def tecla(self, t):
        if t == ord("z"):
            self.app.desfazer()
        elif t == ord("c"):
            self.app.limpar()
        elif t == ord("s"):
            self.app.salvar()
        elif t in (ord("+"), ord("=")):
            self.app.mais_espessura(+3)
        elif t in (ord("-"), ord("_")):
            self.app.mais_espessura(-3)

    def fechar(self):
        pass


class ModoControle:
    titulo = "Desenho no Ar - Controle por gestos"

    def __init__(self, w, h, args):
        self.ctl = Controle(w, h, args.mapa, args.tecla_sem_mao, args.direcao)
        self.teclado = Teclado(enviar=not args.sem_teclado)

    def quadro(self, frame, mao, dt, fps):
        self.ctl.atualizar(mao, dt)
        self.teclado.sincronizar(self.ctl.teclas)
        return visual_controle.desenhar(frame, self.ctl, mao, fps)

    def tecla(self, t):
        if 0 < t < 255 and chr(t) in self.teclado.pressionadas:
            return      # e uma tecla que o proprio controle esta enviando (ex.: 'a' do WASD)
        if t == ord("a"):
            self.ctl.alternar_armado()
        elif t == ord("k"):
            self.ctl.calibrar()

    def fechar(self):
        self.teclado.soltar_tudo()      # nunca deixa uma tecla presa


class ModoMouse:
    titulo = "Desenho no Ar - Mouse por gestos"

    def __init__(self, w, h, args):
        self.ms = MouseGestos(w, h)
        self.ponteiro = Ponteiro(enviar=not args.sem_teclado)
        print(self.ponteiro.erro or "Mouse controlado via %s" % self.ponteiro.nome)
        self.pintura = None             # camada transparente, aberta na 1a vez que pinta
        self._bolinha_visivel = False
        if args.pintar:
            self._alternar_pintura()

    def _alternar_pintura(self):
        if self.pintura is None:
            self.pintura = Pintura()
        if not self.pintura.disponivel:
            print(self.pintura.erro or "A camada de pintura fechou.")
            self.ms._avisar("Pintar na tela indisponivel (veja o terminal)")
            return
        self.ms.alternar_pintura()
        if not self.ms.pintando:
            self._esconder_bolinha()

    def _esconder_bolinha(self):
        if self._bolinha_visivel:
            self.pintura.esconder()
            self._bolinha_visivel = False

    def quadro(self, frame, mao, dt, fps):
        self.ms.atualizar(mao, dt)
        cursor = self.ms.cursor
        if self.ms.pintando:            # pinta na camada; o cursor de verdade fica livre
            for pedido in self.ms.pedidos:
                if pedido == "cor":
                    self.pintura.proxima_cor()
                    self.ms._avisar("Cor: " + self.pintura.nome_cor)
            if self.ms.ativo and mao is not None and cursor is not None:
                self.pintura.ponto(cursor[0], cursor[1], self.ms.pincel, self.ms.borracha)
                self._bolinha_visivel = True
            elif not self.ms.mao_presente or not self.ms.ativo:
                self._esconder_bolinha()
        elif self.ms.ativo and mao is not None and cursor is not None:
            self.ponteiro.mover(*cursor)
        self.ms.pedidos.clear()
        self.ponteiro.sincronizar(self.ms.botoes)
        cor = self.pintura.nome_cor if self.pintura else None
        return visual_mouse.desenhar(frame, self.ms, mao, fps, self.ponteiro.nome, cor)

    def tecla(self, t):
        if t == ord("a"):
            self.ms.alternar()
        elif t == ord("p"):
            self._alternar_pintura()
        elif self.ms.pintando and t == ord("c"):
            self.pintura.limpar()
        elif self.ms.pintando and t == ord("z"):
            self.pintura.desfazer()
        elif self.ms.pintando and t == ord("n"):
            self.pintura.proxima_cor()
        elif self.ms.pintando and t == ord("s"):
            caminho = self.pintura.salvar()
            self.ms._avisar("Salvo em desenhos/" + os.path.basename(caminho))

    def fechar(self):
        self.ponteiro.fechar()          # solta os botoes e remove o mouse virtual
        if self.pintura is not None:
            self.pintura.fechar()


MODOS = {"desenho": ModoDesenho, "controle": ModoControle, "mouse": ModoMouse}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", choices=list(MODOS) + ["jogo"], default=None,
                    help="sem --modo: pinta por cima da tela (modo mouse com pintura)")
    ap.add_argument("--debug", action="store_true",
                    help="desenho dentro da janela da camera, com a imagem e a barra de "
                         "ferramentas (o mesmo que --modo desenho)")
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--video", type=str, default=None)
    ap.add_argument("--largura", type=int, default=1280)
    ap.add_argument("--altura", type=int, default=720)
    ap.add_argument("--mapa", choices=MAPAS, default="setas",
                    help="teclas de direcao no modo controle")
    ap.add_argument("--direcao", choices=("posicao", "apontar", "ambos"), default="posicao",
                    help="modo controle: 'posicao' move a mao como um joystick; "
                         "'apontar' usa a direcao do indicador (a mao fica parada); "
                         "'ambos' junta os dois: aponta ou arrasta com pinca/paz/punho")
    ap.add_argument("--sem-teclado", action="store_true",
                    help="modos controle e mouse: so mostra, sem enviar teclas nem mover o mouse")
    ap.add_argument("--gravar", type=str, default=None,
                    help="salva a tela processada em um .mp4")
    ap.add_argument("--jogo", action="store_true",
                    help="modo controle: abre junto o jogo Esquiva de Tinta")
    ap.add_argument("--tecla-sem-mao", type=str, default=None,
                    help="modo controle: tecla tocada uma vez quando a mao some "
                         "(com --jogo, o padrao e 'p', que pausa o jogo)")
    ap.add_argument("--pintar", action="store_true",
                    help="modo mouse: ja comeca pintando na tela (tecla p liga/desliga)")
    ap.add_argument("--mudo", action="store_true", help="modo jogo: sem efeitos sonoros")
    args = ap.parse_args()
    if args.debug:
        if args.modo not in (None, "desenho"):
            ap.error("--debug e o modo desenho; nao combina com --modo %s" % args.modo)
        args.modo = "desenho"
    elif args.modo is None:     # padrao: pintar por cima da tela
        motivo = motivo_indisponivel()
        if motivo:
            print("Aviso: %s. Abrindo o desenho na janela da camera." % motivo)
            args.modo = "desenho"
        else:
            args.modo, args.pintar = "mouse", True
    if args.modo == "jogo":     # o jogo nao usa camera: so le o teclado
        from jogo.main import main as jogar
        jogar(["--mudo"] if args.mudo else [])
        return
    if args.pintar and args.modo != "mouse":
        ap.error("--pintar so funciona com --modo mouse")
    if args.jogo and args.modo != "controle":
        ap.error("--jogo so funciona com --modo controle")
    if args.jogo and args.tecla_sem_mao is None:
        args.tecla_sem_mao = "p"

    cap, frame = abrir_entrada(args)
    h, w = frame.shape[:2]
    modo = MODOS[args.modo](w, h, args)
    rastreador = RastreadorMao()
    gravador = None
    fps_video = cap.get(cv2.CAP_PROP_FPS) or 30
    jogo = None
    if args.jogo:   # o jogo e outro programa: so recebe as teclas do sistema
        if getattr(sys, "frozen", False):   # executavel do PyInstaller: ele mesmo abre o jogo
            comando, pasta = [sys.executable, "--modo", "jogo"], os.path.dirname(sys.executable)
        else:
            script = os.path.abspath(__file__)
            comando, pasta = [sys.executable, script, "--modo", "jogo"], os.path.dirname(script)
        jogo = subprocess.Popen(comando, cwd=pasta)
    t0 = anterior = time.monotonic()
    fps = 0.0

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if not args.video:
                frame = cv2.flip(frame, 1)        # efeito espelho para a camera

            agora = time.monotonic()
            dt = max(agora - anterior, 1e-3)
            anterior = agora
            fps = 0.9 * fps + 0.1 / dt if fps else 1 / dt

            mao = rastreador.processar(frame, (agora - t0) * 1000)   # visao
            tela = modo.quadro(frame, mao, dt, fps)                  # regras + tela
            if args.gravar and gravador is None:     # tamanho da janela do modo
                gravador = cv2.VideoWriter(args.gravar, cv2.VideoWriter_fourcc(*"mp4v"),
                                           fps_video, (tela.shape[1], tela.shape[0]))
            if gravador is not None:
                gravador.write(tela)
            cv2.imshow(modo.titulo, tela)

            t = cv2.waitKey(1) & 0xFF
            if t in (ord("q"), 27):
                break
            modo.tecla(t)
    finally:
        # um segundo Ctrl+C no meio da limpeza derrubava o MediaPipe (falha de
        # segmentacao); a limpeza leva menos de um segundo, entao ele e ignorado
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        modo.fechar()
        if jogo is not None and jogo.poll() is None:
            jogo.terminate()
        rastreador.fechar()
        cap.release()
        if gravador is not None:
            gravador.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:   # Ctrl+C no terminal: as teclas ja foram soltas no finally
        print("Encerrado pelo Ctrl+C.")
