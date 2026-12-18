# Imagens e vídeos — antes e depois

Registro visual do port, capturado no próprio R36S (fotos e vídeos da tela).
As comparações pareiam o mesmo tipo de cena antes e depois de cada correção.
Os vídeos são trechos curtos em GIF animado (6 s, 320 px, 8 fps) extraídos
das gravações originais; a qualidade é a da foto da tela, não captura digital.

## Comparações diretas

### Correção de cor (RGBA vs BGRA)

As texturas Color do XNB são RGBA; a primeira conversão assumiu BGRA e
trocou vermelho e azul em 2.374 texturas. À esquerda o símbolo azul da
Alientrap; à direita, a roda do zodíaco laranja depois da reconversão.

![Comparação de cor](media/comparacao-cor.svg)

### Itens e quebráveis de volta

A conversão ASTC em massa fazia objetos seletivos sumirem (barris, caixas,
itens). A correção foi manter 275 texturas de objetos no formato original,
sem ASTC, e depois os 248 arquivos restantes da família GameObjects.

![Comparação do barco](media/comparacao-barco.svg)

### Menu: cor e proporção

À esquerda, o menu de 10/12 com metade azul. À direita, 16/12, arte inteira
na proporção certa depois da correção de cor e do ajuste de resolução.

![Comparação do menu](media/comparacao-menu.svg)

### HUD e fluidez

À esquerda, 16/12, HUD enorme na escala original. À direita, 18/12: layout
virtual 1280×720 com desenho real 640×360 ("640 fake"), HUD discreto nos
cantos e iluminação dinâmica desligada (estilo FEZ), o maior salto de
fluidez do port.

![Comparação de HUD](media/comparacao-hud.svg)

## Estado em 18/12/2026

Luz zero, relevo (bumpmap) mínimo, texturas de luz mínimas, névoa zerada,
efeitos essenciais a 25%, áudio leve sem conversão de taxa. A tocha continua
iluminando e pulsando; o mapa da Vila de Dion aparece inteiro e legível ao
sair de uma porta (amostra de minimapa encolhido aprovada).

![Estado em 18/12](media/estado-18dez.svg)

## Vídeos curtos

### Antes: fogo na vila (17/12, shim 640 fake, luz ainda ligada)

O fogo era o gargalo: ao entrar no campo de visão das chamas, o jogo
engasgava com os passes de iluminação por cima das partículas.

![Vídeo fogo antes](media/video-fogo-antes.svg)

### Depois: travessia da Vila de Dion (18/12, luz zero)

Mesma área aberta, contador de FPS no canto na casa de 11–14 médios, com
sensação na mão melhor que os números: templo, estátua, floresta e o
celeiro pegando fogo no fim do trecho, sem a travada dura de swap.

![Vídeo travessia depois](media/video-travessia-depois.svg)

### Mapa da Vila de Dion (18/12)

O mapa da área aparece ao sair de uma porta, inteiro e legível, mesmo com a
amostra de minimapa encolhida instalada.

![Vídeo mapa de Dion](media/video-mapa-dion.svg)
