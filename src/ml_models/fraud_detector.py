import numpy as np
import networkx as nx
import torch
from typing import Dict, List, Tuple, Any
import logging
from datetime import datetime
from ..graph_builder.neo4j_connector import Neo4jConnector
from .gnn_model import FraudGNN, GNNTrainer
from .label_propagation import FraudLabelPropagation
from config.ml_config import ML_CONFIG

class FraudDetector:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.neo4j_connector = Neo4jConnector()
        self.gnn_model = None
        self.gnn_trainer = None
        self.label_propagator = FraudLabelPropagation(**ML_CONFIG['model_params']['label_propagation'])
        self.feature_extractor = GraphFeatureExtractor()
        
    def setup_gnn_model(self, num_features: int):
        """Initialize GNN model"""
        self.gnn_model = FraudGNN(
            num_features=num_features,
            **ML_CONFIG['model_params']['gnn']
        )
        self.gnn_trainer = GNNTrainer(self.gnn_model)
        self.gnn_trainer.setup_optimizer(
            lr=ML_CONFIG['model_params']['gnn']['learning_rate']
        )
    
    def extract_graph_from_neo4j(self) -> nx.Graph:
        """Extract graph from Neo4j for analysis"""
        query = """
        MATCH (n)-[r]->(m)
        RETURN n, r, m
        """
        
        try:
            results = self.neo4j_connector.execute_query(query)
            
            # Create NetworkX graph
            G = nx.Graph()
            
            for record in results:
                source = record['n']
                target = record['m']
                relationship = record['r']
                
                # Add nodes with properties
                source_id = self._get_node_id(source)
                target_id = self._get_node_id(target)
                
                G.add_node(source_id, **dict(source))
                G.add_node(target_id, **dict(target))
                
                # Add edge with relationship properties
                G.add_edge(source_id, target_id, **dict(relationship))
            
            self.logger.info(f"Extracted graph with {G.number_of_nodes()} nodes and {G.number_of_edges()} edges")
            return G
            
        except Exception as e:
            self.logger.error(f"Failed to extract graph from Neo4j: {e}")
            return nx.Graph()
    
    def _get_node_id(self, node) -> str:
        """Extract node ID from Neo4j node"""
        labels = list(node.labels)
        if 'User' in labels:
            return node.get('user_id', str(node.id))
        elif 'Card' in labels:
            return node.get('card_id', str(node.id))
        elif 'IP' in labels:
            return node.get('ip_address', str(node.id))
        elif 'Address' in labels:
            return node.get('address_id', str(node.id))
        elif 'Merchant' in labels:
            return node.get('merchant_id', str(node.id))
        else:
            return str(node.id)
    
    def detect_fraud_communities(self, min_community_size: int = 3) -> List[Dict[str, Any]]:
        """Detect fraud communities using label propagation"""
        try:
            # Extract graph from Neo4j
            graph = self.extract_graph_from_neo4j()
            
            if graph.number_of_nodes() == 0:
                self.logger.warning("Empty graph extracted")
                return []
            
            # Get known fraud cases as labeled nodes
            labeled_nodes = self._get_labeled_nodes()
            
            # Apply label propagation
            fraud_scores = self.label_propagator.fit_predict(graph, labeled_nodes)
            
            # Detect communities
            communities = self.label_propagator.detect_communities(
                graph, fraud_scores, 
                threshold=ML_CONFIG['fraud_thresholds']['medium_risk']
            )
            
            # Score communities
            community_scores = []
            for i, community in enumerate(communities):
                if len(community) >= min_community_size:
                    avg_score = np.mean([fraud_scores.get(node, 0.0) for node in community])
                    max_score = max([fraud_scores.get(node, 0.0) for node in community])
                    
                    community_info = {
                        'community_id': f'community_{i}',
                        'members': community,
                        'size': len(community),
                        'avg_fraud_score': avg_score,
                        'max_fraud_score': max_score,
                        'risk_level': self._get_risk_level(avg_score),
                        'detected_at': datetime.now().isoformat()
                    }
                    community_scores.append(community_info)
            
            # Sort by average fraud score
            community_scores.sort(key=lambda x: x['avg_fraud_score'], reverse=True)
            
            self.logger.info(f"Detected {len(community_scores)} fraud communities")
            return community_scores
            
        except Exception as e:
            self.logger.error(f"Fraud community detection failed: {e}")
            return []
    
    def _get_labeled_nodes(self) -> Dict[str, int]:
        """Get known fraud/clean labels from Neo4j"""
        query = """
        MATCH (u:User)-[:MADE_TRANSACTION]->(t:Transaction)
        WHERE t.is_fraud IS NOT NULL
        WITH u, count(CASE WHEN t.is_fraud = true THEN 1 END) as fraud_count,
             count(t) as total_count
        WHERE total_count >= 5  // Only consider users with enough transactions
        RETURN u.user_id as user_id,
               CASE 
                   WHEN fraud_count > total_count * 0.5 THEN 1  // Fraud
                   WHEN fraud_count = 0 THEN 0  // Clean
                   ELSE -1  // Uncertain
               END as label
        """
        
        try:
            results = self.neo4j_connector.execute_query(query)
            labeled_nodes = {}
            
            for record in results:
                if record['label'] != -1:  # Only include certain labels
                    labeled_nodes[record['user_id']] = record['label']
            
            self.logger.info(f"Found {len(labeled_nodes)} labeled nodes")
            return labeled_nodes
            
        except Exception as e:
            self.logger.error(f"Failed to get labeled nodes: {e}")
            return {}
    
    def _get_risk_level(self, score: float) -> str:
        """Convert fraud score to risk level"""
        thresholds = ML_CONFIG['fraud_thresholds']
        
        if score >= thresholds['high_risk']:
            return 'HIGH'
        elif score >= thresholds['medium_risk']:
            return 'MEDIUM'
        elif score >= thresholds['low_risk']:
            return 'LOW'
        else:
            return 'MINIMAL'
    
    def analyze_node_importance(self, graph: nx.Graph) -> Dict[str, Dict[str, float]]:
        """Analyze node importance using various centrality measures"""
        importance_scores = {}
        
        try:
            # Calculate various centrality measures
            degree_centrality = nx.degree_centrality(graph)
            betweenness_centrality = nx.betweenness_centrality(graph, k=min(100, graph.number_of_nodes()))
            eigenvector_centrality = nx.eigenvector_centrality(graph, max_iter=1000)
            pagerank = nx.pagerank(graph)
            
            for node in graph.nodes():
                importance_scores[node] = {
                    'degree_centrality': degree_centrality.get(node, 0.0),
                    'betweenness_centrality': betweenness_centrality.get(node, 0.0),
                    'eigenvector_centrality': eigenvector_centrality.get(node, 0.0),
                    'pagerank': pagerank.get(node, 0.0)
                }
            
            return importance_scores
            
        except Exception as e:
            self.logger.error(f"Node importance analysis failed: {e}")
            return {}
    
    def close(self):
        """Close connections"""
        self.neo4j_connector.close()

class GraphFeatureExtractor:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def extract_node_features(self, graph: nx.Graph) -> Dict[str, np.ndarray]:
        """Extract features for each node"""
        features = {}
        
        # Calculate centrality measures
        degree_centrality = nx.degree_centrality(graph)
        betweenness_centrality = nx.betweenness_centrality(graph, k=min(100, graph.number_of_nodes()))
        clustering = nx.clustering(graph)
        
        for node in graph.nodes():
            node_features = [
                degree_centrality.get(node, 0.0),
                betweenness_centrality.get(node, 0.0),
                clustering.get(node, 0.0),
                graph.degree(node),  # Raw degree
                len(list(nx.common_neighbors(graph, node, node))),  # Self-connections
            ]
            
            features[node] = np.array(node_features)
        
        return features