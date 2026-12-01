# Atividade individual 2: Mensageria

Infraestrutura de Software · ADS · CESAR School · 2026.2
Aluno: João Felipe

Fila compatível com o Amazon SQS (ElasticMQ), um produtor e consumidores que geram a guia de transporte de cada requisição do Rota Vital.

## Caminho escolhido

Caminho A: ElasticMQ local em Docker, sem conta em provedor de nuvem. Sistema operacional: Windows (comandos rodados no Git Bash). Python 3.12 + boto3.

## Como rodar

Pré-requisitos: Docker Desktop, AWS CLI v2, Python 3.12.

```bash
pip install -r requirements.txt
```

1. Subir a fila (terminal 1, deixar rodando):

```bash
docker run --rm -p 9324:9324 softwaremill/elasticmq-native
```

2. Criar a fila com visibility timeout de 15 segundos (terminal 2):

```bash
export AWS_ACCESS_KEY_ID=x AWS_SECRET_ACCESS_KEY=x AWS_DEFAULT_REGION=us-east-1
aws sqs create-queue --queue-name guias --attributes VisibilityTimeout=15 \
  --endpoint-url http://localhost:9324
```

3. Um consumidor e depois o produtor:

```bash
python consumidor.py      # terminal 3
python produtor.py        # terminal 4
```

4. Dois consumidores: parar tudo, abrir dois terminais com `python consumidor.py` e rodar `python produtor.py` de novo.

5. Opcional, DLQ (rodar com os consumidores parados):

```bash
python dlq_opcional.py
```

Depois, com a DLQ ligada, subir um consumidor, rodar o produtor e conferir que a mensagem inválida sai da fila `guias` após 3 tentativas e aparece em `guias-dlq`:

```bash
aws sqs receive-message --queue-url http://localhost:9324/000000000000/guias-dlq \
  --endpoint-url http://localhost:9324
```

## Estrutura

- `produtor.py`: publica 20 pedidos válidos e 1 inválido (sem `requisicaoId`).
- `consumidor.py`: recebe, processa e só então apaga a mensagem.
- `dlq_opcional.py`: cria a `guias-dlq` e liga a fila `guias` a ela (maxReceiveCount = 3).
- `evidencias/`: prints dos comandos e das saídas.

## Evidências

- `01-elasticmq-rodando.png`
- `02-create-queue.png`
- `03-visibility-timeout.png`
- `04-um-consumidor-20-guias.png`
- `05-invalida-reaparecendo.png`
- `06-dois-consumidores.png`
- `07-dlq-config.png` (opcional)
- `08-dlq-mensagem.png` (opcional)

## Respostas

> Rascunho. Reescrever com as próprias palavras e preencher o que está entre [colchetes] com o que foi observado nos testes.

**1. Por que o consumidor só apaga a mensagem depois de processar? O que aconteceria se apagasse antes?**

A mensagem só deve sair da fila quando o trabalho foi concluído. Se o consumidor apaga e depois cai ou lança uma exceção no meio do processamento, a mensagem já foi embora e a guia nunca é emitida, sem ninguém perceber. Apagando só depois, uma falha deixa a mensagem na fila: ela volta a ficar visível quando o visibility timeout expira e outro consumidor (ou o mesmo) tenta de novo. É isso que dá a garantia de entrega pelo menos uma vez.

**2. Com dois consumidores, como as mensagens se dividiram? A ordem foi mantida? O que a documentação do SQS diz sobre ordem nas filas padrão?**

[Descrever o que apareceu no teste: quantas guias cada PID processou e se as guias R-001 a R-020 apareceram em ordem.] Os dois consumidores dividem o mesmo trabalho porque cada mensagem é entregue a um consumidor por vez: enquanto está invisível para um, o outro não a recebe. A documentação do SQS diz que a fila padrão faz o melhor esforço para manter a ordem, mas não garante: as mensagens podem chegar em ordem diferente da que foram enviadas. Para ordem garantida seria preciso uma fila FIFO.

**3. A fila padrão garante entrega pelo menos uma vez, e a mesma mensagem pode chegar duas vezes. O que isso exige do consumidor? Como vocês o tornariam idempotente?**

O consumidor precisa tolerar duplicatas: processar a mesma mensagem duas vezes não pode gerar duas guias nem efeitos duplicados. Eu o tornaria idempotente usando o `requisicaoId` como chave de idempotência: antes de emitir a guia, consulto um registro de requisições já processadas (por exemplo, uma tabela com `requisicaoId` único). Se já existe, descarto e apago a mensagem; se não, emito a guia e registro na mesma operação. Como a guia é `G-` + `requisicaoId`, ela já é determinística, então reemitir só sobrescreve a mesma guia.

**4. Expliquem o visibility timeout com o que viram na mensagem inválida. Para que serve uma DLQ?**

Quando um consumidor recebe uma mensagem, ela fica invisível para os outros pelo tempo do visibility timeout (15 s). Se não for apagada nesse prazo, volta a ficar visível. Foi o que aconteceu com a mensagem inválida: o `processar` lançou erro, o `delete_message` não rodou, e ela reapareceu a cada 15 segundos com o `ApproximateReceiveCount` aumentando [colocar os valores vistos, ex.: 1, 2, 3...]. Sem limite, ela ficaria nesse ciclo para sempre. A DLQ resolve isso: depois de `maxReceiveCount` tentativas (aqui, 3), a mensagem é movida para outra fila, onde pode ser inspecionada sem atrapalhar o fluxo principal.

**5. No Rota Vital, qual a diferença entre o hospital chamar a emissão de guia diretamente (síncrono) e passar por uma fila (assíncrono)? O que se ganha e o que se perde?**

No modo síncrono o hospital espera a resposta da emissão: tem a guia na hora, mas se o serviço estiver fora do ar ou lento, o pedido falha ou trava junto. Com a fila, o hospital só publica o pedido e segue. Ganha-se desacoplamento, tolerância a falhas (a mensagem espera e é reprocessada), absorção de picos e escala simples (mais consumidores). Perde-se a resposta imediata (consistência eventual), a ordem garantida na fila padrão e a simplicidade: surgem duplicatas, idempotência, DLQ e monitoramento da fila.

## Uso de IA

- Ferramenta: Claude (Anthropic).
- Finalidade: apoio na configuração do ambiente no Windows (Docker, AWS CLI, ElasticMQ), organização dos passos, script opcional da DLQ e rascunho do README e do roteiro do vídeo.
- Como validei: [preencher com o que foi feito de verdade: executei todos os comandos, conferi as saídas, os prints em `evidencias/` são da minha máquina, reescrevi as respostas com base no que observei e li o código para conseguir explicá-lo].
