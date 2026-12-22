# Colaboração e correção da física — 21 e 22 de dezembro de 2026

Registro técnico do que cada colaborador adicionou ao port de Apotheon para o
R36S, dos parâmetros usados, do defeito encontrado no pacote de lógica a
30 Hz, da correção aplicada e do resultado do teste em hardware. Este
repositório não contém arquivos do jogo; os hashes abaixo servem apenas para
identificar versões de pacotes de atualização trocados entre os colaboradores.

## Linha do tempo e créditos

### Bruno Alves (documentação e documento de correção, até 21/12)

- Documentos de port que ajudaram desde o início, incluindo o caminho do som
  que levou o jogo ao menu com áudio.
- Sugestão de ETC2/cache/mipmap para texturas, avaliada e não aplicada:
  ASTC 8×8 já comprime mais, o motor não reconhece ETC2 e mipmap aumentaria
  o consumo de RAM.
- Documento de correção produzido com o Claude do Bruno, aplicado um item
  por vez em 21/12, nesta ordem:
  1. **FNA: limite de recuperação de atraso de 500 ms para 50 ms.** Era o que
     faltava contra o congelamento em cascata: a câmera lenta curta em
     combate pesado passou a se recuperar rápido. Sessão de 22 min: RSS
     máximo de 448 MB, swap do jogo de 7 MB, maior engasgo de 238 ms, só
     3 quadros acima de 200 ms.
  2. **Espera de recálculo de caminho: 0,1 s para 0,02 s**, contra o
     comportamento de inimigos girando sem sair do lugar quando não alcançam
     o jogador.
  3. **Vblank no shim** (v13), com ressalva registrada: em uma sessão o log
     mostrou falha do ioctl e queda para a trava antiga por relógio.
  4. **Cache de textura que o jogo lia mas nunca gravava**, gerado com
     Mono.Cecil sobre a base já com a espera de caminho; só o método
     `AddEntity` mudou, nas 2 chamadas `GetData`. Na floresta com o cache:
     RSS de 385 a 398 MB, swap do jogo 0 MB, textura viva de 139,7 MB,
     maior engasgo de 124,8 ms e nenhum acima de 200 ms.
- Com essa sequência o jogo foi julgado completamente jogável em 21/12 e o
  trabalho pesado foi encerrado.

### Kleber (pacote "rodar liso", 22/12)

Pacote `Apotheon-R36S-liso-20261222.zip`, para quem já tinha os pacotes de
21/12, com instalador, restaurador, backup único, manifesto MD5 e chaves de
reversão. O que ele adicionou:

- **Lógica do jogo a 30 Hz** (era 60 Hz), com a **física mantida a 60 Hz em
  2 subpassos**. Antes, um quadro lento fazia o jogo rodar a lógica até
  3 vezes para se recuperar.
- **Busca de caminho dos inimigos reescrita**, produzindo as mesmas rotas.
  Medido em PC na nuvem, não no R36S: 4.000 casos comparados, 0 diferenças,
  tempo total de 1.625 ms para 455 ms. Floresta com inimigos aglomerados:
  cerca de 40% menos CPU na lógica e simulação total de 25% a 30% menor.
- **FNA: limite de recuperação de 50 ms para 66,7 ms**, ajustado ao novo
  ritmo de 30 Hz.
- **Boot da PortVerse** antes do jogo, ligado ao launcher pelo instalador.
- Chaves por arquivo vazio em `ports/apotheon/gamedata/`:
  `apo-logica60.txt` volta a lógica a 60 Hz mantendo a busca de caminho nova;
  `apo-turbo.txt` é experimental e coloca também a física a 30 Hz, com risco
  de falha de colisão. Nenhuma das duas foi ativada neste teste.

Resultado em hardware: fluidez aprovada de imediato, jogo descrito como
muito liso e redondo, corrida na Ágora muito fluida. Medição aos 8,5 min de
sessão: RSS de 388 MB, swap de 8 MB, 465 MB disponíveis. Aos 32 min: RSS de
515 MB, swap de 30 MB, 301 MB disponíveis. Aos cerca de 36 min, na floresta,
o processo caiu com SIGSEGV em código nativo do Mono, sem exceção gerenciada
clara no trecho final do log; causa ainda não isolada.

## O defeito: impulso de um tick aplicado em dobro

Sintomas observados em hardware com o pacote original:

- Pulo alto demais, do jogador e dos inimigos.
- Armas lançadas que giram atravessando inimigo, parede e chão: machadinha
  sempre, faca às vezes, Champion Sagaris sempre. Javelin, flecha, lança e
  espada lançada acertavam normalmente. Machadinha batendo na mão acertava.
- Alcance do ancinho estranho, parecendo acertar mais longe.
- Silhueta coletável descendo pela parede do barco ao quebrar uma caixa.

Causa, confirmada na leitura do IL: no jogo original, ações como o pulo são
um **impulso de um tick só**. Em `CFunc.Movement`, o pulo soma
`BaseMovementForce * ForceMultiply_Jump` à força, zera a velocidade Y antes,
trava a repetição com `nextjump = Time + 0,3` e chama `Body.ApplyForce` uma
única vez. A 60 Hz essa força age em um passo de física e some, porque o
motor limpa `Force`/`Torque` a cada passo.

No pacote a 30 Hz, para a lógica continuar mandando como se rodasse a 60 Hz,
`Apo30.Hz.Step` guardava `Force` e `Torque` de todos os corpos antes do
primeiro subpasso e **restaurava tudo** para o segundo. Isso é correto para
força contínua, como andar, escalar e nadar, que a lógica só reafirma a cada
2 quadros. Mas também reaplicava o impulso de um tick, que passava a agir em
2 subpassos: o pulo subia com o dobro do empurrão, e armas lançadas saíam com
o dobro de força e de torque. Os números do lançamento mostram por que só
algumas falhavam: machadinha usa força 2000 e torque 250, faca força 1250 e
torque 250, javelin força 3500 e torque zero. Corpo pequeno, rápido e girando
atravessa o alvo entre um passo e outro; corpo reto e maior ainda registra o
contato. Revisão das 103 classes de armas e projéteis (46 do jogador,
6 especiais, 51 variantes de inimigo) apontou 17 em risco alto pelo mesmo
mecanismo, todas cobertas pela correção abaixo.

Lição para quem for repetir a técnica: **ao restaurar força entre subpassos,
separar força contínua de impulso**. Restaurar tudo é o erro; o impulso foi
dimensionado para um passo só.

## A correção

Mudança restrita ao `Apo30.dll`, executável intocado. O `Step` passou a
guardar a força e o torque do tick de lógica anterior por corpo e a restaurar,
por componente, só a **parte contínua**: mesmo sinal nos dois ticks, menor
módulo. Impulso novo não existia no tick anterior, então não é reaplicado.
Torque segue a mesma regra. Os dicionários de histórico são limpos se
passarem de 8.192 corpos.

```csharp
static float Cont(float cur, float prev) {
 if (cur == 0f || prev == 0f || (cur < 0f) != (prev < 0f)) return 0f;
 float a = Math.Abs(cur), b = Math.Abs(prev);
 return cur < 0f ? -Math.Min(a, b) : Math.Min(a, b);
}
```

Parâmetros e identificação:

- `Apo30.dll` original do pacote, MD5 `186e87af7bed45b544cf2dc760a61330`.
- `Apo30.dll` corrigido, MD5 `6469f0a327101d91f4e3a1726f083e2a`.
- Lógica a 30 Hz, física a 60 Hz em 2 subpassos, FNA com recuperação de
  66,7 ms, chaves `apo-logica60.txt` e `apo-turbo.txt` não ativadas.
- Save e texturas não foram tocados em nenhuma etapa.

Erro nosso no caminho, registrado para não repetir: a primeira compilação da
correção saiu com referência errada de `HashSet<T>` para `mscorlib 4.0.0.0`,
quando no Mono/.NET Framework esse tipo mora em `System.Core`. O jogo abria,
o pulo já estava normal e a machadinha acertava, mas ao inimigo procurar
caminho vinha `BadImageFormatException` em `Apo30.Paths`. A compilação foi
refeita com as referências idênticas às do original (31 TypeRefs e
90 MemberRefs conferidos, único tipo a mais `Dictionary` vindo da correção) e
só então instalada. Quem compilar fora do ambiente do jogo precisa conferir
o mapa tipo para assembly contra o binário original antes de instalar.

## Resultado do teste final

Com a peça corrigida instalada e o jogo fechado durante a troca, o teste em
hardware na floresta passou: caça, lobo morto, muitas armas usadas, pulo e
arremessáveis normais, fluidez do pacote mantida e nenhuma tela de erro. O
log da sessão termina com o save gravado e nenhuma exceção nova.

Pendências honestas: a queda com SIGSEGV na floresta com o pacote original
ainda não foi reproduzida nem isolada; a silhueta da caixa do barco e a tocha
que não ficava acesa seguem sem veredito final; o freio de soltar o botão de
pulo, que multiplica a velocidade Y por 0,85 por tick e a 30 Hz age metade
das vezes, foi identificado como possível causa de pulo de toque flutuante e
ficou fora desta correção para manter uma variável por vez.

## Vídeos

### Antes: pulo alto com o pacote original

Trecho animado do vídeo gravado em hardware em 22/12, com o pacote
original: o pulo lança o personagem acima da estátua e dos telhados, a
câmera perde o chão e mostra só o céu roxo antes da queda. O vídeo
completo tem 35 segundos; o trecho incorporado aqui tem 12 segundos.

![Vídeo do pulo alto com o pacote original](media/video-pulo-alto-22dez.svg)

### Resultado final: floresta de Artemis

Trecho animado de 12 segundos do vídeo de 52 segundos gravado depois da
correção: travessia da floresta de arco na mão, caça e corrida pelas
rampas, com o pulo de volta ao normal e a fluidez do pacote mantida.

![Vídeo do resultado final na floresta de Artemis](media/video-resultado-floresta-22dez.svg)

### Resultado final: combate na Ágora

Trecho animado de 12 segundos do vídeo de 82 segundos gravado depois da
correção: combate com vários inimigos entre as colunas da Ágora, troca
de armas e efeitos em cena, sem o impulso em dobro do pacote original.

![Vídeo do resultado final em combate na Ágora](media/video-resultado-agora-22dez.svg)
### Versão final em vídeo (qualidade real)

Os trechos animados acima rodam a poucos quadros por segundo e fazem o
jogo parecer mais lento do que é. Os vídeos abaixo são recortes dos
originais na velocidade e qualidade reais da gravação, mostrando a
versão final rodando lisa:

- [Floresta de Artemis, versão final](media/video-final-floresta-22dez.mp4)
- [Combate na Ágora, versão final](media/video-final-agora-22dez.mp4)
