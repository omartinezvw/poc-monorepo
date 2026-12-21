import json
import os

from kafka import KafkaAdminClient, KafkaProducer
from kafka.admin import NewTopic

BROKER = os.getenv("KAFKA_BOOTSTRAP", "127.0.0.1:9092")
EVENTS = {
    "author": {"id": "101", "name": "Mira Quill"},
    "book": {"id": "201", "title": "The Moon Archive", "author_id": "101"},
    "book-metadata": {"book_id": "201", "pages": "120", "price": "9.50"},
}


def publish(events):
    admin = KafkaAdminClient(bootstrap_servers=BROKER, api_version_auto_timeout_ms=30000)
    missing = events.keys() - set(admin.list_topics())
    if missing:
        admin.create_topics([NewTopic(name, 1, 1) for name in missing])
    admin.close()
    producer = KafkaProducer(bootstrap_servers=BROKER, acks="all")
    try:
        for topic, event in events.items():
            producer.send(topic, json.dumps(event).encode()).get(timeout=30)
            print("Published", topic)
    finally:
        producer.close()


if __name__ == "__main__":
    publish(EVENTS)
