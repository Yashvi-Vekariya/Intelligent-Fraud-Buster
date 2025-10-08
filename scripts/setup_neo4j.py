#!/usr/bin/env python3
"""
Setup script for Neo4j database initialization
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.graph_builder.neo4j_connector import Neo4jConnector
from src.utils.logger import setup_logger

def main():
    """Initialize Neo4j database with constraints and indexes"""
    logger = setup_logger('setup_neo4j')
    
    try:
        logger.info("Connecting to Neo4j...")
        connector = Neo4jConnector()
        
        logger.info("Creating constraints...")
        connector.create_constraints()
        
        logger.info("Creating indexes for better performance...")
        indexes = [
            "CREATE INDEX user_risk_score IF NOT EXISTS FOR (u:User) ON (u.risk_score)",
            "CREATE INDEX card_risk_score IF NOT EXISTS FOR (c:Card) ON (c.risk_score)",
            "CREATE INDEX ip_risk_score IF NOT EXISTS FOR (i:IP) ON (i.risk_score)",
            "CREATE INDEX transaction_timestamp IF NOT EXISTS FOR (t:Transaction) ON (t.timestamp)",
            "CREATE INDEX transaction_amount IF NOT EXISTS FOR (t:Transaction) ON (t.amount)",
            "CREATE INDEX transaction_fraud IF NOT EXISTS FOR (t:Transaction) ON (t.is_fraud)"
        ]
        
        for index in indexes:
            try:
                connector.execute_query(index)
                logger.info(f"Created index: {index}")
            except Exception as e:
                logger.warning(f"Index creation failed (might already exist): {e}")
        
        logger.info("Neo4j setup completed successfully!")
        connector.close()
        
    except Exception as e:
        logger.error(f"Neo4j setup failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()