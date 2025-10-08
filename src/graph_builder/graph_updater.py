from typing import Dict, List, Any
import logging
from datetime import datetime
from .neo4j_connector import Neo4jConnector

class GraphUpdater:
    def __init__(self):
        self.connector = Neo4jConnector()
        self.logger = logging.getLogger(__name__)
        self.connector.create_constraints()
    
    def initialize_entities(self, entities: Dict[str, List[Dict]]):
        """Initialize the graph with base entities"""
        self.logger.info("Initializing graph with base entities...")
        
        # Create Users
        for user in entities['users']:
            self.create_or_update_user(user)
        
        # Create Cards
        for card in entities['cards']:
            self.create_or_update_card(card)
        
        # Create Merchants
        for merchant in entities['merchants']:
            self.create_or_update_merchant(merchant)
        
        # Create Addresses
        for address in entities['addresses']:
            self.create_or_update_address(address)
        
        # Create IPs
        for ip in entities['ips']:
            self.create_or_update_ip(ip)
        
        # Create relationships
        self._create_initial_relationships(entities)
        
        self.logger.info("Graph initialization completed")
    
    def create_or_update_user(self, user_data: Dict[str, Any]):
        """Create or update user node"""
        query = """
        MERGE (u:User {user_id: $user_id})
        SET u.age = $age,
            u.registration_date = $registration_date,
            u.risk_score = $risk_score,
            u.updated_at = datetime()
        RETURN u
        """
        self.connector.execute_query(query, user_data)
    
    def create_or_update_card(self, card_data: Dict[str, Any]):
        """Create or update card node and link to user"""
        query = """
        MERGE (c:Card {card_id: $card_id})
        SET c.card_type = $card_type,
            c.issuer = $issuer,
            c.risk_score = $risk_score,
            c.updated_at = datetime()
        
        WITH c
        MATCH (u:User {user_id: $user_id})
        MERGE (u)-[:OWNS_CARD {since: date()}]->(c)
        RETURN c
        """
        self.connector.execute_query(query, card_data)
    
    def create_or_update_merchant(self, merchant_data: Dict[str, Any]):
        """Create or update merchant node"""
        query = """
        MERGE (m:Merchant {merchant_id: $merchant_id})
        SET m.name = $name,
            m.category = $category,
            m.risk_score = $risk_score,
            m.updated_at = datetime()
        RETURN m
        """
        self.connector.execute_query(query, merchant_data)
    
    def create_or_update_address(self, address_data: Dict[str, Any]):
        """Create or update address node and link to user"""
        query = """
        MERGE (a:Address {address_id: $address_id})
        SET a.street = $street,
            a.city = $city,
            a.state = $state,
            a.country = $country,
            a.zip_code = $zip_code,
            a.risk_score = $risk_score,
            a.updated_at = datetime()
        
        WITH a
        MATCH (u:User {user_id: $user_id})
        MERGE (u)-[:LIVES_AT {since: date()}]->(a)
        RETURN a
        """
        self.connector.execute_query(query, address_data)
    
    def create_or_update_ip(self, ip_data: Dict[str, Any]):
        """Create or update IP node"""
        query = """
        MERGE (i:IP {ip_address: $ip_address})
        SET i.country = $country,
            i.risk_score = $risk_score,
            i.updated_at = datetime()
        RETURN i
        """
        self.connector.execute_query(query, ip_data)
    
    def process_transaction(self, transaction: Dict[str, Any]):
        """Process a transaction and update the graph"""
        try:
            # Create transaction node
            self._create_transaction_node(transaction)
            
            # Update risk scores based on fraud patterns
            if transaction.get('is_fraud'):
                self._update_fraud_scores(transaction)
            
            # Create transaction relationships
            self._create_transaction_relationships(transaction)
            
            self.logger.debug(f"Processed transaction: {transaction['transaction_id']}")
            
        except Exception as e:
            self.logger.error(f"Failed to process transaction {transaction.get('transaction_id')}: {e}")
    
    def _create_transaction_node(self, transaction: Dict[str, Any]):
        """Create transaction node"""
        query = """
        CREATE (t:Transaction {
            transaction_id: $transaction_id,
            amount: $amount,
            timestamp: datetime($timestamp),
            status: $status,
            is_fraud: $is_fraud,
            transaction_type: $transaction_type,
            channel: $channel
        })
        RETURN t
        """
        self.connector.execute_query(query, transaction)
    
    def _create_transaction_relationships(self, transaction: Dict[str, Any]):
        """Create relationships between transaction and entities"""
        query = """
        MATCH (t:Transaction {transaction_id: $transaction_id})
        MATCH (u:User {user_id: $user_id})
        MATCH (c:Card {card_id: $card_id})
        MATCH (m:Merchant {merchant_id: $merchant_id})
        MATCH (i:IP {ip_address: $ip_address})
        
        MERGE (u)-[:MADE_TRANSACTION]->(t)
        MERGE (t)-[:USED_CARD]->(c)
        MERGE (t)-[:AT_MERCHANT]->(m)
        MERGE (t)-[:FROM_IP]->(i)
        
        RETURN t
        """
        self.connector.execute_query(query, transaction)
    
    def _update_fraud_scores(self, transaction: Dict[str, Any]):
        """Update risk scores when fraud is detected"""
        queries = [
            # Increase user risk score
            """
            MATCH (u:User {user_id: $user_id})
            SET u.risk_score = CASE 
                WHEN u.risk_score + 0.1 > 1.0 THEN 1.0 
                ELSE u.risk_score + 0.1 
            END
            """,
            # Increase card risk score
            """
            MATCH (c:Card {card_id: $card_id})
            SET c.risk_score = CASE 
                WHEN c.risk_score + 0.15 > 1.0 THEN 1.0 
                ELSE c.risk_score + 0.15 
            END
            """,
            # Increase IP risk score
            """
            MATCH (i:IP {ip_address: $ip_address})
            SET i.risk_score = CASE 
                WHEN i.risk_score + 0.2 > 1.0 THEN 1.0 
                ELSE i.risk_score + 0.2 
            END
            """
        ]
        
        for query in queries:
            self.connector.execute_query(query, transaction)
    
    def _create_initial_relationships(self, entities: Dict[str, List[Dict]]):
        """Create initial relationships between entities"""
        # Create fraud ring connections
        for fraud_ring in entities['fraud_rings']:
            self._create_fraud_ring_connections(fraud_ring)
    
    def _create_fraud_ring_connections(self, fraud_ring: Dict[str, Any]):
        """Create connections between fraud ring members"""
        users = fraud_ring['users']
        shared_ips = fraud_ring['shared_ips']
        
        # Connect users in the same fraud ring
        for i, user1 in enumerate(users):
            for user2 in users[i+1:]:
                query = """
                MATCH (u1:User {user_id: $user1})
                MATCH (u2:User {user_id: $user2})
                MERGE (u1)-[:SIMILAR_TO {
                    similarity_score: 0.8,
                    reason: 'fraud_ring',
                    ring_id: $ring_id
                }]->(u2)
                """
                self.connector.execute_query(query, {
                    'user1': user1,
                    'user2': user2,
                    'ring_id': fraud_ring['ring_id']
                })
        
        # Connect users to shared IPs
        for user_id in users:
            for ip_address in shared_ips:
                query = """
                MATCH (u:User {user_id: $user_id})
                MATCH (i:IP {ip_address: $ip_address})
                MERGE (u)-[:LOGGED_FROM {
                    timestamp: datetime(),
                    frequency: 'high'
                }]->(i)
                """
                self.connector.execute_query(query, {
                    'user_id': user_id,
                    'ip_address': ip_address
                })
    
    def get_graph_statistics(self) -> Dict[str, Any]:
        """Get basic graph statistics"""
        queries = {
            'total_nodes': "MATCH (n) RETURN count(n) as count",
            'total_relationships': "MATCH ()-[r]-() RETURN count(r) as count",
            'users': "MATCH (u:User) RETURN count(u) as count",
            'cards': "MATCH (c:Card) RETURN count(c) as count",
            'transactions': "MATCH (t:Transaction) RETURN count(t) as count",
            'merchants': "MATCH (m:Merchant) RETURN count(m) as count",
            'ips': "MATCH (i:IP) RETURN count(i) as count",
            'fraud_transactions': "MATCH (t:Transaction {is_fraud: true}) RETURN count(t) as count"
        }
        
        stats = {}
        for key, query in queries.items():
            result = self.connector.execute_query(query)
            stats[key] = result[0]['count'] if result else 0
        
        return stats
    
    def find_suspicious_patterns(self) -> List[Dict[str, Any]]:
        """Find suspicious patterns in the graph"""
        patterns = []
        
        # Pattern 1: Multiple transactions from same IP in short time
        query1 = """
        MATCH (t:Transaction)-[:FROM_IP]->(i:IP)
        WHERE t.timestamp > datetime() - duration({hours: 1})
        WITH i, count(t) as transaction_count, collect(t) as transactions
        WHERE transaction_count > 10
        RETURN i.ip_address as ip, transaction_count, 
               [tx in transactions | tx.transaction_id][0..5] as sample_transactions
        """
        
        # Pattern 2: High-risk users with recent activity
        query2 = """
        MATCH (u:User)-[:MADE_TRANSACTION]->(t:Transaction)
        WHERE u.risk_score > 0.7 AND t.timestamp > datetime() - duration({days: 1})
        WITH u, count(t) as recent_transactions, sum(t.amount) as total_amount
        RETURN u.user_id as user, u.risk_score as risk_score, 
               recent_transactions, total_amount
        ORDER BY u.risk_score DESC
        LIMIT 10
        """
        
        # Pattern 3: Cards used from multiple high-risk IPs
        query3 = """
        MATCH (c:Card)<-[:USED_CARD]-(t:Transaction)-[:FROM_IP]->(i:IP)
        WHERE i.risk_score > 0.6
        WITH c, count(DISTINCT i) as unique_ips, collect(DISTINCT i.ip_address) as ips
        WHERE unique_ips > 3
        RETURN c.card_id as card, unique_ips, ips
        """
        
        pattern_queries = [
            ("high_velocity_ip", query1),
            ("high_risk_users", query2),
            ("suspicious_card_usage", query3)
        ]
        
        for pattern_name, query in pattern_queries:
            try:
                results = self.connector.execute_query(query)
                if results:
                    patterns.append({
                        'pattern_type': pattern_name,
                        'matches': results,
                        'count': len(results)
                    })
            except Exception as e:
                self.logger.error(f"Failed to execute pattern query {pattern_name}: {e}")
        
        return patterns
    
    def close(self):
        """Close graph connection"""
        self.connector.close()