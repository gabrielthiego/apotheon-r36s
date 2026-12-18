# Histórico do port, dia a dia

Registro técnico do port manual de Apotheon para o R36S (RK3326, Mali-G31,
~895 MB de RAM, painel 640×480, dArkOS). Escrito para quem não acompanhou o
trabalho: cada dia traz o problema, a hipótese, o que foi aplicado e o
resultado medido ou relatado no teste. Nenhum arquivo do jogo é distribuído
neste repositório; é preciso uma cópia legal própria no Steam.

Método usado em todas as etapas: investigação offline, uma variável por
vez, critério de aprovação escrito antes, pacote com backup + md5 +
restaurador, teste no aparelho no mesmo trecho. Se duas hipóteses seguidas
falham, para e repensa.

## 10 de dezembro de 2026 — o jogo abre

- Montagem inicial: `Apotheon.exe` (IL .NET) no Mono 6.12 ARM64, libs
  nativas do port de FEZ (`libFNA3D`, `libFAudio`), stub de Steamworks
  compilado no aparelho devolvendo sucesso nas chamadas do Steam.
- Menu abre, Campaign carrega `village-act1`, som presente. Era "só
  otimizar" — mas otimizar foi o trabalho dos dias seguintes.
- Texturas: o Mali-G31 não tem DXT; sem conversão, cada textura virava
  RGBA na RAM e o jogo morria por falta de memória. Repack para ASTC 4x4
  (2.477 texturas, 0 erros) resolveu a entrada na fase.
- ASTC 8x8/6x6/5x5 em tudo quebrou a renderização (mancha no menu, fase
  preta/verde). Diagnóstico cruzando log com a lista de texturas do nível
  apontou os culpados. Texhalf (dimensão pela metade, ASTC 4x4) encolheu o
  jogo de 1,9 GB para 1,19 GB e coube na tela, mas o personagem ficou
  invisível: atlas não aceita corte de dimensão.

## 11–15 de dezembro — base do aparelho e referências

- Regra definida: nada de mexer em arquivos de sistema do R36S sem
  aprovação explícita; trabalho de port só dentro da pasta do jogo. Um
  cartão só — reinstalar apaga tudo, backup obrigatório antes.
- Estudo dos ports de referência da biblioteca (TMNT Shredder's Revenge com
  seu `FNARepacker.exe`, FEZ, Charlie Murder e outros FNA/Mono) como fonte
  de launcher, libs e técnica de conversão.
- Áudio: o jogo abre o áudio duas vezes e a segunda abertura colidia.
  Solução contida na pasta do jogo: `dmix` do ALSA + SDL2 do sistema,
  launcher fechando o EmulationStation e trazendo de volta ao sair.
  PulseAudio de sistema foi testado e descartado (dois daemons brigando,
  som no vazio).

## 16 de dezembro — cor, controle, itens e cenário

Dia de correções estruturais, depois de parar a tentativa-e-erro e montar
uma estratégia escrita com estado congelado, hipóteses e critério por etapa.

- **Menu azul — causa provada offline.** As texturas Color do XNB são RGBA
  em memória; o pipeline de conversão assumiu BGRA e trocou vermelho/azul
  em 2.374 texturas. Prova sem tocar no aparelho: decodificar o ASTC e
  comparar a média de cor com o original (laranja virou azul dentro do
  arquivo). Reconversão completa corrigida em ASTC 4x4 tamanho cheio;
  cores originais de volta.
- **Controle morto na Campaign** (menu respondia, jogo não): o jogo estava
  em modo teclado/mouse (`GamepadMode=false`). Correção de uma variável no
  config, com backup; controle voltou e persistiu.
- **Crash ao quebrar escudo/arma e itens invisíveis** (barris, caixas,
  alavancas, catraca, energias): ao quebrar, o jogo lê os pixels da
  textura para gerar os pedaços (TextureGeom) e não reconhece ASTC nesse
  caminho. Correção seletiva em duas rodadas — 275 texturas e depois os
  248 arquivos restantes de `GameObjects` voltaram ao original sem ASTC
  (poucos MB). Armas quebrando sem crash, primeiro mapa praticamente
  inteiro jogável, chefe Hera vencida e subida ao Olimpo.
- **Proporção/HUD:** o jogo é 16:9 num painel 4:3. Escada de resolução
  interna (640×360 → 800×450 → 960×540) melhorou o HUD, mas rasterizar
  grande pesa no combate. Ficou a ideia, vinda dos ports de Well Dweller e
  Crypt Custodian: layout grande, desenho pequeno.
- **Fundo quadruplicado:** Brushes de cenário em texhalf ficaram fluidos,
  mas o fundo repetia 2×2. Causa provada nos XMLs dos níveis: essas peças
  são desenhadas em escala fixa de 24 px por unidade de mundo com
  repetição; textura pela metade = duas repetições por eixo. Correção:
  677 Brushes em tamanho cheio com ASTC 8x8 (mesmo payload do texhalf,
  sem repetir), testado primeiro em 33 amostras visíveis. Fundo único e
  correto confirmado no aparelho. Regra que ficou: nenhuma família ganha
  texhalf sem antes conferir como ela é desenhada.

## 17 de dezembro — fogo, 640 fake, partículas e névoa

- **Fogo era o gargalo** (identificado no teste). Censo offline dos efeitos
  de partícula: o pacote A cortou o teto de memória dos emissores de fogo
  da vila (Budget 5000→500) sem mudança visual pretendida — melhorou. O
  pacote B, reduzindo quantidade de liberação, piorou o jogo inteiro e foi
  revertido. Não repetir B.
- **Shim do 640 fake:** sonda passiva primeiro (registrar tamanhos de
  viewport/FBO/blit sem mudar o desenho), depois o shim de escala:
  layout virtual 1280×720, raster real 640×360, apresentação no painel.
  Resultado: muito fluido e bonito, HUD discreto, roda do zodíaco inteira,
  diálogo legível. Versões seguintes do shim (v3–v6) corrigiram menu,
  símbolo, nomes de itens, contador de FPS no canto (média / 1% low) e a
  chave de iluminação por arquivo.
- **Medições com contador:** interior fechado ~32/25 FPS; área aberta
  correndo 12–15; perto do fogo ~12/10; pior caso aberto 8/4. CPU do Mono
  143–155%, RSS 398–427 MB com swap de 348–366 MB naquela configuração.
- **Limpa total de partículas:** 170 efeitos, 421 emissores acima do teto
  reduzidos; Budget total 1.253.594 → 228.094 (−82%).
- **Névoa pela metade:** a névoa nasce na frente dos prédios também no jogo
  original (confirmado em vídeo); só o teto de quantidade caiu, sem mudar
  opacidade/escala/cor.
- **Luz cheia testada de verdade** (depois de corrigir um bug do launcher
  que forçava luz pela metade): o piscar das junções continuou e o fogo
  engasgou mais. Iluminação reduzida não era a causa do piscar.
- **Junções em ASTC 4x4:** as 159 peças de junção do cenário (edge, floor,
  facade, foundation, wall, window, block) em tamanho cheio 4x4. Jogo bem
  na mão mesmo com FPS baixo, mas o piscar continuou bastante — causa
  provável é arte grande reduzida no desenho 640×360 sem mipmap, não o
  formato ASTC nem a luz.
- Foco redefinido: **Vila de Dion primeiro**, Ágora depois. Se Dion roda
  bem, a maioria dos cenários roda; Artemis (floresta) é o teto e a prova
  final.

## 18 de dezembro — luz zero e cortes invisíveis

O dia do salto. Estado final descrito no README; aqui, a sequência.

1. **Iluminação desligada (shim v8, chave de luz = desligada), estilo
   FEZ** — o port de FEZ no mesmo aparelho já roda com iluminação
   desligada por padrão. Alvos de luz alocados em 4×4, draws/blits
   ignorados. Teste: cena normal na botica e na cidade, correndo ~14/6,
   combate ~12/6 com sensação mais rápida, "bem mais jogável". A tocha
   ilumina e pulsa normalmente. **Luz desligada virou a base aprovada e a
   cópia de segurança do port.**
2. **Névoa a um quarto piorou a sensação** (quadradinhos passando);
   **névoa zero** entrou. Quadradinhos que restaram não eram névoa.
3. **Travada dura na transição interior → vila** (nem rede respondia):
   leitura ao vivo mostrou memória no limite e swap subindo sem parar ao
   carregar a área aberta, com textura 4096×2048 subindo. Não foi a luz
   zero quebrando a cena; foi transição + memória/swap.
4. **Diagnóstico pelado:** todos os 170 efeitos de partícula zerados +
   papelzinho de alerta desligado, cenário/IA/áudio intactos. FPS na vila
   17/12 e o piscar de cenário continuou (não é efeito). Mas o jogo ficou
   seco: sem chama, faísca, ventinho do arremesso ou efeito de energia.
5. **Efeitos essenciais de volta a 10%**, depois **25%** das partículas
   vivas (fogo/tocha, espada, energia/cura), com piso mínimo na chama da
   tocha para ela não sumir na mão. Resto segue zero.
6. **Relevo mínimo:** bumpmaps encolhidos (com luz desligada, ninguém lê
   relevo). Aprovado no teste: jogo "bem lisinho".
7. **Texturas de luz mínimas, ruído/blur encolhidos, amostra de
   minimapa** (mapa da vila inteiro e legível ao sair de porta — a família
   dos 113 minimapas pode encolher). Fundos de tela encolhidos deslocaram
   o menu (fundo não estica) e foram restaurados — lição registrada.
8. **Áudio leve:** removida a conversão 44100→48000 Hz nas duas aberturas
   de áudio. Áudio normal de ouvido, swap calmo (26→44 MB), memória livre
   166–211 MB.
9. **Papelzinho de alerta fica fora** por decisão: só volta se o jogo
   ficar muito leve; a folga vai primeiro para devolver fogo e efeitos.

## O que não repetir (falhas registradas)

- Swizzle R/B no upload; ASTC leve em família errada; texhalf em atlas,
  menu, personagem e Brushes que repetem; SDL2 empacotado + dmix; buffer
  de dmix maior; PulseAudio de sistema; pacote B do fogo
  (quantidade de liberação); trocar a `FNA.dll` pela do FEZ; encolher
  fundo de tela esperando que estique.
- Declarar algo conferido sem conferir: cor quando a mudança é de imagem,
  fonte inteira antes de afirmar presença/ausência.

## Próximos passos

Atlas do HUD em ASTC 8x8 mesmo tamanho → áudio com período maior (critério:
ouvido) → fogo a 50% só na família → validação fora de Dion (Artemis,
Hades, Zeus, Ares, Ágora, barco) → minimapas restantes → legenda PT-BR
piloto → dublagem. Uma variável por vez, com backup e restaurador.
