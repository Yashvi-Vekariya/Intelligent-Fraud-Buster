import numpy as np
import networkx as nx
from sklearn.semi_supervised import LabelSpreading
from typing import Dict, List
import logging

class FraudLabelPropagation:
    def __init__(self, max_iter: int = 30, tol: float = 1e-3, alpha: float = 0.2, kernel: str = 'knn'):
        """
        Initialize the fraud detection model using label spreading.

        Args:
            max_iter: Maximum iterations for label propagation
            tol: Convergence tolerance
            alpha: Clamping factor for label spreading
            kernel: Kernel type ('knn' or 'rbf')
        """
        self.max_iter = max_iter
        self.tol = tol
        self.alpha = alpha
        self.kernel = kernel
        self.model = LabelSpreading(
            kernel=self.kernel,
            max_iter=self.max_iter,
            tol=self.tol,
            alpha=self.alpha
        )
        self.logger = logging.getLogger(__name__)
    
    def fit_predict(self, graph: nx.Graph, labeled_nodes: Dict[str, int]) -> Dict[str, float]:
        """
        Apply label spreading to detect fraud probabilities.

        Args:
            graph: NetworkX graph
            labeled_nodes: Dictionary of {node_id: label} for known fraud/clean nodes (0/1)

        Returns:
            Dictionary of {node_id: fraud_probability}
        """
        nodes = list(graph.nodes())
        node_to_idx = {node: idx for idx, node in enumerate(nodes)}

        # Adjacency matrix as dense numpy array
        adj_matrix = nx.to_numpy_array(graph, nodelist=nodes)

        # Labels: -1 for unlabeled, 0 for clean, 1 for fraud
        labels = np.full(len(nodes), -1)
        for node, label in labeled_nodes.items():
            if node in node_to_idx:
                labels[node_to_idx[node]] = label

        try:
            predicted_labels = self.model.fit_predict(adj_matrix, labels)

            # Compute fraud probability per node
            results = {}
            if hasattr(self.model, "predict_proba"):
                probs = self.model.predict_proba(adj_matrix)
                for idx, node in enumerate(nodes):
                    results[node] = probs[idx][1]  # probability of fraud
            else:
                for idx, node in enumerate(nodes):
                    results[node] = 1.0 if predicted_labels[idx] == 1 else 0.0

            self.logger.info(f"Label spreading completed for {len(results)} nodes")
            return results

        except Exception as e:
            self.logger.error(f"Label spreading failed: {e}")
            return {node: 0.0 for node in nodes}

    def detect_communities(self, graph: nx.Graph, fraud_scores: Dict[str, float], 
                           threshold: float = 0.7) -> List[List[str]]:
        """
        Detect potential fraud communities based on propagated labels.

        Args:
            graph: NetworkX graph
            fraud_scores: Dictionary of {node_id: fraud_probability}
            threshold: Minimum probability to consider a node high-risk

        Returns:
            List of communities (each community is a list of node IDs)
        """
        try:
            # Select high-risk nodes
            high_risk_nodes = [node for node, score in fraud_scores.items() if score > threshold]
            if not high_risk_nodes:
                return []

            # Subgraph of high-risk nodes
            high_risk_subgraph = graph.subgraph(high_risk_nodes)

            # Connected components as communities
            communities = list(nx.connected_components(high_risk_subgraph))

            # Filter out tiny communities
            fraud_communities = [list(c) for c in communities if len(c) >= 2]
            self.logger.info(f"Detected {len(fraud_communities)} potential fraud communities")
            return fraud_communities

        except Exception as e:
            self.logger.error(f"Community detection failed: {e}")
            return []
