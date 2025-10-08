import os

ML_CONFIG = {
    'model_params': {
        'gnn': {
            'hidden_dim': 64,
            'num_layers': 3,
            'dropout': 0.2,
            'learning_rate': 0.01,
            'epochs': 100,
            'batch_size': 32
        },
        'label_propagation': {
            'max_iter': 30,
            'tol': 1e-3,
            'alpha': 0.2
        }
    },
    'feature_config': {
        'node_features': [
            'degree_centrality',
            'betweenness_centrality',
            'clustering_coefficient',
            'pagerank',
            'transaction_count',
            'total_amount',
            'avg_amount',
            'time_since_last_transaction'
        ],
        'edge_features': [
            'amount',
            'frequency',
            'time_difference',
            'amount_deviation'
        ]
    },
    'fraud_thresholds': {
        'high_risk': 0.8,
        'medium_risk': 0.5,
        'low_risk': 0.2
    },
    'model_save_path': 'data/models/',
    'feature_save_path': 'data/processed/'
}