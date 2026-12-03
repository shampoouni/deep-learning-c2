"""Janela de teste do modo controle: mostra as teclas que chegam a ela.

Uso:  python controle/ver_teclas.py   (em outro terminal, junto com main.py --modo controle)

Clique nesta janela durante a contagem do controle e deixe o mouse sobre ela.
Ela e uma janela X11 (tkinter), entao no Linux com Wayland tambem confirma que
as teclas chegam a programas XWayland, como a maioria dos jogos.
"""
import tkinter as tk

root = tk.Tk()
root.title("Teclas recebidas")
root.geometry("520x220")
atual = tk.Label(root, text="clique aqui e arme o controle", font=("monospace", 22))
atual.pack(expand=True)
historico = tk.Label(root, text="", font=("monospace", 11), fg="gray")
historico.pack(pady=8)
seguradas, log = set(), []


def atualizar():
    atual.config(text=" ".join(sorted(seguradas)) or "(nenhuma)")
    historico.config(text=" ".join(log[-12:]))


def apertou(evento):
    if evento.keysym not in seguradas:      # ignora a repeticao automatica
        seguradas.add(evento.keysym)
        log.append("+" + evento.keysym)
        atualizar()


def soltou(evento):
    seguradas.discard(evento.keysym)
    log.append("-" + evento.keysym)
    atualizar()


root.bind("<KeyPress>", apertou)
root.bind("<KeyRelease>", soltou)
root.mainloop()
