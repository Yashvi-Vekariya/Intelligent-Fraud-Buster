import os

KAFKA_CONFIG = {
    'bootstrap_servers': os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092'),
    'topic_name': 'fraud_transactions',
    'producer_config': {
        'acks': 'all',
        'retries': 3,
        'batch_size': 16384,
        'linger_ms': 1,
        'buffer_memory': 33554432,
    },
    'consumer_config': {
        'group_id': 'fraud_detection_group',
        'auto_offset_reset': 'latest',
        'enable_auto_commit': True,
        'auto_commit_interval_ms': 1000,
        'session_timeout_ms': 30000,
        'value_deserializer': lambda x: x.decode('utf-8') if x else None
    }
}