"""Opcional: cria a fila de mensagens mortas (guias-dlq) e liga a fila 'guias' a ela.
Depois de 3 recebimentos sem delete, a mensagem invalida sai de 'guias' e vai para 'guias-dlq'.
Rode UMA vez, com o ElasticMQ no ar. Pare os consumidores antes."""
import json, boto3

sqs = boto3.client(
    "sqs", endpoint_url="http://localhost:9324", region_name="us-east-1",
    aws_access_key_id="x", aws_secret_access_key="x")

dlq_url = sqs.create_queue(QueueName="guias-dlq")["QueueUrl"]
dlq_arn = sqs.get_queue_attributes(
    QueueUrl=dlq_url, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]

url = sqs.get_queue_url(QueueName="guias")["QueueUrl"]
sqs.purge_queue(QueueUrl=url)  # limpa mensagens antigas para o teste ficar limpo
sqs.set_queue_attributes(
    QueueUrl=url,
    Attributes={"RedrivePolicy": json.dumps(
        {"deadLetterTargetArn": dlq_arn, "maxReceiveCount": "3"})})

print("DLQ:", dlq_url, dlq_arn)
print("RedrivePolicy:", sqs.get_queue_attributes(
    QueueUrl=url, AttributeNames=["RedrivePolicy"])["Attributes"])
