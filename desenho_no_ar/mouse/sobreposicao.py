"""Camada transparente por cima de todas as janelas, onde a mao pinta.

E um programa separado porque usa GTK (PyGObject) e o gtk-layer-shell, que
vem do sistema e nao do venv do projeto. O modo mouse o abre com o Python do
sistema e manda comandos pela entrada padrao, um por linha:

    p X Y D      bolinha em (X, Y), em 0..1 da tela; D=1 pinta, D=2 apaga, D=0 so mostra
    h            esconde a bolinha (mao fora da camera)
    cor R G B    cor do pincel (0..255)
    z            desfaz o ultimo traco
    c            limpa tudo
    s CAMINHO    salva o desenho num PNG com fundo transparente
    q            fecha

A camada usa o protocolo layer-shell (Hyprland, Sway, KDE...): fica acima de
tudo e deixa os cliques passarem para as janelas de baixo.
"""
import sys

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import GLib, Gtk, GtkLayerShell  # noqa: E402

ESPESSURA = 6
RAIO_BOLINHA = 10
RAIO_BORRACHA = 30        # pixels


class Sobreposicao:
    def __init__(self):
        self.tracos = []            # [(cor, [(x, y), ...]), ...] em 0..1
        self.atual = None           # traco sendo pintado
        self.cor = (1.0, 0.2, 0.2)
        self.bolinha = None         # (x, y, pintando)

        w = self.janela = Gtk.Window()
        GtkLayerShell.init_for_window(w)
        GtkLayerShell.set_layer(w, GtkLayerShell.Layer.OVERLAY)
        for borda in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM,
                      GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
            GtkLayerShell.set_anchor(w, borda, True)
        GtkLayerShell.set_exclusive_zone(w, -1)          # cobre ate as barras
        GtkLayerShell.set_keyboard_mode(w, GtkLayerShell.KeyboardMode.NONE)
        visual = w.get_screen().get_rgba_visual()
        if visual is not None:
            w.set_visual(visual)                         # fundo realmente transparente
        w.set_app_paintable(True)
        area = Gtk.DrawingArea()
        area.connect("draw", self._desenhar)
        w.add(area)
        w.connect("realize", lambda *_: w.input_shape_combine_region(cairo.Region()))
        w.show_all()
        w.input_shape_combine_region(cairo.Region())     # cliques atravessam a camada
        GLib.io_add_watch(sys.stdin, GLib.IO_IN | GLib.IO_HUP, self._comando)

    # ------------------------------------------------------------- desenho
    def _pintar_tracos(self, cr, largura, altura):
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.set_line_width(ESPESSURA)
        tracos = self.tracos + ([self.atual] if self.atual else [])
        for cor, pontos in tracos:
            cr.set_source_rgb(*cor)
            cr.move_to(pontos[0][0] * largura, pontos[0][1] * altura)
            for x, y in pontos[1:]:
                cr.line_to(x * largura, y * altura)
            if len(pontos) == 1:                          # um toque vira um ponto
                cr.rel_line_to(0.1, 0)
            cr.stroke()

    def _desenhar(self, area, cr):
        largura, altura = area.get_allocated_width(), area.get_allocated_height()
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        self._pintar_tracos(cr, largura, altura)
        if self.bolinha:
            x, y, modo = self.bolinha
            pintando = modo == 1
            if modo == 2:                       # borracha: circulo do tamanho que apaga
                cr.arc(x * largura, y * altura, RAIO_BORRACHA, 0, 6.2832)
                cr.set_source_rgba(1, 1, 1, 0.25)
                cr.fill_preserve()
                cr.set_source_rgba(0, 0, 0, 0.7)
                cr.set_line_width(2)
                cr.stroke()
                return False
            cr.arc(x * largura, y * altura, RAIO_BOLINHA, 0, 6.2832)
            if pintando:
                cr.set_source_rgb(*self.cor)
                cr.fill()
            else:                       # anel na cor atual, com contorno escuro
                cr.set_source_rgba(0, 0, 0, 0.6)
                cr.set_line_width(7)
                cr.stroke_preserve()
                cr.set_source_rgb(*self.cor)
                cr.set_line_width(4)
                cr.stroke()
        return False

    def _apagar(self, x, y):
        """Corta dos tracos tudo o que passa a menos de RAIO_BORRACHA da bolinha."""
        area = self.janela.get_child()
        L, A = area.get_allocated_width(), area.get_allocated_height()
        cx, cy, r2 = x * L, y * A, RAIO_BORRACHA ** 2

        def perto(p):
            return (p[0] * L - cx) ** 2 + (p[1] * A - cy) ** 2 <= r2

        def segmento_perto(p, q):           # o meio do segmento pode cruzar a borracha
            ax, ay, bx, by = p[0] * L, p[1] * A, q[0] * L, q[1] * A
            dx, dy = bx - ax, by - ay
            t = ((cx - ax) * dx + (cy - ay) * dy) / max(dx * dx + dy * dy, 1e-9)
            t = min(max(t, 0.0), 1.0)
            return (ax + t * dx - cx) ** 2 + (ay + t * dy - cy) ** 2 <= r2

        novos = []
        for cor, pontos in self.tracos:
            pedaco = []
            for p in pontos:
                if perto(p):
                    if pedaco:
                        novos.append((cor, pedaco))
                    pedaco = []
                    continue
                if pedaco and segmento_perto(pedaco[-1], p):
                    novos.append((cor, pedaco))
                    pedaco = []
                pedaco.append(p)
            if pedaco:
                novos.append((cor, pedaco))
        self.tracos = novos

    def salvar(self, caminho):
        area = self.janela.get_child()
        largura, altura = area.get_allocated_width(), area.get_allocated_height()
        sup = cairo.ImageSurface(cairo.FORMAT_ARGB32, largura, altura)
        self._pintar_tracos(cairo.Context(sup), largura, altura)
        sup.write_to_png(caminho)

    # ------------------------------------------------------------ comandos
    def _comando(self, fonte, condicao):
        linha = sys.stdin.readline()
        if not linha:                       # o programa principal fechou
            Gtk.main_quit()
            return False
        partes = linha.split()
        if not partes:
            return True
        c = partes[0]
        if c == "p":
            x, y, modo = float(partes[1]), float(partes[2]), int(partes[3])
            pinta = modo == 1
            if modo == 2:
                self._apagar(x, y)
            if pinta:
                if self.atual is None:
                    self.atual = (self.cor, [])
                self.atual[1].append((x, y))
            elif self.atual is not None:
                self.tracos.append(self.atual)
                self.atual = None
            self.bolinha = (x, y, modo)
        elif c == "h":
            if self.atual is not None:
                self.tracos.append(self.atual)
                self.atual = None
            self.bolinha = None
        elif c == "cor":
            self.cor = tuple(int(v) / 255.0 for v in partes[1:4])
        elif c == "z":
            if self.tracos:
                self.tracos.pop()
        elif c == "c":
            self.tracos, self.atual = [], None
        elif c == "s":
            self.salvar(linha[2:].strip())
        elif c == "q":
            Gtk.main_quit()
            return False
        self.janela.queue_draw()
        return True


if __name__ == "__main__":
    Sobreposicao()
    try:
        Gtk.main()
    except KeyboardInterrupt:
        pass
