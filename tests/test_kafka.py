import unittest
import json
import time
from unittest.mock import patch, MagicMock
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.kafka_pipeline.producer import FraudTransactionProducer
from src.kafka_pipeline.consumer import FraudTransactionConsumer
from src.data_generator.transaction_generator import TransactionGenerator

class TestKafkaPipeline(unittest.TestCase):
    
    def setUp(self):
        self.transaction_generator = TransactionGenerator()
    
    @patch('src.kafka_pipeline.producer.KafkaProducer')
    def test_producer_initialization(self, mock_kafka_producer):
        """Test producer initialization"""
        mock_producer_instance = MagicMock()
        mock_kafka_producer.return_value = mock_producer_instance
        
        producer = FraudTransactionProducer()
        
        self.assertIsNotNone(producer.producer)
        mock_kafka_producer.assert_called_once()
    
    @patch('src.kafka_pipeline.producer.KafkaProducer')
    def test_send_transaction(self, mock_kafka_producer):
        """Test sending a transaction"""
        mock_producer_instance = MagicMock()
        mock_kafka_producer.return_value = mock_producer_instance
        
        # Mock successful send
        mock_future = MagicMock()
        mock_future.get.return_value = MagicMock(partition=0, offset=123)
        mock_producer_instance.send.return_value = mock_future
        
        producer = FraudTransactionProducer()
        transaction = self.transaction_generator.generate_transaction()
        
        result = producer.send_transaction(transaction)
        
        self.assertTrue(result)
        mock_producer_instance.send.assert_called_once()
    
    @patch('src.kafka_pipeline.consumer.KafkaConsumer')
    def test_consumer_initialization(self, mock_kafka_consumer):
        """Test consumer initialization"""
        mock_consumer_instance = MagicMock()
        mock_kafka_consumer.return_value = mock_consumer_instance
        
        def dummy_callback(transaction):
            pass
        
        consumer = FraudTransactionConsumer(dummy_callback)
        
        self.assertIsNotNone(consumer.consumer)
        self.assertEqual(consumer.callback_function, dummy_callback)
    
    def test_transaction_validation(self):
        """Test transaction data validation"""
        from src.utils.helpers import validate_transaction
        
        # Valid transaction
        valid_transaction = self.transaction_generator.generate_transaction()
        self.assertTrue(validate_transaction(valid_transaction))
        
        # Invalid transaction (missing field)
        invalid_transaction = valid_transaction.copy()
        del invalid_transaction['user_id']
        self.assertFalse(validate_transaction(invalid_transaction))
        
        # Invalid transaction (negative amount)
        invalid_amount = valid_transaction.copy()
        invalid_amount['amount'] = -100
        self.assertFalse(validate_transaction(invalid_amount))