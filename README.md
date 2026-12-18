# Apotheon no R36S (dArkOS)

Port manual de **Apotheon** (Alientrap, motor XNA/FNA) para o console portátil
**R36S** (Rockchip RK3326, GPU Mali-G31, ~895 MB de RAM, painel 640×480),
rodando dArkOS. O trabalho é feito em conjunto com o Muse: investigação
offline, pacotes pequenos e reversíveis, uma variável por vez, e teste no
aparelho a cada etapa.

> **Este repositório não contém arquivos do jogo.** É preciso uma cópia legal
> própria do Apotheon no Steam (depot Linux 208752). Nada aqui baixa,
> distribui ou substitui os arquivos do jogo — só documentação técnica e o
> launcher do port.

## Estado atual (18 de dezembro de 2026)

O jogo está **jogável e fluido na Vila de Dion**, a área aberta usada como
bancada de teste. Os avanços decisivos, em ordem de impacto:

1. **Iluminação dinâmica desligada (estilo FEZ).** Foi o maior salto do port.
   O jogo executava cerca de 17 passes de luz por frame, pintando
   aproximadamente **14,8× a área da tela** só em iluminação. Um shim de
   resolução (ver abaixo) ganhou uma chave de luz; na posição desligada, os
   alvos de luz são alocados em 4×4 e os draws/blits para esses alvos são
   ignorados. A cena continua legível, a tocha continua iluminando e
   pulsando, e a sensação de fluidez na mão melhorou de forma clara
   (correndo na vila ~14 FPS médios, combate ~12, com sensação melhor que os
   números sugerem).
2. **Resolução virtual 1280×720, desenho real 640×360 ("640 fake").** Inspirado
   nos ports de Well Dweller e Crypt Custodian (runtime PortCompat): o jogo
   calcula layout, HUD e fontes como se a tela fosse 1280×720 — HUD discreto
   nos cantos, roda do zodíaco inteira — mas rasteriza de verdade em
   640×360, um quarto dos pixels. Quem faz isso é um shim `LD_PRELOAD`
   restrito à pasta do jogo, que escala viewport/scissor e a apresentação
   para o painel 640×480.
3. **Cortes invisíveis de memória.** Com a luz desligada, várias texturas
   deixaram de ser lidas por qualquer passe e puderam encolher sem mudança
   visual: bumpmaps (relevo), texturas de luz (8,0 MB → 32 KB de payload),
   ruído/blur, névoa zerada (sprite gigante com overdraw contínuo) e amostra
   de minimapa aprovada. Resultado medido: o swap, que subia de 129 para
   186 MB em menos de um minuto e travava o aparelho na transição para a
   vila, acalmou para 26→44 MB; a memória livre subiu de 135–151 MB para
   166–211 MB (RSS do processo ~663 MB).
4. **Áudio leve.** O jogo abre o áudio duas vezes; um `dmix` do ALSA contido
   na pasta do jogo resolve a colisão sem tocar no sistema. A variante atual
   remove a conversão de taxa 44100→48000 Hz (as fontes do jogo são
   44100 Hz), trabalho invisível nas duas aberturas. Som aprovado de ouvido,
   incluindo o som do EmulationStation ao sair.
5. **Efeitos essenciais a 25%.** Depois de um teste diagnóstico com todas as
   partículas zeradas (o jogo ficou seco demais), os efeitos que dão
   identidade ao combate voltaram a 25% das partículas vivas estimadas:
   fogo, chama da tocha (com piso mínimo para não sumir na mão), trilha da
   espada, espada girando arremessada, faísca, quebra de arma/escudo, cura e
   energia. Névoa, fumaça, sangue, fumacinha de morte e o papelzinho de
   alerta dos inimigos seguem desligados por decisão de projeto: tudo que
   não é necessário sai; só volta se sobrar folga, e aí primeiro o fogo.

### Problemas conhecidos

- **Piscar nas junções do cenário** (escadas, pilastras, janelas, bordas):
  arte grande reduzida no desenho 640×360 sem mipmap gera aliasing temporal
  nas linhas finas. ASTC mais forte nas 159 peças de junção não curou;
  pré-filtro dessas peças é o próximo passo planejado.
- **Engasgo ao ser detectado por vários inimigos**: a ativação em cascata
  (IA, física, animação, som) satura a CPU. Não é o papelzinho de alerta em
  si. Cortar IA/radar mudaria o gameplay, então não é feito.
- **Áudio ainda é o maior custo de CPU restante** (threads de áudio somando
  ~30–50% nos instantâneos). Um período de ALSA maior está preparado e não
  instalado; o critério é o ouvido (risco de atraso no som do golpe).

## Como o port funciona

- `Apotheon.exe` (IL .NET, neutro de arquitetura) roda no Mono 6.12 ARM64,
  com as bibliotecas nativas do port de FEZ (`libFNA3D`, `libFAudio`,
  `libtheorafile`). Atenção: as libs corretas são as de `fez/libs/`; as de
  `fez/gamedata/libaarch64/` não reconhecem ASTC.
- Um stub `libSteamworksNative.so` devolve sucesso nas chamadas do Steam;
  sem ele o jogo nem abre. Conquistas, nuvem e leaderboards não funcionam; o
  single-player não depende deles.
- O Mali-G31 não suporta DXT nem RGBA sem custo alto de RAM, então as
  texturas foram convertidas para **ASTC**. Detalhes importantes aprendidos
  no caminho:
  - Texturas Color do XNB são **RGBA** em memória. Uma conversão que assumiu
    BGRA trocou vermelho e azul em 2.374 texturas (o menu ficou azul); a
    prova foi feita offline, decodificando o ASTC e comparando médias de
    cor com o original.
  - **Atlas, personagens, fontes e arte de menu ficam em tamanho cheio.**
    Cortar dimensão (texhalf) deixou o personagem invisível.
  - **Brushes de cenário não aceitam texhalf**: o jogo desenha essas peças
    em escala fixa de 24 px por unidade de mundo com repetição; textura
    pela metade quadruplica o fundo (2×2). A solução foi tamanho cheio com
    ASTC 8x8 — mesmo payload do texhalf, sem repetir.
  - **Objetos quebráveis/interativos precisam da textura original sem
    ASTC**: ao quebrar, o jogo lê os pixels da textura para gerar os
    pedaços (TextureGeom) e não reconhece o formato ASTC nesse caminho —
    crash ao quebrar escudo/arma e itens invisíveis (barris, alavancas,
    catraca). A correção fechou a família inteira de `GameObjects`
    (275 + 248 texturas originais, poucos MB no total).
- O launcher fecha o EmulationStation ao abrir o jogo (liberando RAM) e o
  traz de volta ao sair, usa o SDL2 do sistema e trava os gráficos no
  mínimo (sem sombras, sem blur).

## Método de trabalho

Cada mudança segue o mesmo protocolo, registrado dia a dia em
[`docs/historico.md`](docs/historico.md):

1. Investigação offline primeiro (censo nos arquivos do jogo, prova em
   amostras), sem tocar no aparelho.
2. Uma variável por vez, com critério de aprovação escrito antes do teste.
3. Pacote pequeno com backup, verificação por md5 e restaurador que volta
   byte a byte ao estado anterior.
4. Teste no aparelho, no mesmo trecho, julgando sensação na mão além do
   contador de FPS.
5. Se duas hipóteses seguidas falham, o trabalho para e volta com cabeça
   fria — nada de emendar reação sobre reação.

Regra das três versões: sempre existem a versão base (só abre), a versão
atual aprovada (cópia de segurança) e a versão sendo modificada.

## Imagens e vídeos

Comparações antes/depois (cor, itens, menu, HUD), o estado em 18/12 e
vídeos curtos do fogo antes e da travessia da vila depois da luz zero estão
em [`docs/media.md`](docs/media.md).

![Estado em 18/12](docs/media/estado-18dez.svg)

## Próximos passos

1. Atlas do HUD em ASTC 8x8 no mesmo tamanho (maior vilão de RAM restante;
   ícone borrado, mas aparecendo).
2. Áudio com período maior, se o ouvido aprovar.
3. Fogo a 50% só na família, usando a folga dos cortes invisíveis.
4. Validação fora da Vila de Dion: Artemis (floresta, teto de partículas),
   Hades, Zeus, Ares, Ágora e o barco.
5. Minimapas restantes (113) no mesmo encolhimento da amostra aprovada.
6. Legenda em português brasileiro (piloto da primeira fase pronto, não
   instalado) e, aprovada a legenda, dublagem.

## Instalação (resumo)

1. No Steam (PC), baixe o depot Linux do jogo: `download_depot 208750 208752`
   no console do Steam.
2. Transfira o conteúdo do depot para o R36S em
   `/roms/ports/apotheon/gamedata/` (sem `lib64/` x86-64 e sem o binário
   x86-64).
3. Copie `Apotheon.sh` para `/roms/ports/Apotheon.sh` e as libs ARM64 do
   FEZ para a pasta do port.
4. Converta as texturas para ASTC conforme as regras acima antes de jogar,
   ou o jogo morre por falta de memória na primeira fase.

O passo a passo completo, com os erros e as correções de cada dia, está em
[`docs/historico.md`](docs/historico.md) e nos relatórios em `docs/`.

## Créditos

- Bruno Alves — kit de ports e base de conhecimento
  ([ports-skill-kit](https://github.com/doster00/ports-skill-kit),
  [ports](https://github.com/doster00/ports)); os documentos dele ajudaram
  o Apotheon a chegar ao menu com som.
- Lucas (Mega Ports) — guias de port usados como referência.
- PortMaster / NextOS — padrão de launcher FNA/Mono e runtime de referência.
- Alientrap — Apotheon.
