"""Move o cursor de verdade do sistema e aperta os botoes do mouse.

No Linux com Wayland (Hyprland, GNOME, KDE...) programas comuns nao podem
mover o cursor; por isso criamos um mouse virtual pelo /dev/uinput, como se
fosse um mouse USB de posicao absoluta (o mesmo tipo de "tablet" que as
maquinas virtuais usam). Funciona em qualquer janela e nao precisa de
biblioteca extra: so ioctl e struct da biblioteca padrao.
Requisito: permissao de escrita em /dev/uinput (usuario no grupo 'input').

No Windows, no macOS e no Linux com X11 usamos o pynput, que ja e
dependencia do modo controle.

Interface: Ponteiro.mover(x, y) com x, y em 0..1 (fracao da tela),
Ponteiro.botao("esquerdo"|"direito", apertado) e Ponteiro.fechar().
"""
import os
import struct
import sys
import time

# --- constantes do kernel (linux/input-event-codes.h e linux/uinput.h)
EV_SYN, EV_KEY, EV_ABS = 0x00, 0x01, 0x03
SYN_REPORT = 0
ABS_X, ABS_Y = 0x00, 0x01
BTN_LEFT, BTN_RIGHT, BTN_MIDDLE = 0x110, 0x111, 0x112
UI_SET_EVBIT, UI_SET_KEYBIT, UI_SET_ABSBIT = 0x40045564, 0x40045565, 0x40045567
UI_DEV_CREATE, UI_DEV_DESTROY = 0x5501, 0x5502
BUS_USB = 0x03
ABS_MAX = 32767                       # resolucao do eixo; o compositor escala para a tela
BOTOES = {"esquerdo": BTN_LEFT, "direito": BTN_RIGHT}


class _Uinput:
    nome = "uinput (mouse virtual)"

    def __init__(self):
        import fcntl
        self._fcntl = fcntl
        self.fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
        ioctl = fcntl.ioctl
        ioctl(self.fd, UI_SET_EVBIT, EV_KEY)
        for b in (BTN_LEFT, BTN_RIGHT, BTN_MIDDLE):
            ioctl(self.fd, UI_SET_KEYBIT, b)
        ioctl(self.fd, UI_SET_EVBIT, EV_ABS)
        ioctl(self.fd, UI_SET_ABSBIT, ABS_X)
        ioctl(self.fd, UI_SET_ABSBIT, ABS_Y)
        # struct uinput_user_dev: nome[80], input_id (4 x u16), ff_effects_max,
        # e os vetores absmax, absmin, absfuzz e absflat (64 inteiros cada)
        absmax = [0] * 64
        absmax[ABS_X] = absmax[ABS_Y] = ABS_MAX
        dev = struct.pack("80sHHHHi", b"Desenho no Ar - mouse por gestos",
                          BUS_USB, 0x1234, 0x5678, 1, 0)
        dev += struct.pack("64i", *absmax) + struct.pack("64i", *([0] * 64)) * 3
        os.write(self.fd, dev)
        ioctl(self.fd, UI_DEV_CREATE)
        time.sleep(0.3)     # o compositor precisa de um instante para reconhecer o aparelho

    def _evento(self, tipo, codigo, valor):
        t = time.time()
        os.write(self.fd, struct.pack("llHHi", int(t), int((t % 1) * 1e6), tipo, codigo, valor))

    def mover(self, x, y):
        self._evento(EV_ABS, ABS_X, int(x * ABS_MAX))
        self._evento(EV_ABS, ABS_Y, int(y * ABS_MAX))
        self._evento(EV_SYN, SYN_REPORT, 0)

    def botao(self, nome, apertado):
        self._evento(EV_KEY, BOTOES[nome], 1 if apertado else 0)
        self._evento(EV_SYN, SYN_REPORT, 0)

    def fechar(self):
        try:
            self._fcntl.ioctl(self.fd, UI_DEV_DESTROY)
        finally:
            os.close(self.fd)


class _Pynput:
    nome = "pynput"

    def __init__(self):
        from pynput.mouse import Button, Controller
        self._mouse, self._botoes = Controller(), {"esquerdo": Button.left, "direito": Button.right}
        self.largura, self.altura = _tamanho_tela()

    def mover(self, x, y):
        self._mouse.position = (int(x * (self.largura - 1)), int(y * (self.altura - 1)))

    def botao(self, nome, apertado):
        (self._mouse.press if apertado else self._mouse.release)(self._botoes[nome])

    def fechar(self):
        pass


def _tamanho_tela():
    import tkinter
    raiz = tkinter.Tk()
    raiz.withdraw()
    tamanho = raiz.winfo_screenwidth(), raiz.winfo_screenheight()
    raiz.destroy()
    return tamanho


class Ponteiro:
    """Escolhe o jeito de mover o cursor e lembra quais botoes estao apertados,
    para nunca deixar um botao preso ao sair."""

    def __init__(self, enviar=True):
        self.enviar = enviar
        self.apertados = set()
        self._saida = None
        self.erro = None
        if not enviar:
            return
        wayland = sys.platform.startswith("linux") and os.environ.get("WAYLAND_DISPLAY")
        try:
            self._saida = _Uinput() if wayland else _Pynput()
        except OSError as e:
            self.erro = ("Sem acesso a /dev/uinput (%s). Adicione o usuario ao grupo "
                         "'input' e entre de novo na sessao." % e.strerror)
        except Exception as e:     # pynput ausente, tela inacessivel etc.
            self.erro = "Nao foi possivel controlar o mouse: %s" % e

    @property
    def nome(self):
        return self._saida.nome if self._saida else "nenhum (so visualiza)"

    def mover(self, x, y):
        if self._saida:
            self._saida.mover(min(max(x, 0.0), 1.0), min(max(y, 0.0), 1.0))

    def sincronizar(self, desejados):
        """Aperta e solta so os botoes que mudaram."""
        for b in self.apertados - desejados:
            if self._saida:
                self._saida.botao(b, False)
        for b in desejados - self.apertados:
            if self._saida:
                self._saida.botao(b, True)
        self.apertados = set(desejados)

    def fechar(self):
        self.sincronizar(set())
        if self._saida:
            self._saida.fechar()
            self._saida = None
