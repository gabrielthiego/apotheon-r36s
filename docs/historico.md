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
  texhalf sem antes conferir como ela é desenhada. Fotos do erro (proas
  quadruplicadas, ROLL 4x, quatro Zeus) em
  [media.md](media.md#fundo-quadruplicado-texhalf-nos-brushes-1612).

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

## 19 de dezembro — interface, cenário e memória

- HUD e minimapa reduzidos aprovados; atlas de humanos e criaturas em ASTC
  8×8 preservando dimensão; mapa automático desligado e mapa manual intacto.
- Cenário da primeira fase pela metade com compensação de escala, itens mais
  legíveis, contraste e borda fina do personagem.
- Fumaça leve em fluxo, chama pura e explosão aprovadas depois do custo de
  estreia; prefilter de junções corrigiu linhas, mas saiu no mesmo dia por
  sensação de peso.
- GC apertado e sonda residente: RSS de cerca de 725 MB para 656 MB na
  medição da etapa.
- Botões invertidos para o layout do Steam Deck e placas de gatilho do
  tutorial corrigidas.

## 20 de dezembro — streaming, cascata e replicação

- Variáveis `MALLOC_*` aprovadas em Dion e Ágora.
- Descoberta principal: Ambient, Wave Bank e Vocals_Action eram lidos
  inteiros e fixados na RAM, aproximadamente 326 MB. Conversão para
  streaming derrubou memória e swap; foi o maior ganho do port.
- Replicação da receita: 110 minimapas restantes em 1/8, Brushes do resto,
  luz pela metade e estátuas da Ágora.
- Pássaro comum da floresta com varredura de 1 s, sem tocar nos animais
  lendários de caça.
- Trava de apresentação a 30 FPS deu ritmo constante, mas não curou a queda
  da cascata.
- Diagnóstico fechado por duas passagens no mesmo trecho: o custo é repetido
  na ativação de cada ser, não apenas estreia de som ou JIT.
- Patch manual de IL quebrou duas vezes, foi restaurado e suspenso; a rota
  passou a ser dados XML e shim nativo.
- Tempos de procura desencontrados em 210 classes melhoraram a floresta sem
  remover seres.
- Cachorros da casa04, templo dos faunos, plantas quebráveis e alvo
  inacessível foram investigados e separados entre grosso, detalhes e
  acabamento.

## 21 de dezembro — coleta, pré-aquecimento e fechamento

- Coleta em transição de sala instalada e medida: retornos de
  aproximadamente 32 MB e 22 MB nas primeiras trocas, swap zero e
  carregamento Ágora→Artemis mais rápido em teste.
- Pré-aquecimento de Wave Bank e Vocals_Action: 110,5 MB lidos em cerca de
  5,5 s, zero falhas, sem alterar som.
- Menu/splash menores instalados, 19/19 arquivos conferidos.
- Censo de 112 níveis e fechamento aplicado: resto planificado, seamaps de
  Poseidon, legendas PT-BR, balões de fundo fora, templo dos faunos e
  cachorros/classes esquecidas.
- Placas do tutorial traduzidas: 17/17, md5 conferido.
- Vídeo de abertura e créditos testados; reiniciar missão não chama vídeo,
  portanto a legenda não tinha removido vídeo algum.
- Backups antigos removidos do cartão depois da cópia de segurança: pasta do
  jogo de 3,8 GB para 1,1 GB e cartão com 12 GB livres.

## 21 de dezembro (noite) — sequência final e encerramento do trabalho pesado

Ordem sugerida por documento de revisão do Bruno Alves, aplicada um item
por vez, com teste na mão entre eles:

- `NoLighting` testado e rejeitado: cenário do boticário todo aceso, chama
  da tocha continuou sem aparecer em lugar fechado e o engasgo de Dion
  descendo para o barco perto do fogo ficou igual. Revertido no mesmo dia;
  o launcher volta a forçar `<NoLighting>false</NoLighting>`. Sonda do
  teste: 300–334 MB, swap 0 — o engasgo é CPU da cascata com fogo, não
  memória.
- Trava de recuperação do FNA de 500 para 50 ms instalada, com registro de
  quedas de quadro ligado. Aprovada na mão com entusiasmo ("era o que
  faltava"): sessão de 22 min com maior engasgo de 238 ms e só 3 quadros
  acima de 200 ms; o congelamento longo virou câmera lenta curta.
- Espera de recálculo de caminho de 0,1 para 0,02 instalada, contra o
  "bayblade" do alvo inacessível.
- Shim `fake640` v13 com vblank instalado; na sessão da floresta o log
  registrou falha do ioctl e retorno automático à trava por relógio da
  v12, ou seja, o vblank não estava ativo naquela sessão.
- Cache de textura no `GetData` gerado com Mono.Cecil (só `AddEntity`
  alterado, 2 chamadas redirecionadas) e instalado. Floresta depois do
  cache: RSS de 385–398 MB, swap 0, maior engasgo de 124,8 ms, nenhum
  quadro acima de 200 ms; coleta de itens sem engasgar tanto.
- FPS numérico em cena pesada continua baixo (floresta 12–13, Ágora 16–18,
  Dion 15–16), com sensação na mão de jogo normal e câmera lenta mal
  perceptível. Aparelho a 81–82 °C na sonda: calor segura desempenho.
- Dois corpos estranhos numa mesma sessão (fauno vivo só com as pernas que
  se despedaçou ao morrer e cervo morto desconjuntado) ficaram em
  observação: 2 ocorrências numa sessão longa apontam para a física do
  jogo original; 3 ou mais por sessão viram defeito a caçar.
- Trabalho pesado encerrado: a versão atual é a referência e praticamente
  a final; daqui em diante só correção de defeito e acabamento sobre ela.
- Arquivo de atualização só com o delta da noite montado para quem já
  tinha instalado o pacote da tarde (instalador confere md5 da base, faz
  backup único, restaura sozinho se não bater; simulação fora do aparelho
  passou). Não publicado neste repositório por conter `FNA.dll` e
  `Apotheon.exe` modificados.

## Próximos passos

Poseidon completo → Acrópole → compatibilidade com variantes de sistema →
receita de conversão em instalador único → acabamento visual sem pesar no
combate. Uma variável por vez, com backup e restaurador.
