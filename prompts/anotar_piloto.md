Realize a anotação dos 20 exemplos do piloto deste projeto, seguindo a etapa 4 de docs/pipeline.md.

Antes de começar:
- Leia docs/pipeline.md, docs/manual_anotacao.md e README.md.
- Examine scripts/preparar_piloto.py e os arquivos em data/anotacoes/piloto/ para entender a estrutura.
- Preserve o sorteio existente. Não execute novamente o preparador nem altere as partições.

Preencha data/anotacoes/piloto/anotacoes.jsonl conforme o manual:
1. Leia o título e a definição integral, nessa ordem, preservando os parágrafos.
2. Verifique problemas de extração. Se houver conteúdo ausente, cortado ou misturado, registre a ocorrência em duvidas e mantenha o exemplo pendente, sem inventar ou buscar conteúdo para completar a entrada.
3. Avalie separadamente:
   - termo_tecnico_sem_explicacao;
   - sigla_sem_apresentacao_previa;
   - inversao_ordem_direta.
4. Use 1 para presença e 0 para ausência, respeitando todas as regras e exclusões do manual. Não use heurísticas superficiais, como considerar toda palavra formal técnica ou toda voz passiva uma inversão.
5. Para cada rótulo positivo, registre pelo menos uma evidência literal da entrada e uma justificativa. Para inversão, identifique os elementos sintáticos e acrescente ordem_direta, preservando o sentido e a voz verbal.
6. Para rótulos negativos, mantenha a lista de evidências vazia.
7. Registre dúvidas mesmo quando outra ocorrência já permitir decidir o rótulo. Se uma dúvida impedir a decisão, mantenha null nesse critério e use status pendente_revisao. Não transforme incerteza em 0.
8. Identifique o anotador como agente_ia e mantenha versao_manual como 0.1. Use status concluida quando os três critérios estiverem decididos e não houver impedimento de extração.

O contexto de avaliação é exclusivamente o título e a definição. Não use órgão, URL, outras seções ou páginas externas para fornecer explicações ausentes na entrada. Consultas linguísticas ou terminológicas só podem apoiar a resolução de dúvidas; se realizadas, documente a fonte e a decisão.

Não invente tempos. Preencha tempo_segundos somente se conseguir medir o tempo de processamento de cada exemplo; caso contrário, mantenha null. Deixe explícito que tempos de um agente não estimam esforço humano de anotação.

Preserve IDs, textos e arquivos de origem. Não revise silenciosamente as regras do manual, não congele o protocolo e não realize seleção de treinamento ou treinamento de modelos.

Ao terminar:
- Verifique que o arquivo continua sendo JSONL válido, com exatamente os mesmos 20 exemplos e textos.
- Confira os valores dos rótulos, a consistência dos status e as evidências obrigatórias.
- Crie docs/relatorio_piloto.md com as contagens de positivos, negativos e pendentes por critério; problemas de extração; dúvidas e decisões; e sugestões concretas de revisão do manual.
- Explique que a anotação foi realizada por IA, não constitui validação por anotadores humanos e não permite medir concordância humana nem estimar o orçamento humano. Exemplos concluídos ainda devem ser revisados por uma pessoa antes de tratar o protocolo como validado.
- No relatório, diferencie ausência observada de positivos nesta amostra de ausência do fenômeno no corpus.

Na resposta final, informe os arquivos alterados, as verificações realizadas e os casos que precisam de revisão humana.