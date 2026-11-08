# Desenho no Ar (C2 - Visao Computacional)

Aplicacao com MediaPipe Hand Landmarker (API Tasks). A ponta do indicador vira um pincel.

    pip install -r requirements.txt
    python main.py

| Gesto | Efeito |
|---|---|
| Pinca (polegar + indicador) | desenha |
| Paz (indicador + medio estendidos) | borracha |
| Mao aberta | move o cursor |
| Cursor parado ~1 s sobre um botao | muda cor/espessura, desfaz, limpa |
| Mao fora da imagem | traco encerrado, cursor some, aviso na tela |

Arquivos: `maos.py` (visao), `logica.py` (regras/estado), `visual.py` (tela), `main.py` (laco).
O modelo `hand_landmarker.task` e baixado automaticamente na primeira execucao.
