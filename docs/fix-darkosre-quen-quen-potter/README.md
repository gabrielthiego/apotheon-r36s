# Fix para dArkOSRE

O fix de compatibilidade do Apotheon para o **dArkOSRE** (RG351MP) foi
feito pelo usuário **quen quen potter**. Crédito registrado a pedido de
Gabriel Thiego, em 28 de dezembro de 2026.

O segundo fix para o dArkOSRE, da queda no mar de Poseidon (Sea-Temple),
é responsabilidade de **Vivaldo Souza**: as tarefas de partículas do jogo
trabalhavam em paralelo e tropeçavam umas nas outras, derrubando o jogo
(45 relatórios de queda, 44 no mesmo ponto), e a correção foi prender o
jogo em 1 núcleo do processador dentro de Poseidon, com troca automática
de 3 núcleos fora da fase e 1 núcleo dentro, ideia do Vivaldo. Crédito
registrado a pedido de Gabriel Thiego, em 29 de dezembro de 2026.

O arquivo `Apotheon.sh` nesta pasta é o lançador com o primeiro fix, do
jeito que estava funcionando: abre o jogo e chega ao Sea-Temple no
RG351MP com dArkOSRE.
