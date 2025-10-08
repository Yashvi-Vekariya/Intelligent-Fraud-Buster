import json
import os
from typing import Dict, Any, List
import pandas as pd
from datetime import datetime

def load_config(config_path: str) -> Dict[str, Any]:
    """Load configuration from JSON file"""
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        raise Exception(f"Failed to load config from {config_path}: {e}")

def save_results(results: Any, filename: str, output_dir: str = 'data/processed'):
    """Save results to file"""
    os.makedirs(output_dir, exist_ok=True)
    
    filepath = os.path.join(output_dir, filename)
    
    if isinstance(results, (dict, list)):
        with open(filepath, 'w') as f:
            json.dump(results, f, indent=2, default=str)
    elif isinstance(results, pd.DataFrame):
        results.to_csv(filepath, index=False)
    else:
        with open(filepath, 'w') as f:
            f.write(str(results))
    
    return filepath

def validate_transaction(transaction: Dict[str, Any]) -> bool:
    """Validate transaction data structure"""
    required_fields = [
        'transaction_id', 'user_id', 'card_id', 'merchant_id', 
        'ip_address', 'amount', 'timestamp'
    ]
    
    for field in required_fields:
        if field not in transaction:
            return False
        if transaction[field] is None or transaction[field] == '':
            return False
    
    # Validate amount is positive
    if transaction['amount'] <= 0:
        return False
    
    return True

def calculate_risk_score(features: Dict[str, float]) -> float:
    """Calculate simple risk score based on features"""
    weights = {
        'amount_deviation': 0.3,
        'velocity': 0.25,
        'ip_risk': 0.2,
        'time_risk': 0.15,
        'merchant_risk': 0.1
    }
    
    score = 0.0
    for feature, weight in weights.items():
        if feature in features:
            score += features[feature] * weight
    
    return min(1.0, max(0.0, score))