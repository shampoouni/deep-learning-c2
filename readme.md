# Desenho no Ar

Projeto da disciplina de Visão Computacional (FAESA, 2026/2).

A aplicação usa o **MediaPipe Hand Landmarker** (API Tasks) para rastrear a mão pela webcam ou por um vídeo. Ao rodar `python main.py`, a mão **pinta direto por cima da tela**, sobre qualquer janela aberta. Os outros modos ficam em opções:

- **Pintar na tela** (padrão): a pinça pinta numa camada transparente acima de todas as janelas; a paz é a borracha e três dedos trocam a cor.
- **Desenho na câmera** (`--debug`): o desenho aparece dentro da janela da câmera, junto com a imagem, os pontos da mão e uma barra de ferramentas.
- **Controle**: a mão vira um joystick virtual que envia teclas ao sistema operacional, para jogar qualquer jogo de teclado pelos gestos.
- **Mouse** (`--modo mouse`): a mão vira o mouse do computador, para desenhar em qualquer programa.

Para demonstrar o modo controle, o projeto traz o **Esquiva de Tinta**, um jogo próprio de desviar de projéteis que só lê o teclado.

## Recursos

Os modos compartilham a mesma visão computacional (`visao/maos.py`) e só trocam as regras e a tela.

| Recurso | Onde |
|---|---|
| **Modo controle por gestos**: a mão vira um joystick virtual com 8 direções e 3 gestos de ação (pinça, paz e punho), enviados como teclas de verdade ao sistema | `controle/` |
| **Mouse por gestos**: a mão move o cursor do sistema, a pinça segura o clique e a paz dá um clique direito, para desenhar em qualquer programa; com `p`, pinta direto por cima da tela | `mouse/` |
| **Jogo de demonstração Esquiva de Tinta**: 5 fases, escudo, pontuação com multiplicador, recordes e pausa automática | `jogo/` |
| **Exportar o desenho**: botão Salvar e tecla `s` geram um PNG com fundo transparente, com flash e miniatura de confirmação | `desenho/` |
| **Gestos estáveis**: a borracha e os gestos do controle só valem depois de 3 quadros seguidos; as direções têm zona morta com histerese | `desenho/logica.py`, `controle/logica.py` |
| **Perda da detecção**: no controle, as teclas são soltas, um aviso aparece e a tecla `P` pausa o jogo; o jogo também pausa quando a janela perde o foco | `controle/logica.py`, `jogo/` |
| **Robustez**: mensagens de câmera por sistema operacional, encerramento seguro com Ctrl+C (sem tecla presa) e `--gravar` para gravar a demonstração | `main.py` |

## Requisitos de interação

| Requisito | Como o projeto atende |
|---|---|
| Captura de vídeo em tempo real | webcam pelo OpenCV (`--camera`), ou um vídeo gravado (`--video`) |
| Modelo de classificação, detecção ou rastreamento | MediaPipe Hand Landmarker, que rastreia os 21 pontos da mão |
| Pelo menos dois comandos | pintar na tela: pinça, paz e três dedos; `--debug`: pinça, paz e cursor parado nos botões; controle: 8 direções, pinça, paz e punho; mouse: mover, pinça e paz |
| Resposta visual | traço por cima da tela e bolinha na cor atual; traço e borracha na tela e anel de progresso nos botões; no controle, direcional e teclas acesas; no mouse, o próprio cursor e a bolinha na janela |
| Comportamento quando a detecção falha | aviso "Mao nao detectada", traço encerrado, teclas e botões do mouse soltos e jogo pausado |
| Indicação do estado atual | PINTANDO NA TELA, MOUSE ATIVO e PAUSADO na janela da câmera; DESENHANDO, APAGANDO, CURSOR e SEM MAO no `--debug`; DESARMADO, ARMANDO e ARMADO no controle |
| Instruções para executar | este README |

## O que é preciso para rodar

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

## Gerar o executável

O script `distribuicao/empacotar.py` usa o [PyInstaller](https://pyinstaller.org) para gerar uma versão que roda sem Python instalado:

```bash
cd desenho_no_ar
pip install pyinstaller
python distribuicao/empacotar.py
```

O resultado fica em `desenho_no_ar/dist/`: a pasta `desenho-no-ar/`, com o executável `desenho-no-ar` (no Windows, `desenho-no-ar.exe`) e a pasta `_internal` ao lado, e um `.zip` dela com o nome do sistema, pronto para anexar num release. O executável aceita as mesmas opções do `main.py` (`--debug`, `--modo controle`, `--modo jogo`...), e os desenhos salvos e os recordes do jogo ficam ao lado dele.

O PyInstaller não gera executável para outro sistema: o de Linux sai de um Linux e o de Windows, de um Windows. A versão de Linux tem cerca de 190 MB zipada, quase toda do OpenCV que o MediaPipe exige. Pintar na tela continua precisando do `python-gobject` e do `gtk-layer-shell` do sistema, como na versão com Python.

## Execução

Todos os comandos abaixo são executados dentro de `desenho_no_ar/`. Com `uv`, troque `python` por `uv run python`.

**Com a webcam:**

```bash
python main.py                   # pinta por cima da tela (webcam 0)
python main.py --debug           # desenho na janela da câmera, com a imagem e a barra
python main.py --camera 1        # outra webcam
```

Pintar na tela precisa de Linux com Wayland e *layer-shell* (Hyprland, Sway, KDE); veja [Pintar por cima da tela](#pintar-por-cima-da-tela). Em outros sistemas, `python main.py` avisa e abre o desenho na janela da câmera.

**Com o vídeo de exemplo, sem precisar de câmera:**

```bash
python main.py --debug --video samples/video_teste.mp4
```

Qualquer outro vídeo funciona da mesma forma: `python main.py --debug --video caminho/do/video.mp4`.

Em computadores mais fracos, reduzir a resolução da câmera deixa a aplicação mais fluida:

```bash
python main.py --largura 640 --altura 360
```

## Desenho na janela da câmera (`--debug`)

Mostra a imagem da câmera com os pontos da mão, o estado e uma barra de ferramentas, o que ajuda a entender o que o detector está vendo.


| Gesto | Efeito |
|---|---|
| Pinça (polegar + indicador juntos) | desenha |
| Paz (indicador + médio estendidos) | borracha (liga depois de 3 quadros seguidos, para um quadro mal detectado não apagar nada) |
| Mão aberta | apenas move o cursor |
| Cursor parado ~1 s sobre um botão da barra | troca a cor, muda a espessura, desfaz, limpa ou salva |
| Mão fora da imagem | o traço é encerrado, o cursor some e um aviso aparece |

Teclas: `q` ou `ESC` sai, `z` desfaz, `c` limpa, `s` salva, `+` e `-` mudam a espessura.

O **Salvar** exporta o desenho como PNG com fundo transparente na pasta `desenho_no_ar/desenhos/`. A tela pisca como uma foto e uma miniatura do desenho salvo aparece no canto por alguns segundos.

## Modo controle por gestos

```bash
python main.py --modo controle                 # setas + Z/X/C
python main.py --modo controle --mapa wasd     # WASD + Z/X/C
python main.py --modo controle --sem-teclado   # só mostra, não envia teclas
python main.py --modo controle --jogo          # abre junto o jogo de demonstração
python main.py --modo controle --direcao apontar   # direção pelo indicador
python main.py --modo controle --direcao ambos     # aponta ou arrasta um gesto
```

A posição da mão em relação a um ponto neutro funciona como um direcional. O ponto usado é a base do dedo médio, que quase não se move quando os dedos fazem gestos.

| Entrada | Tecla |
|---|---|
| Mão fora da zona morta (círculo branco) | setas (ou WASD), com diagonais |
| Indicador esticado apontando (com `--direcao apontar`) | setas (ou WASD), com diagonais |
| Pinça (polegar + indicador juntos) | `Z` (confirmar) |
| Paz (indicador + médio estendidos) | `X` (cancelar) |
| Punho (todos os dedos dobrados) | `C` (menu) |
| Mão aberta | só move o direcional |
| Mão fora da imagem | todas as teclas são soltas e um aviso aparece |

Com `--direcao apontar`, a mão fica parada e a direção vem do indicador: estique só ele e aponte, girando o pulso. As setas reagem no primeiro quadro, e uma seta verde na tela mostra a direção lida. Esse modo pede menos movimento e é mais preciso em jogos de desviar; a desvantagem é que não dá para mover e fazer pinça ao mesmo tempo.

O `--direcao ambos` junta os dois jeitos: apontar o indicador move, e pinça, paz ou punho apertam a tecla e, se você arrastar a mão sem desfazer o gesto, também movem. O centro do arrasto é o ponto onde o gesto começou (o círculo aparece ali), então começar uma pinça nunca move nada sozinho e não é preciso calibrar. A mão aberta é a posição de descanso. Assim dá para segurar o foco do jogo (pinça) e andar ao mesmo tempo.

Com `--tecla-sem-mao p`, o controle também toca a tecla `P` uma vez quando a mão some. O Esquiva de Tinta usa essa tecla para pausar, e o `--jogo` já liga essa opção.

As teclas ficam pressionadas enquanto o gesto dura, como num teclado de verdade. Para usar:

1. Rode o programa. Ele começa **desarmado**: mostra as teclas que enviaria, mas não envia nenhuma.
2. Com a janela da câmera em foco, aperte `k` com a mão na posição de descanso para recalibrar o centro.
3. Aperte `a` para armar. Durante a contagem de 3 s, clique na janela do jogo.
4. Para parar, volte à janela da câmera e aperte `a` de novo, ou `q` para sair. Ao sair, todas as teclas são soltas.

Detalhes que deixam o controle estável:

- **Zona morta com histerese**: a direção liga a 7% da imagem e só desliga abaixo de 4,9%.
- **Gestos com confirmação**: um gesto só vale depois de 3 quadros seguidos.
- **Tolerância de detecção**: as teclas só são soltas após 6 quadros sem mão.

Para conferir se as teclas estão saindo, rode `python controle/ver_teclas.py` em outro terminal. Ele abre uma janela que mostra cada tecla recebida; clique nela durante a contagem.

As teclas vão para a janela em foco, pelo [`pynput`](https://pypi.org/project/pynput/). No Windows e no macOS funciona direto (no macOS é preciso liberar o terminal em *Acessibilidade*). No Linux com Wayland, o `pynput` só alcança janelas XWayland, que é o caso da maioria dos jogos rodando pela Steam/Proton.

## Mouse por gestos

```bash
python main.py --modo mouse                 # a mão move o cursor do computador
python main.py --modo mouse --sem-teclado   # só mostra, não mexe no mouse
python main.py --modo mouse --pintar        # pintando por cima da tela (o mesmo que python main.py)
```

A mão vira o mouse do computador, então dá para desenhar em qualquer programa (Krita, GIMP, um quadro branco no navegador), clicar e arrastar janelas. A janela da câmera fica pequena (640 px) para não cobrir o que você está desenhando: ela mostra a área ativa, uma bolinha onde a mão está e o estado.

| Gesto | Efeito |
|---|---|
| Mão dentro do retângulo verde (área ativa) | move o cursor; o retângulo corresponde à tela inteira |
| Pinça (polegar + indicador juntos) | segura o botão esquerdo: desenha ou arrasta |
| Paz (indicador + médio estendidos) | um clique direito |
| Mão fora da imagem | solta o botão; o cursor fica parado e o mouse de verdade volta a funcionar normalmente |

Teclas na janela da câmera: `a` pausa e volta, `p` liga e desliga a pintura na tela, `q` sai. Ao sair, o botão é sempre solto.

### Pintar por cima da tela

É o modo padrão (`python main.py`). Com `p` ele vira o mouse normal e volta. A mão pinta numa camada transparente que fica **por cima de todas as janelas**. Nesse modo só a bolinha aparece na tela: o cursor de verdade não é usado e nada é clicado, e os cliques do mouse real atravessam a camada para as janelas de baixo.

| Gesto ou tecla | Efeito |
|---|---|
| Pinça | pinta |
| Paz | borracha: apaga os traços por onde a bolinha passa (o círculo mostra o tamanho) |
| Três dedos (indicador, médio e anelar) | troca a cor |
| `c` / `z` | limpa tudo / desfaz |
| `n` | também troca a cor (vermelho, azul, verde, amarelo, branco) |
| `s` | salva o desenho como PNG transparente em `desenho_no_ar/desenhos/` |
| `p` | volta ao mouse normal (os traços continuam na tela) |

A camada usa o protocolo *layer-shell* do Wayland (Hyprland, Sway, KDE) e roda como um processo separado com o Python do sistema, porque precisa do GTK: no Arch, `sudo pacman -S python-gobject gtk-layer-shell`. Em outros sistemas a pintura avisa que não está disponível, e o `python main.py` abre o desenho na janela da câmera. A bolinha na tela mostra a cor atual.

- **Bolinha estável:** o cursor segue a base do indicador, que quase não se move ao fechar a pinça, então o traço começa exatamente onde o cursor estava.
- **Sem tremor e sem atraso:** a posição passa por um filtro *One Euro* (Casiez, Roussel e Vogel, 2012), que suaviza muito com a mão parada e quase nada com a mão rápida.
- **Cliques confirmados:** a pinça aperta e solta depois de 2 quadros seguidos, e a paz precisa de 3, para uma detecção falsa não clicar.

No Windows, no macOS e no Linux com X11, o cursor é movido pelo `pynput`. No Linux com Wayland (Hyprland, GNOME, KDE), programas comuns não podem mover o cursor; por isso o modo cria um mouse virtual pelo `/dev/uinput`, sem nenhuma biblioteca extra. Para isso o usuário precisa estar no grupo `input` (`sudo usermod -aG input $USER` e entrar de novo na sessão).

## Jogo de demonstração: Esquiva de Tinta

```bash
python main.py --modo jogo              # só o jogo (teclado)
python main.py --modo jogo --mudo       # sem som
python main.py --modo controle --jogo   # controle por gestos + jogo
```

Você é uma gota de tinta presa numa tela de pintura e precisa desviar dos ataques do **Borrão**, uma mancha de tinta com cara de poucos amigos. Cada fase acaba quando a paciência dele se esgota; vencendo as 5 fases, você vence o Borrão.

| Tecla | Gesto no modo controle | Efeito |
|---|---|---|
| Setas ou WASD | mover a mão | move a gota |
| `Z` segurado (ou Shift) | pinça | foco: movimento lento e preciso, mostra o ponto de colisão |
| `Z` ou Enter | pinça | confirma nos menus |
| `X` | paz | escudo que absorve a tinta por 0,8 s (recarga de 5 s) |
| `C` ou Esc | punho | pausa e despausa |
| `P` | mão sai da câmera | só pausa |

- **Fases:** Garoa, Na mira, Pinceladas, Redemoinho e Obra-prima. Cada uma combina ataques diferentes (chuva, tiros mirados, pinceladas com uma abertura, respingos que explodem e um redemoinho), e a tinta fica mais rápida a cada fase.
- **Avisos:** antes dos tiros e dos respingos, uma seta ou um alvo mostra de onde vem o ataque.
- **Pontos:** sobreviver soma pontos. As gotas douradas valem 100 e aumentam o multiplicador (até x5), e levar dano zera o multiplicador.
- **Dificuldades:** Fácil (5 vidas, tinta mais lenta, recomendado para gestos), Normal (3 vidas) e Difícil (2 vidas). O recorde de cada uma fica em `jogo/recordes.json`.
- **Pausa automática:** o jogo pausa sozinho quando a janela perde o foco, porque nesse caso as teclas do controle deixam de chegar.

No Linux, o jogo abre pelo XWayland (`SDL_VIDEODRIVER=x11`) para receber as teclas do `pynput`. A arte é feita só com formas geométricas e os sons são sintetizados na hora, então o jogo não depende de arquivos de terceiros.

## Exemplos (`desenho_no_ar/samples/`)

| Arquivo | Conteúdo |
|---|---|
| `video_teste.mp4` | vídeo de entrada (14 s, 1080p) com a mão desenhando, apagando e saindo da imagem |
| `resultado_teste.mp4` | o mesmo vídeo processado pela aplicação, com o desenho e a interface sobrepostos |

## Estrutura do código

Segue a separação do Fruit Ninja da Aula 12: a visão fica em `visao/`, e cada modo tem a sua pasta com as regras (`logica.py`) separadas da tela (`visual.py`). Só o `main.py` fica fora das pastas, porque ele é o único ponto de entrada:

```
desenho_no_ar/
├── main.py              laço principal, escolha do modo (--modo) e argumentos
├── visao/               maos.py + modelo hand_landmarker.task
├── desenho/             modo desenho
├── controle/            modo controle por gestos
├── mouse/               modo mouse por gestos
├── jogo/                jogo de demonstração Esquiva de Tinta
├── samples/             vídeo de teste e resultado processado
└── distribuicao/        empacotar.py: gera o executável com o PyInstaller
```

| Arquivo | Responsabilidade |
|---|---|
| `main.py` | laço principal, escolha do modo (`--modo desenho`, `controle`, `mouse` ou `jogo`) e argumentos de linha de comando |
| `visao/maos.py` | visão computacional: captura dos 21 landmarks e medidas derivadas (dedos estendidos, distância da pinça) |
| `desenho/logica.py` | regras do modo desenho: gestos, traços, cores, espessura, desfazer, salvar, botões e perda da mão |
| `desenho/visual.py` | tela do modo desenho: câmera, desenho, barra de ferramentas e HUD |
| `controle/logica.py` | regras do modo controle: direcional virtual, gestos de ação, armar/desarmar, calibração |
| `controle/teclado.py` | envio das teclas ao sistema (aperta e solta só o que mudou) |
| `controle/visual.py` | tela do modo controle: direcional, teclas acesas, contagem e avisos |
| `controle/ver_teclas.py` | janela de teste que mostra as teclas recebidas |
| `mouse/logica.py` | regras do modo mouse: área ativa, filtro One Euro, pinça e clique direito |
| `mouse/ponteiro.py` | move o cursor do sistema (uinput no Wayland, pynput nos outros) |
| `mouse/visual.py` | janela pequena do modo mouse: área ativa, bolinha e estado |
| `mouse/pintura.py` | abre a camada de pintura e manda os comandos para ela |
| `mouse/sobreposicao.py` | camada transparente por cima da tela (GTK + layer-shell) |
| `jogo/logica.py` | regras do jogo: jogador, gotas, escudo, pontos, fases, pausa e recorde (sem pygame) |
| `jogo/ataques.py` | os ataques do Borrão e o roteiro das 5 fases |
| `jogo/visual.py` | tela do jogo em pygame: Borrão, arena, HUD e menus |
| `jogo/sons.py` | efeitos sonoros sintetizados com numpy |
| `jogo/main.py` | laço do jogo e leitura do teclado |

O `visao/maos.py` é compartilhado: os modos usam a mesma visão computacional e só trocam as regras e a tela. O jogo segue a mesma separação entre regras e tela, e não conhece a câmera: ele recebe só teclas, como qualquer outro jogo.

Com `--gravar saida.mp4`, a tela processada é salva em vídeo, o que ajuda a gravar a demonstração.

O modelo `visao/hand_landmarker.task` (Google/MediaPipe, Apache 2.0) já está no repositório e é baixado automaticamente caso não exista.
