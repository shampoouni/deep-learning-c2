# Desenho no Ar (Visao Computacional)

Aplicacao com MediaPipe Hand Landmarker (API Tasks). A ponta do indicador vira um pincel.

    pip install -r requirements.txt
    python main.py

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

## Jogo de demonstracao: Esquiva de Tinta

    python main.py --modo jogo              # so o jogo (teclado)
    python main.py --modo controle --jogo   # controle por gestos + jogo

Setas/WASD movem, Z segurado foca (lento), X ativa o escudo, C/Esc pausam e P so pausa
(o controle toca P quando a mao some). Sobreviva as 5 fases do Borrao.

Pastas: `visao/` (maos.py e o modelo, comum aos modos), `desenho/` e `controle/` (cada uma
com `logica.py` e `visual.py`; o controle tem tambem `teclado.py` e `ver_teclas.py`) e `jogo/`
(jogo de demonstracao). So o `main.py` fica fora: ele e o ponto de entrada (`--modo`).
O modelo `visao/hand_landmarker.task` e baixado automaticamente se nao existir.
