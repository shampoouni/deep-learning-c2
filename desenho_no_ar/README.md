# Desenho no Ar (C2 + C3 - Visao Computacional)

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

## Modo controle (C3)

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

    python -m jogo                          # so o jogo (teclado)
    python main.py --modo controle --jogo   # controle por gestos + jogo

Setas/WASD movem, Z segurado foca (lento), X ativa o escudo, C/Esc pausam e P so pausa
(o controle toca P quando a mao some). Sobreviva as 5 fases do Borrao.

Arquivos: `maos.py` (visao, comum aos dois modos), `logica.py` / `visual.py` (modo desenho),
`controle.py` / `teclado.py` / `visual_controle.py` (modo controle), `main.py` (laco e `--modo`),
`jogo/` (jogo de demonstracao: `logica.py`, `ataques.py`, `visual.py`, `sons.py`, `main.py`).
O modelo `hand_landmarker.task` e baixado automaticamente na primeira execucao.
