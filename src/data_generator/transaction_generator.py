import json
import random
import time
from datetime import datetime, timedelta
from faker import Faker
import numpy as np
from typing import Dict, List, Any
import uuid

class TransactionGenerator:
    def __init__(self):
        self.fake = Faker()
        self.users = self._generate_users(1000)
        self.cards = self._generate_cards()
        self.merchants = self._generate_merchants(200)
        self.addresses = self._generate_addresses()
        self.ips = self._generate_ips()
        self.fraud_rings = self._create_fraud_rings()
        
    def _generate_users(self, num_users: int) -> List[Dict]:
        """Generate synthetic users"""
        users = []
        for i in range(num_users):
            user = {
                'user_id': f'user_{i}',
                'age': random.randint(18, 80),
                'registration_date': self.fake.date_between(start_date='-2y', end_date='today'),
                'risk_score': random.uniform(0.0, 1.0)
            }
            users.append(user)
        return users
    
    def _generate_cards(self) -> List[Dict]:
        """Generate cards for users"""
        cards = []
        card_types = ['credit', 'debit', 'prepaid']
        issuers = ['visa', 'mastercard', 'amex', 'discover']
        
        for user in self.users:
            # Each user has 1-3 cards
            num_cards = random.randint(1, 3)
            for j in range(num_cards):
                card = {
                    'card_id': f"card_{user['user_id']}_{j}",
                    'user_id': user['user_id'],
                    'card_type': random.choice(card_types),
                    'issuer': random.choice(issuers),
                    'risk_score': random.uniform(0.0, 1.0)
                }
                cards.append(card)
        return cards
    
    def _generate_merchants(self, num_merchants: int) -> List[Dict]:
        """Generate synthetic merchants"""
        merchants = []
        categories = ['grocery', 'gas', 'restaurant', 'retail', 'online', 'entertainment']
        
        for i in range(num_merchants):
            merchant = {
                'merchant_id': f'merchant_{i}',
                'name': self.fake.company(),
                'category': random.choice(categories),
                'risk_score': random.uniform(0.0, 1.0)
            }
            merchants.append(merchant)
        return merchants
    
    def _generate_addresses(self) -> List[Dict]:
        """Generate addresses for users"""
        addresses = []
        for user in self.users:
            address = {
                'address_id': f"addr_{user['user_id']}",
                'user_id': user['user_id'],
                'street': self.fake.street_address(),
                'city': self.fake.city(),
                'state': self.fake.state(),
                'country': self.fake.country(),
                'zip_code': self.fake.zipcode(),
                'risk_score': random.uniform(0.0, 1.0)
            }
            addresses.append(address)
        return addresses
    
    def _generate_ips(self) -> List[Dict]:
        """Generate IP addresses"""
        ips = []
        countries = ['US', 'UK', 'CA', 'DE', 'FR', 'JP', 'AU']
        
        for i in range(500):
            ip = {
                'ip_address': self.fake.ipv4(),
                'country': random.choice(countries),
                'risk_score': random.uniform(0.0, 1.0)
            }
            ips.append(ip)
        return ips
    
    def _create_fraud_rings(self) -> List[Dict]:
        """Create synthetic fraud rings"""
        fraud_rings = []
        
        # Create 5 fraud rings
        for i in range(5):
            ring_size = random.randint(3, 8)
            ring_users = random.sample(self.users, ring_size)
            ring_ips = random.sample(self.ips, random.randint(2, 4))
            
            fraud_ring = {
                'ring_id': f'fraud_ring_{i}',
                'users': [user['user_id'] for user in ring_users],
                'shared_ips': [ip['ip_address'] for ip in ring_ips],
                'activity_period': {
                    'start': datetime.now() - timedelta(days=random.randint(30, 90)),
                    'end': datetime.now() - timedelta(days=random.randint(0, 10))
                }
            }
            fraud_rings.append(fraud_ring)
        
        return fraud_rings
    
    def generate_transaction(self) -> Dict[str, Any]:
        """Generate a single transaction"""
        # Decide if this is a fraudulent transaction
        is_fraud = random.random() < 0.05  # 5% fraud rate
        
        if is_fraud and self.fraud_rings:
            # Generate fraudulent transaction from fraud ring
            fraud_ring = random.choice(self.fraud_rings)
            user_id = random.choice(fraud_ring['users'])
            ip_address = random.choice(fraud_ring['shared_ips'])
            
            # Higher amounts for fraud
            amount = random.uniform(500, 5000)
            
        else:
            # Generate normal transaction
            user = random.choice(self.users)
            user_id = user['user_id']
            ip_address = random.choice(self.ips)['ip_address']
            
            # Normal amounts
            amount = random.lognormal(mean=3, sigma=1)  # Most transactions are small
            amount = min(amount, 2000)  # Cap at $2000
        
        # Select card and merchant
        user_cards = [card for card in self.cards if card['user_id'] == user_id]
        card = random.choice(user_cards)
        merchant = random.choice(self.merchants)
        
        transaction = {
            'transaction_id': str(uuid.uuid4()),
            'user_id': user_id,
            'card_id': card['card_id'],
            'merchant_id': merchant['merchant_id'],
            'ip_address': ip_address,
            'amount': round(amount, 2),
            'timestamp': datetime.now().isoformat(),
            'status': random.choice(['approved', 'declined', 'pending']),
            'is_fraud': is_fraud,
            'transaction_type': random.choice(['purchase', 'withdrawal', 'transfer']),
            'channel': random.choice(['online', 'atm', 'pos', 'mobile'])
        }
        
        return transaction
    
    def generate_batch(self, batch_size: int = 10) -> List[Dict[str, Any]]:
        """Generate a batch of transactions"""
        return [self.generate_transaction() for _ in range(batch_size)]
    
    def simulate_real_time_stream(self, interval: float = 1.0):
        """Generate transactions in real-time"""
        while True:
            transaction = self.generate_transaction()
            yield transaction
            time.sleep(interval)
    
    def get_entities(self) -> Dict[str, List[Dict]]:
        """Get all generated entities for graph initialization"""
        return {
            'users': self.users,
            'cards': self.cards,
            'merchants': self.merchants,
            'addresses': self.addresses,
            'ips': self.ips,
            'fraud_rings': self.fraud_rings
        }
