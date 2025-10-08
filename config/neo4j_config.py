import os

NEO4J_CONFIG = {
    'uri': os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
    'username': os.getenv('NEO4J_USERNAME', 'neo4j'),
    'password': os.getenv('NEO4J_PASSWORD', 'password'),
    'database': os.getenv('NEO4J_DATABASE', 'fraud_detection'),
    'max_connection_lifetime': 30 * 60,  # 30 minutes
    'max_connection_pool_size': 50,
    'connection_acquisition_timeout': 2 * 60,  # 2 minutes
}

# Graph schema configuration
GRAPH_SCHEMA = {
    'node_types': {
        'User': ['user_id', 'age', 'registration_date', 'risk_score'],
        'Card': ['card_id', 'card_type', 'issuer', 'risk_score'],
        'IP': ['ip_address', 'country', 'risk_score'],
        'Address': ['address_id', 'city', 'country', 'risk_score'],
        'Merchant': ['merchant_id', 'category', 'risk_score']
    },
    'relationship_types': {
        'TRANSACTION': ['amount', 'timestamp', 'status'],
        'OWNS_CARD': ['since'],
        'LIVES_AT': ['since'],
        'LOGGED_FROM': ['timestamp'],
        'SIMILAR_TO': ['similarity_score']
    }
}