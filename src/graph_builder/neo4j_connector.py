from neo4j import GraphDatabase
import logging
from typing import Dict, List, Any
from config.neo4j_config import NEO4J_CONFIG, GRAPH_SCHEMA

class Neo4jConnector:
    def __init__(self):
        self.driver = None
        self.logger = logging.getLogger(__name__)
        self.connect()
    
    def connect(self):
        """Establish connection to Neo4j"""
        try:
            self.driver = GraphDatabase.driver(
                NEO4J_CONFIG['uri'],
                auth=(NEO4J_CONFIG['username'], NEO4J_CONFIG['password']),
                max_connection_lifetime=NEO4J_CONFIG['max_connection_lifetime'],
                max_connection_pool_size=NEO4J_CONFIG['max_connection_pool_size'],
                connection_acquisition_timeout=NEO4J_CONFIG['connection_acquisition_timeout']
            )
            
            # Test connection
            with self.driver.session() as session:
                session.run("RETURN 1")
            
            self.logger.info("Connected to Neo4j successfully")
        except Exception as e:
            self.logger.error(f"Failed to connect to Neo4j: {e}")
            raise
    
    def close(self):
        """Close Neo4j connection"""
        if self.driver:
            self.driver.close()
            self.logger.info("Neo4j connection closed")
    
    def execute_query(self, query: str, parameters: Dict = None):
        """Execute a Cypher query"""
        with self.driver.session() as session:
            try:
                result = session.run(query, parameters or {})
                return result.data()
            except Exception as e:
                self.logger.error(f"Query execution failed: {e}")
                raise
    
    def create_constraints(self):
        """Create unique constraints for the graph"""
        constraints = [
            "CREATE CONSTRAINT user_id_unique IF NOT EXISTS FOR (u:User) REQUIRE u.user_id IS UNIQUE",
            "CREATE CONSTRAINT card_id_unique IF NOT EXISTS FOR (c:Card) REQUIRE c.card_id IS UNIQUE",
            "CREATE CONSTRAINT ip_unique IF NOT EXISTS FOR (i:IP) REQUIRE i.ip_address IS UNIQUE",
            "CREATE CONSTRAINT address_id_unique IF NOT EXISTS FOR (a:Address) REQUIRE a.address_id IS UNIQUE",
            "CREATE CONSTRAINT merchant_id_unique IF NOT EXISTS FOR (m:Merchant) REQUIRE m.merchant_id IS UNIQUE",
            "CREATE CONSTRAINT transaction_id_unique IF NOT EXISTS FOR (t:Transaction) REQUIRE t.transaction_id IS UNIQUE"
        ]
        
        for constraint in constraints:
            try:
                self.execute_query(constraint)
                self.logger.debug(f"Created constraint: {constraint}")
            except Exception as e:
                self.logger.warning(f"Constraint creation failed (might already exist): {e}")