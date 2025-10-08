import unittest
from unittest.mock import patch, MagicMock
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.graph_builder.neo4j_connector import Neo4jConnector
from src.graph_builder.graph_updater import GraphUpdater
from src.data_generator.transaction_generator import TransactionGenerator

class TestGraphBuilder(unittest.TestCase):
    
    def setUp(self):
        self.transaction_generator = TransactionGenerator()
    
    @patch('src.graph_builder.neo4j_connector.GraphDatabase.driver')
    def test_neo4j_connection(self, mock_driver):
        """Test Neo4j connection"""
        mock_driver_instance = MagicMock()
        mock_session = MagicMock()
        mock_driver_instance.session.return_value.__enter__.return_value = mock_session
        mock_driver.return_value = mock_driver_instance
        
        connector = Neo4jConnector()
        
        self.assertIsNotNone(connector.driver)
        mock_driver.assert_called_once()
    
    @patch('src.graph_builder.neo4j_connector.GraphDatabase.driver')
    def test_query_execution(self, mock_driver):
        """Test query execution"""
        mock_driver_instance = MagicMock()
        mock_session = MagicMock()
        mock_result = MagicMock()
        mock_result.data.return_value = [{'count': 5}]
        
        mock_session.run.return_value = mock_result
        mock_driver_instance.session.return_value.__enter__.return_value = mock_session
        mock_driver.return_value = mock_driver_instance
        
        connector = Neo4jConnector()
        result = connector.execute_query("MATCH (n) RETURN count(n) as count")
        
        self.assertEqual(result, [{'count': 5}])
        mock_session.run.assert_called_once()
    
    @patch('src.graph_builder.neo4j_connector.GraphDatabase.driver')
    def test_transaction_processing(self, mock_driver):
        """Test transaction processing in graph"""
        mock_driver_instance = MagicMock()
        mock_session = MagicMock()
        mock_driver_instance.session.return_value.__enter__.return_value = mock_session
        mock_driver.return_value = mock_driver_instance
        
        graph_updater = GraphUpdater()
        transaction = self.transaction_generator.generate_transaction()
        
        # This should not raise an exception
        graph_updater.process_transaction(transaction)
        
        # Verify that queries were executed
        self.assertTrue(mock_session.run.called)