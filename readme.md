# Desenho no Ar

Trabalho da C2 de Visão Computacional (FAESA, 2026/2).

A aplicação usa o **MediaPipe Hand Landmarker** (API Tasks) para rastrear a mão pela webcam ou por um vídeo. A ponta do indicador vira um pincel: os gestos da mão desenham, apagam e acionam os botões de uma barra de ferramentas.

## Requisitos

- **Python 3.11** (versão em que a aplicação foi testada)
- Webcam, ou um vídeo de entrada (há um em `desenho_no_ar/samples/`)

As versões das bibliotecas estão fixadas em `desenho_no_ar/requirements.txt`. O MediaPipe 1.x encerra o processo ao criar o detector, por isso usamos a 0.10.

## Instalação

Com `pip`:

```bash
cd desenho_no_ar
python3.11 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Ou com [`uv`](https://docs.astral.sh/uv/), que também baixa o Python 3.11 se ele não estiver instalado:

```bash
cd desenho_no_ar
uv venv -p 3.11
uv pip install -r requirements.txt
```

## Execução

Todos os comandos abaixo são executados dentro de `desenho_no_ar/`. Com `uv`, troque `python` por `uv run python`.

**Com a webcam:**

```bash
python main.py                   # webcam 0
python main.py --camera 1        # outra webcam
```

**Com o vídeo de exemplo, sem precisar de câmera:**

```bash
python main.py --video samples/video_teste.mp4
```

Qualquer outro vídeo funciona da mesma forma: `python main.py --video caminho/do/video.mp4`.

Em computadores mais fracos, reduzir a resolução da câmera deixa a aplicação mais fluida:

```bash
python main.py --largura 640 --altura 360
```

## Como usar

| Gesto | Efeito |
|---|---|
| Pinça (polegar + indicador juntos) | desenha |
| Paz (indicador + médio estendidos) | borracha |
| Mão aberta | apenas move o cursor |
| Cursor parado ~1 s sobre um botão da barra | troca a cor, muda a espessura, desfaz ou limpa |
| Mão fora da imagem | o traço é encerrado, o cursor some e um aviso aparece |

Teclas: `q` ou `ESC` sai, `z` desfaz, `c` limpa, `+` e `-` mudam a espessura.

## Exemplos (`desenho_no_ar/samples/`)

| Arquivo | Conteúdo |
|---|---|
| `video_teste.mp4` | vídeo de entrada (14 s, 1080p) com a mão desenhando, apagando e saindo da imagem |
| `resultado_teste.mp4` | o mesmo vídeo processado pela aplicação, com o desenho e a interface sobrepostos |

## Estrutura do código

Segue a separação do Fruit Ninja da Aula 12:

| Arquivo | Responsabilidade |
|---|---|
| `maos.py` | visão computacional: captura dos 21 landmarks e medidas derivadas (dedos estendidos, distância da pinça) |
| `logica.py` | regras e estado: gestos, traços, cores, espessura, desfazer, botões e perda da mão |
| `visual.py` | desenho da tela: câmera, desenho, barra de ferramentas e HUD |
| `main.py` | laço principal e argumentos de linha de comando |

O modelo `hand_landmarker.task` (Google/MediaPipe, Apache 2.0) já está no repositório e é baixado automaticamente caso não exista.
