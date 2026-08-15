# Histórias de usuário

## US01 - Trocar liderança ativa

Como avaliador, quero selecionar uma liderança disponível para simular sua sessão sem um sistema de login completo.

Critérios:

- somente funcionários com subordinados aparecem no seletor;
- a escolha permanece no mesmo navegador;
- trocar a liderança recarrega equipe e progresso.

## US02 - Ver a hierarquia permitida

Como líder, quero ver diretos e indiretos para escolher quem avaliar.

Critérios:

- a própria pessoa, pares e superiores nunca aparecem;
- diretos e indiretos são identificados;
- busca e filtro não mudam a autorização do servidor.

## US03 - Enviar avaliação semanal

Como líder, quero responder seis critérios de 1 a 4 e revisar a nota ponderada antes de enviar.

Critérios:

- todas as respostas são obrigatórias;
- os pesos totalizam 100%;
- há confirmação explícita sobre imutabilidade;
- somente um envio por líder, avaliado e semana é aceito.

## US04 - Ver respostas existentes

Como líder, quero consultar a avaliação já registrada de um subordinado.

Critérios:

- quando há múltiplos envios no ciclo, aparece o da liderança de maior nível;
- cada resposta, peso, nota e avaliador são exibidos;
- outro líder autorizado ainda pode realizar seu próprio envio.

## US05 - Consultar histórico

Como líder, quero acompanhar a avaliação efetiva de um subordinado por semana.

Critérios:

- ciclos são ordenados do mais recente para o mais antigo;
- cada item abre respostas completas;
- o servidor rejeita acesso por quem não lidera o avaliado.
