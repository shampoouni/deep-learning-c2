"""Envio das teclas para o sistema operacional (pynput).

Recebe o conjunto de teclas que devem estar pressionadas e aperta/solta so
o que mudou desde o quadro anterior, como um teclado de verdade: segurar a
mao para a direita equivale a segurar a seta para a direita.

As teclas vao para a janela que estiver em foco. No Linux com Wayland, o
pynput so alcanca janelas XWayland (a maioria dos jogos via Steam/Proton);
veja o README.
"""


class Teclado:
    def __init__(self, enviar=True):
        self.pressionadas = set()
        self._ctrl = None
        if not enviar:
            return
        try:
            from pynput.keyboard import Controller, Key
        except Exception as erro:  # sem pynput ou sem servidor grafico
            raise SystemExit("Nao foi possivel usar o pynput (%s). Instale com "
                             "'pip install -r requirements.txt' ou rode com "
                             "--sem-teclado para so visualizar." % erro)
        self._ctrl = Controller()
        self._especiais = {"up": Key.up, "down": Key.down,
                           "left": Key.left, "right": Key.right}

    def _tecla(self, nome):
        return self._especiais.get(nome, nome)

    def sincronizar(self, desejadas):
        desejadas = set(desejadas)
        for nome in self.pressionadas - desejadas:
            self._enviar(nome, False)
        for nome in desejadas - self.pressionadas:
            self._enviar(nome, True)
        self.pressionadas = desejadas

    def _enviar(self, nome, apertar):
        if self._ctrl is None:
            return
        if apertar:
            self._ctrl.press(self._tecla(nome))
        else:
            self._ctrl.release(self._tecla(nome))

    def soltar_tudo(self):
        self.sincronizar(set())
