import unittest
import torch
import networkx as nx
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ml_models.gnn_model import FraudGNN, GNNTrainer
from src.ml_models.label_propagation import FraudLabelPropagation
from src.ml_models.fraud_detector import GraphFeatureExtractor

class TestMLModels(unittest.TestCase):
    
    def setUp(self):
        self.num_features = 8
        self.num_nodes = 100
        self.hidden_dim = 32
    
    def test_gnn_model_initialization(self):
        """Test GNN model initialization"""
        model = FraudGNN(
            num_features=self.num_features,
            hidden_dim=self.hidden_dim,
            num_layers=2
        )
        
        self.assertEqual(len(model.convs), 2)
        self.assertIsNotNone(model.classifier)
    
    def test_gnn_forward_pass(self):
        """Test GNN forward pass"""
        model = FraudGNN(
            num_features=self.num_features,
            hidden_dim=self.hidden_dim,
            num_layers=2
        )
        
        # Create sample data
        x = torch.randn(self.num_nodes, self.num_features)
        edge_index = torch.randint(0, self.num_nodes, (2, 200))
        
        # Forward pass
        output, embeddings = model(x, edge_index)
        
        self.assertEqual(output.shape, (self.num_nodes, 2))  # 2 classes
        self.assertEqual(embeddings.shape, (self.num_nodes, self.hidden_dim))
    
    def test_gnn_trainer(self):
        """Test GNN trainer setup"""
        model = FraudGNN(
            num_features=self.num_features,
            hidden_dim=self.hidden_dim
        )
        trainer = GNNTrainer(model)
        trainer.setup_optimizer(lr=0.01)
        
        self.assertIsNotNone(trainer.optimizer)
        self.assertIsNotNone(trainer.criterion)
    
    def test_label_propagation(self):
        """Test label propagation algorithm"""
        # Create sample graph
        G = nx.erdos_renyi_graph(50, 0.1)
        
        # Add some labeled nodes
        labeled_nodes = {
            '0': 1,  # fraud
            '1': 1,  # fraud
            '10': 0,  # clean
            '11': 0   # clean
        }
        
        # Convert node names to strings (as they would be in practice)
        G = nx.relabel_nodes(G, {i: str(i) for i in G.nodes()})
        
        lp = FraudLabelPropagation()
        results = lp.fit_predict(G, labeled_nodes)
        
        self.assertEqual(len(results), len(G.nodes()))
        self.assertTrue(all(0 <= score <= 1 for score in results.values()))
    
    def test_community_detection(self):
        """Test fraud community detection"""
        # Create a graph with clear communities
        G = nx.Graph()
        
        # Add two connected components
        # Community 1 (high fraud scores)
        G.add_edges_from([('u1', 'u2'), ('u2', 'u3'), ('u3', 'u1')])
        
        # Community 2 (low fraud scores)  
        G.add_edges_from([('u4', 'u5'), ('u5', 'u6'), ('u6', 'u4')])
        
        fraud_scores = {
            'u1': 0.8, 'u2': 0.9, 'u3': 0.85,  # High risk community
            'u4': 0.2, 'u5': 0.1, 'u6': 0.15   # Low risk community
        }
        
        lp = FraudLabelPropagation()
        communities = lp.detect_communities(G, fraud_scores, threshold=0.7)
        
        self.assertEqual(len(communities), 1)  # Only high-risk community detected
        self.assertEqual(len(communities[0]), 3)  # 3 members in fraud community
    
    def test_feature_extraction(self):
        """Test graph feature extraction"""
        # Create sample graph
        G = nx.erdos_renyi_graph(20, 0.2)
        G = nx.relabel_nodes(G, {i: f'node_{i}' for i in G.nodes()})
        
        extractor = GraphFeatureExtractor()
        features = extractor.extract_node_features(G)
        
        self.assertEqual(len(features), len(G.nodes()))
        
        # Check feature dimensions
        for node, feature_vector in features.items():
            self.assertEqual(len(feature_vector), 5)  # 5 features per node
            self.assertTrue(all(isinstance(f, (int, float)) for f in feature_vector))