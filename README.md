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

## Estado atual (21 de dezembro de 2026)

O port está **jogável no R36S**, com Dion, Ágora e floresta de Artemis
testados manualmente depois do fechamento das otimizações principais e da
sequência final da noite de 21/12 (abaixo). A entrada e a saída de salas
foram relatadas como quase instantâneas, o congelamento longo da cascata
virou câmera lenta curta e a coleta de itens parou de engasgar tanto.
Poseidon completo, Acrópole e variantes de sistema ainda precisam de prova
em hardware. O trabalho pesado foi encerrado: daqui em diante, só correção
de defeito e acabamento sobre esta versão.

Os avanços decisivos, em ordem de impacto:

1. **Bancos de áudio em streaming.** Três bancos XACT eram lidos inteiros e
   fixados na RAM: Ambient, Wave Bank e Vocals_Action, aproximadamente
   **326 MB**. A conversão para streaming tirou essa memória fixa do processo;
   na etapa medida, o jogo caiu de cerca de **757 MB para 440 MB** e o swap
   de **276 MB para 0**.
2. **Iluminação dinâmica desligada, estilo FEZ.** O jogo executava cerca de
   17 passes de luz por quadro, pintando aproximadamente **14,8× a área da
   tela**. Com a luz desligada no shim, a cena continua legível, a tocha
   ilumina e pulsa, e névoa, relevo e texturas de luz puderam sair ou
   encolher sem mudança visual relevante.
3. **Resolução virtual 1280×720, desenho real 640×360 ("640 fake").** O jogo
   calcula layout, HUD e fontes como se a tela fosse 1280×720, mas rasteriza
   um quarto dos pixels. Um shim `LD_PRELOAD` restrito à pasta do jogo escala
   viewport/scissor e apresentação para o painel 640×480.
4. **Planificação de texturas do jogo inteiro.** Censo de 112 níveis, atlas
   ASTC 8×8, texturas soltas seguras pela metade com compensação de escala
   em todos os XMLs afetados, 113 minimapas em 1/8, menu/splash menores e
   seamaps de Poseidon instalados.
5. **Memória e ritmo.** GC apertado, variáveis `MALLOC_*`, coleta somente
   após transição de sala assentar, pré-aquecimento dos bancos de combate e
   apresentação limitada a 30 FPS alinhada à tela de 60 Hz.
6. **Cascata de ativação desencontrada.** Tempos de procura por classe entre
   0,19 e 0,31 s, média preservada, templo dos faunos e cachorros/classes
   esquecidas tratados sem remover pessoas ou animais.
7. **Português brasileiro.** Legendas arcaicas para diálogos e gestos,
   balões de fundo ilegíveis removidos mantendo voz e diálogos importantes,
   e 17 placas do tutorial traduzidas com as letras das próprias placas.
8. **Sequência final da noite de 21/12** (ordem sugerida por documento de
   revisão do Bruno Alves, um item por vez, com teste na mão entre eles):
   - `NoLighting` testado e **rejeitado** — cenário do boticário todo
     aceso, chama da tocha continuou sem aparecer em lugar fechado e o
     engasgo de Dion perto do barco/fogo ficou igual; revertido, o
     launcher segue forçando `<NoLighting>false</NoLighting>`.
   - **Trava de recuperação do FNA 500 → 50 ms.** Quando muitos seres
     ativam de uma vez, o congelamento longo de recuperação vira câmera
     lenta curta, quase imperceptível. Sessão de 22 min: maior engasgo de
     238 ms, só 3 quadros acima de 200 ms. Foi a alteração que mais mudou
     a sensação na mão.
   - **Espera de recálculo de caminho 0,1 → 0,02**, contra o "bayblade"
     do ser que vê o jogador mas não alcança e recalcula caminho sem parar.
   - **Shim `fake640` v13 com vblank:** a trava de 30 FPS tenta esperar o
     vblank do DRM e, se o ioctl falhar no aparelho, volta sozinha para a
     trava por relógio da v12 registrando no log — foi o que aconteceu na
     sessão da floresta, portanto o ganho dessa sessão não veio do vblank.
   - **Cache de textura no `GetData`** (gerado com Mono.Cecil sobre o
     executável da espera de caminho, só `AddEntity` alterado): coletar
     item parou de engasgar tanto. Floresta depois do cache: RSS de
     385–398 MB, swap 0, maior engasgo de 124,8 ms, nenhum quadro acima
     de 200 ms.
   - Resultado na mão: jogo completamente jogável, câmera lenta mal
     perceptível no controle. O FPS numérico em cena pesada continua
     baixo (floresta 12–13, Ágora 16–18, Dion 15–16) — o que sumiu foi o
     congelamento longo. Aparelho quente (81–82 °C na sonda) segura
     desempenho: julgue cena pesada com ele frio.
   - Para quem já tinha instalado o pacote da tarde de 21/12 foi montado
     um arquivo de atualização só com o delta da noite (3 arquivos,
     instalador com conferência de md5 da base, backup único e
     restaurador). Ele **não** está neste repositório, porque contém
     `FNA.dll` e `Apotheon.exe` modificados; aqui ficam só a documentação
     e as medições.

A linha completa, desde o primeiro boot, com defeito, correção, ganho e
origem de cada técnica, está em
[`docs/linha-do-tempo.md`](docs/linha-do-tempo.md). O relatório técnico
detalhado está em [`docs/relatorio-tecnico.md`](docs/relatorio-tecnico.md).

### Problemas conhecidos

- **Cascata residual:** muitos animais na floresta e trechos com fogo/barco
  ainda podem engasgar quando vários seres ativam alerta, fala, caminho e
  ataque juntos.
- **Alvo inacessível:** cachorros ou guardas que veem o jogador sem alcançar
  podem recalcular caminho repetidamente.
- **Coleta automática de armadura:** pequeno engasgo perceptível, embora o
  efeito já esteja a 25%; pacote mais leve preparado e não instalado.
- **Acabamento visual:** tocha sem chama visível em alguns ambientes
  fechados, luz opaca perto de parede, fumaça em grupos e linhas/costuras
  pulsando.
- **Provas pendentes:** Poseidon completo, Acrópole, compatibilidade com
  variantes de sistema e receita de conversão em instalador único a partir
  de um depot puro.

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

Comparações antes/depois, galeria organizada das 45 fotos de teste, pôsteres
dos vídeos, vídeos curtos animados, placas do tutorial em português e a foto
do R36S ao lado do Steam Deck na mesma cena da vila estão em
[`docs/media.md`](docs/media.md).

![R36S ao lado do Steam Deck](docs/media/comparacao-steam-deck-r36s.svg)

## Próximos passos

1. Prova completa de Poseidon: barco, mapa do mar, ilha do cavalo, castelo
   que enche por válvulas e cena do gigante.
2. Medição da Acrópole, área com muitos personagens, itens e salas.
3. Compatibilidade com variantes de sistema do R36S e aparelhos próximos.
4. Fechar a receita de conversão em instalador único, sem distribuir
   arquivos do jogo.
5. Acabamento visual: tocha em ambiente fechado, luz de parede, fumaça e
   coleta de armadura, sempre sem pesar no combate.
6. Menu, itens, objetivos, dicas e vídeos em português como etapa separada;
   dublagem somente se as amostras alcançarem interpretação convincente.

## Instalação (resumo)

1. No Steam (PC), baixe o depot Linux do jogo: `download_depot 208750 208752`
   no console do Steam.
2. Transfira o conteúdo do depot para o R36S em
   `/roms/ports/apotheon/gamedata/` (sem `lib64/` x86-64 e sem o binário
   x86-64).
3. Copie o launcher do port para `/roms/ports/Apotheon.sh` e as libs ARM64
   do ambiente FEZ para a pasta do port.
4. Aplique a receita de conversão documentada antes de jogar. Um depot puro
   sem conversão de texturas, streaming de áudio e shim não reproduz o
   estado testado e pode morrer por falta de memória.

O passo a passo histórico, com erros e correções de cada dia, está em
[`docs/historico.md`](docs/historico.md), na
[`linha do tempo técnica`](docs/linha-do-tempo.md) e no
[`relatório técnico`](docs/relatorio-tecnico.md).

## Créditos

- Bruno Alves — kit de ports e base de conhecimento
  ([ports-skill-kit](https://github.com/doster00/ports-skill-kit),
  [ports](https://github.com/doster00/ports)); os documentos dele ajudaram
  o Apotheon a chegar ao menu com som.
- Lucas (Mega Ports) — guias de port usados como referência.
- PortMaster / NextOS — padrão de launcher FNA/Mono e runtime de referência.
- Alientrap — Apotheon.
