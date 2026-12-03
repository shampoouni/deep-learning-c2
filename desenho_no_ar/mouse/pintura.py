"""Abre a camada transparente (mouse/sobreposicao.py) e manda comandos a ela.

A camada precisa de GTK com gtk-layer-shell, que vem do Python do sistema e
nao do venv do projeto. Por isso ela roda como outro processo, com o
primeiro Python do sistema que tenha esses modulos.
"""
import os
import shutil
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
PASTA_DESENHOS = os.path.join(RAIZ, "desenhos")
CORES = [("vermelho", (255, 50, 50)), ("azul", (60, 140, 255)), ("verde", (60, 210, 90)),
         ("amarelo", (255, 220, 40)), ("branco", (255, 255, 255))]
TESTE = ("import gi; gi.require_version('Gtk', '3.0'); "
         "gi.require_version('GtkLayerShell', '0.1'); "
         "from gi.repository import Gtk, GtkLayerShell")


def _python_com_gtk():
    """Primeiro Python fora do venv que consegue abrir a camada."""
    candidatos = ["/usr/bin/python3", shutil.which("python3")]
    for py in dict.fromkeys(c for c in candidatos if c):
        if os.path.realpath(py) == os.path.realpath(sys.executable):
            continue
        try:
            ok = subprocess.run([py, "-c", TESTE], capture_output=True, timeout=10).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            ok = False
        if ok:
            return py
    return None


class Pintura:
    def __init__(self):
        self.proc = None
        self.erro = None
        self.indice_cor = 0
        if not (sys.platform.startswith("linux") and os.environ.get("WAYLAND_DISPLAY")):
            self.erro = "Pintar na tela precisa de Linux com Wayland (layer-shell)."
            return
        py = _python_com_gtk()
        if py is None:
            self.erro = ("Pintar na tela precisa de python-gobject e gtk-layer-shell "
                         "instalados no sistema.")
            return
        self.proc = subprocess.Popen([py, os.path.join(AQUI, "sobreposicao.py")],
                                     stdin=subprocess.PIPE, text=True)
        self._enviar("cor %d %d %d" % CORES[0][1])

    @property
    def disponivel(self):
        return self.proc is not None and self.proc.poll() is None

    @property
    def nome_cor(self):
        return CORES[self.indice_cor][0]

    def _enviar(self, linha):
        if not self.disponivel:
            return
        try:
            self.proc.stdin.write(linha + "\n")
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError):
            self.proc = None

    def ponto(self, x, y, pinta):
        self._enviar("p %.4f %.4f %d" % (x, y, 1 if pinta else 0))

    def esconder(self):
        self._enviar("h")

    def desfazer(self):
        self._enviar("z")

    def limpar(self):
        self._enviar("c")

    def proxima_cor(self):
        self.indice_cor = (self.indice_cor + 1) % len(CORES)
        self._enviar("cor %d %d %d" % CORES[self.indice_cor][1])

    def salvar(self):
        os.makedirs(PASTA_DESENHOS, exist_ok=True)
        caminho = os.path.join(PASTA_DESENHOS, time.strftime("tela_%Y-%m-%d_%H-%M-%S.png"))
        self._enviar("s " + caminho)
        return caminho

    def fechar(self):
        if self.proc is None:
            return
        self._enviar("q")
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=3)
        except (OSError, subprocess.TimeoutExpired):
            self.proc.kill()
        self.proc = None
