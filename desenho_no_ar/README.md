# Desenho no Ar (Visao Computacional)

Aplicacao com MediaPipe Hand Landmarker (API Tasks).

    pip install -r requirements.txt
    python main.py            # pinta por cima da tela (pinca pinta, paz apaga, 3 dedos trocam a cor)
    python main.py --debug    # desenho na janela da camera, com a imagem e a barra de ferramentas

Pintar na tela precisa de Wayland com layer-shell (Hyprland, Sway, KDE); em outros sistemas o
`python main.py` abre o modo `--debug`. Tabela abaixo: modo `--debug`.

| Gesto | Efeito |
|---|---|
| Pinca (polegar + indicador) | desenha |
| Paz (indicador + medio estendidos) | borracha |
| Mao aberta | move o cursor |
| Cursor parado ~1 s sobre um botao | muda cor/espessura, desfaz, limpa, salva |
| Mao fora da imagem | traco encerrado, cursor some, aviso na tela |

Teclas: `z` desfaz, `c` limpa, `s` salva (PNG transparente em `desenhos/`), `q` sai.

## Modo controle

    python main.py --modo controle [--mapa wasd] [--sem-teclado]

| Entrada | Tecla |
|---|---|
| Mao fora da zona morta | setas / WASD (com diagonais) |
| Pinca | Z |
| Paz | X |
| Punho | C |
| Mao fora da imagem | todas as teclas soltas |

Teclas na janela: `a` arma/desarma (contagem de 3 s para focar o jogo), `k` calibra o centro, `q` sai.

## Mouse por gestos

    python main.py --modo mouse

A mao move o cursor do computador (o retangulo verde da camera corresponde a tela inteira),
a pinca segura o botao esquerdo e a paz da um clique direito: desenhe em qualquer programa.
Tirar a mao da camera solta o botao e libera o mouse. Teclas: `a` pausa, `q` sai.
Com `p` (ou `--pintar`) a mao pinta numa camada transparente por cima de todas as janelas:
pinca pinta, paz e borracha, tres dedos trocam a cor; `z` desfaz, `c` limpa, `n` troca a cor, `s` salva PNG. Precisa de Wayland com
layer-shell e de python-gobject + gtk-layer-shell no sistema.
No Wayland usa um mouse virtual pelo /dev/uinput (usuario no grupo `input`).

## Jogo de demonstracao: Esquiva de Tinta

    python main.py --modo jogo              # so o jogo (teclado)
    python main.py --modo controle --jogo   # controle por gestos + jogo

Setas/WASD movem, Z segurado foca (lento), X ativa o escudo, C/Esc pausam e P so pausa
(o controle toca P quando a mao some). Sobreviva as 5 fases do Borrao.

Pastas: `visao/` (maos.py e o modelo, comum aos modos), `desenho/`, `controle/` e `mouse/` (cada uma
com `logica.py` e `visual.py`; o controle tem tambem `teclado.py` e `ver_teclas.py`, e o mouse
`ponteiro.py`) e `jogo/`
(jogo de demonstracao). So o `main.py` fica fora: ele e o ponto de entrada (`--modo`).
O modelo `visao/hand_landmarker.task` e baixado automaticamente se nao existir.
