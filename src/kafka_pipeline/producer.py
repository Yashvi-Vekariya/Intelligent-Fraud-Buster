import json
import time
from kafka import KafkaProducer
from kafka.errors import KafkaError
from typing import Dict, Any
import logging
from ..data_generator.transaction_generator import TransactionGenerator
from config.kafka_config import KAFKA_CONFIG
import six
import sys
if sys.version_info >= (3, 12, 0):
    sys.modules['kafka.vendor.six.moves'] = six.moves

class FraudTransactionProducer:
    def __init__(self):
        self.producer = None
        self.transaction_generator = TransactionGenerator()
        self.logger = logging.getLogger(__name__)
        self._setup_producer()
    
    def _setup_producer(self):
        """Initialize Kafka producer"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=KAFKA_CONFIG['bootstrap_servers'],
                value_serializer=lambda x: json.dumps(x).encode('utf-8'),
                **KAFKA_CONFIG['producer_config']
            )
            self.logger.info("Kafka producer initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize Kafka producer: {e}")
            raise
    
    def send_transaction(self, transaction: Dict[str, Any]) -> bool:
        """Send a single transaction to Kafka"""
        try:
            future = self.producer.send(
                KAFKA_CONFIG['topic_name'], 
                value=transaction
            )
            
            # Wait for the message to be sent
            record_metadata = future.get(timeout=10)
            
            self.logger.debug(f"Transaction sent to partition {record_metadata.partition} "
                            f"at offset {record_metadata.offset}")
            return True
            
        except KafkaError as e:
            self.logger.error(f"Failed to send transaction: {e}")
            return False
    
    def start_streaming(self, interval: float = 1.0, max_transactions: int = None):
        """Start streaming transactions"""
        self.logger.info(f"Starting transaction stream with {interval}s interval")
        
        count = 0
        try:
            for transaction in self.transaction_generator.simulate_real_time_stream(interval):
                if max_transactions and count >= max_transactions:
                    break
                
                if self.send_transaction(transaction):
                    count += 1
                    if count % 100 == 0:
                        self.logger.info(f"Sent {count} transactions")
                else:
                    self.logger.warning("Failed to send transaction, continuing...")
                
        except KeyboardInterrupt:
            self.logger.info("Streaming interrupted by user")
        except Exception as e:
            self.logger.error(f"Error in streaming: {e}")
        finally:
            self.close()
    
    def send_batch(self, transactions: list) -> int:
        """Send batch of transactions"""
        sent_count = 0
        for transaction in transactions:
            if self.send_transaction(transaction):
                sent_count += 1
        return sent_count
    
    def close(self):
        """Close producer connection"""
        if self.producer:
            self.producer.flush()
            self.producer.close()
            self.logger.info("Kafka producer closed")