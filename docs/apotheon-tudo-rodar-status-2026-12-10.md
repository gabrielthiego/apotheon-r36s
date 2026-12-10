# Apotheon — "faz tudo pro jogo rodar": status parcial (BLOQUEADO por acesso)

Data: 2026-12-10, ~11:42–12:05. Tarefa aprovada pelo Gabriel ("Faz tudo pro jogo rodar").

## BLOQUEADOR — o jogo está aberto na tela do Gabriel e o aparelho está inacessível

- Meu teste de som (passo 1) lançou o Apotheon via SSH com `nohup` (sem `timeout`).
  O jogo abriu no aparelho e ficou parado no menu (sem input por SSH).
- Imediatamente o R36S ficou inacessível: SSH "Connection closed" e Filebrowser 000,
  e continua assim há ~15 min (última tentativa 12:0x).
- Causa provável (padrão observado o dia todo): o launcher para o EmulationStation
  (lote do Bruno) e o **Tailscale morre junto com o ES** — o tailscaled foi aberto
  pelo menu Tools, dentro da sessão do ES. Quando o jogo fecha e o ES volta, o
  Tailscale nem sempre volta sozinho. É por isso que o Gabriel precisa reabrir
  Tools → Tailscale após cada jogo.
- **Para continuar, o Gabriel precisa sair do jogo e reabrir Tools → Tailscale.**
  Depois disso, re-despachar este trabalho.

## O que foi verificado ANTES de perder o acesso (11:42)

- Jogo parado, ES ativo, RAM 212/895 MB, /roms 6,1 GB livres (95%).
- Log confirma: Campaign ENTROU (World Trigger objectives-shown, MapTutorial,
  FIGHT_TIME, sem crash novo; mais recente continua Crash_306 das 11:21).
- Pulse: sink `internal_speaker` IDLE, sem sink-inputs (jogo parado).
- `astcenc.aarch64` v5.3.0 presente; `/roms/ports/unmetal/port_clocks.py` existe;
  não há `hades-texreduce` no aparelho (só no repo local do Bruno).
- Content 1,9 GB (ASTC 4x4) + Content.orig 1,1 GB (DXT); 3.125 .xnb no total.

## 1. Som — NÃO diagnosticado (teste interrompido)

- O teste SSH não chegou a medir sink-inputs com o jogo rodando.
- O que se sabe: no lançamento bem-sucedido o log tem ZERO "mastering voice" /
  "OpenAudioDevice failed" / SDL_INIT_AUDIO; o sink é internal_speaker.
  Gabriel diz que dentro do jogo não há som. Hipóteses (a checar quando voltar
  o acesso): (a) o 2º AudioEngine falha em silêncio no meio do jogo; (b) o sink
  cai para auto_null quando o ES para; (c) volume/mute do sink.
- NÃO foi mudado para dummy/ALSA (proibido pela tarefa e pelo histórico).
- Próximo teste deve usar `timeout` no launcher e, para o SSH sobreviver,
  considerar o arquivo `keepes` (ES fica aberto, Tailscale sobrevive) — mas
  isso muda o cenário de RAM/ALSA e precisa ser levado em conta no diagnóstico.

## 2. ASTC 8x8 — conversor PRONTO, lote NÃO aplicado (falta verificar formato 28)

- Censo nas 2.477 texturas: **todas formato 25 (Astc4x4EXT), 1 único mip**.
  Header .xnb repackado: flags 0x00 (sem LZ4; os originais do depot são 0x81).
  Payload 4x4 = ceil(w/4)*ceil(h/4)*16 (confirmado: 50x50 -> 2704 bytes).
- Conversor escrito (DRAFT, não testado): `hidden_files/astc8_convert.py`.
  Pipeline por .xnb: extrai payload 4x4 -> monta container .astc ->
  `astcenc -dl in.astc out.ktx` -> `astcenc -cl out.ktx out.astc <bloco> -fast`
  -> remonta .xnb com novo formato, novo dataSize e novo file size.
  Sintaxe do astcenc confirmada na documentação ARM (decode sem blocksize).
- Blocos por área (tabela do PortMaster FNA wiki, não 8x8 cego):
  >=1024 -> 8x8; >=512 -> 6x6; >=256 -> 5x5; <256 mantém 4x4.
  Motivo: textura pequena em 8x8 vira mingau (UI/ícone) e o ganho de RAM
  é desprezível — o grosso está nas texturas grandes.
- **PENDENTE antes do lote**: confirmar que o FNA/libFNA3D do port aceita o
  formato 28 (Astc8x8EXT). Evidência circunstancial: wiki diz que o FNA
  custom adiciona Astc4x4/5x5/6x6/8x8EXT (ordem do enum bate com 25=4x4
  observado). Mas o FNA.dll do depot é STOCK (sem nenhuma string "astc") —
  o port usa outro FNA.dll (provavelmente o do Fez). Verificação prevista:
  `strings` no FNA.dll do port + teste de UMA textura 8x8 com o jogo
  (o log mostra "Uploading texture ..., WxH with N bytes" — o N prova que
  carregou). O script tem modo `--test` (1 pequena + 1 grande, em cópia).
- Backup: copiar Content -> Content.4x4 (1,9 GB; cabem nos 6,1 GB livres)
  antes do lote. Content.orig NÃO apagar.

## 3. port_clocks.py — NÃO aplicado, NÃO verificado no aparelho

- Arquivo existe em /roms/ports/unmetal/port_clocks.py. O kit
  (adaptadores-nextos-licoes.md) documenta DDR 666 primeiro, GPU 520,
  CPU até 1512 MHz, guardas térmicas (82 °C CPU 1104; 85 °C GPU 300;
  88 °C DDR 528). Falta ler o arquivo real no aparelho e confirmar que
  a versão é a documentada e reversível (start/guard/restore no trap EXIT).
  Risco térmico real (~80 °C em 30 s de carga).

## 4. malloc_trim / memory guard e áudio como filemap — NÃO aplicados

- Sem evidência de ganho medida ainda (o pico de RAM na carga do village-act1
  nunca foi medido com o jogo rodando — o teste decisivo foi o Gabriel pelo
  menu). O RSS do menu (~565 MB) sugere streaming dos .xwb, não carga total
  (Music 366 MB + Ambient 201 MB) — filemap provavelmente não ajuda.
  Guard/malloc_trim exige helper novo; deixar depois do ASTC 8x8.

## Não foi mexido (conforme a tarefa)

zram, swapfile, Content.orig, GC_FORCE_UNMAP, variáveis CC_*/T2_*/UA_*,
SDL_AUDIODRIVER=dummy, ALSA direto.

## Próximos passos (quando o acesso voltar)

1. Gabriel sai do jogo + reabre Tools → Tailscale.
2. Teste de som com `timeout` (observar sink-inputs e sink durante o jogo).
3. Verificar formato 28 (strings FNA.dll + 1 textura 8x8 de teste).
4. Backup Content.4x4 + lote ASTC 8x8 por área + marcador .astc8_done.
5. Ler port_clocks.py no aparelho; aplicar só se reversível/documentado.
6. Teste SSH ~90 s: jogo abre, ES volta, RAM/swap, sink de áudio.
