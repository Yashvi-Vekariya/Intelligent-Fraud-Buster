import json
import logging
from kafka import KafkaConsumer
from kafka.errors import KafkaError
from typing import Dict, Any, Callable
from config.kafka_config import KAFKA_CONFIG

class FraudTransactionConsumer:
    def __init__(self, callback_function: Callable[[Dict[str, Any]], None] = None):
        self.consumer = None
        self.callback_function = callback_function
        self.logger = logging.getLogger(__name__)
        self.running = False
        self._setup_consumer()
    
    def _setup_consumer(self):
        """Initialize Kafka consumer"""
        try:
            # Use value_deserializer from config; do NOT pass it separately
            self.consumer = KafkaConsumer(
                KAFKA_CONFIG['topic_name'],
                bootstrap_servers=KAFKA_CONFIG['bootstrap_servers'],
                **KAFKA_CONFIG['consumer_config']
            )
            self.logger.info("Kafka consumer initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize Kafka consumer: {e}")
            raise
    
    def set_callback(self, callback_function: Callable[[Dict[str, Any]], None]):
        """Set callback function for processing transactions"""
        self.callback_function = callback_function
    
    def start_consuming(self):
        """Start consuming messages from Kafka in streaming mode"""
        if not self.callback_function:
            raise ValueError("Callback function must be set before starting consumer")
        
        self.running = True
        self.logger.info("Starting to consume transactions...")
        
        try:
            for message in self.consumer:
                if not self.running:
                    break
                try:
                    transaction = message.value
                    if transaction:
                        # If value_deserializer is JSON, parse it
                        if isinstance(transaction, str):
                            transaction = json.loads(transaction)
                        self.callback_function(transaction)
                except Exception as e:
                    self.logger.error(f"Error processing transaction: {e}")
                    continue
                    
        except KafkaError as e:
            self.logger.error(f"Kafka consumer error: {e}")
        except KeyboardInterrupt:
            self.logger.info("Consumer interrupted by user")
        finally:
            self.stop()
    
    def consume_batch(self, max_records: int = 100, timeout_ms: int = 1000) -> list:
        """Consume a batch of messages from Kafka"""
        messages = self.consumer.poll(timeout_ms=timeout_ms, max_records=max_records)
        transactions = []
        
        for topic_partition, records in messages.items():
            for record in records:
                try:
                    transaction = record.value
                    if transaction:
                        # If value_deserializer is JSON, parse it
                        if isinstance(transaction, str):
                            transaction = json.loads(transaction)
                        transactions.append(transaction)
                except Exception as e:
                    self.logger.error(f"Error decoding transaction: {e}")
        
        return transactions
    
    def stop(self):
        """Stop consuming and close consumer"""
        self.running = False
        if self.consumer:
            self.consumer.close()
            self.logger.info("Kafka consumer closed")
