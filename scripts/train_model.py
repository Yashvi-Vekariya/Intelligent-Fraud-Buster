"""
Train fraud detection models
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import torch
from torch_geometric.data import Data, DataLoader
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix

from src.ml_models.fraud_detector import FraudDetector
from src.ml_models.gnn_model import FraudGNN, GNNTrainer
from src.utils.logger import setup_logger
from config.ml_config import ML_CONFIG

def create_sample_data(num_nodes=1000, num_edges=3000):
    """Create sample graph data for training"""
    # Create random node features
    x = torch.randn(num_nodes, 8)  # 8 features per node
    
    # Create random edges
    edge_index = torch.randint(0, num_nodes, (2, num_edges))
    
    # Create random labels (0: normal, 1: fraud)
    y = torch.randint(0, 2, (num_nodes,))
    
    # Create PyTorch Geometric data object
    data = Data(x=x, edge_index=edge_index, y=y)
    
    return data

def main():
    """Train GNN model for fraud detection"""
    logger = setup_logger('train_model')
    
    try:
        logger.info("Starting model training...")
        
        # Create sample data (in real scenario, this would come from graph)
        logger.info("Creating training data...")
        data = create_sample_data()
        
        # Split data
        train_mask = torch.zeros(data.y.size(0), dtype=torch.bool)
        val_mask = torch.zeros(data.y.size(0), dtype=torch.bool)
        test_mask = torch.zeros(data.y.size(0), dtype=torch.bool)
        
        indices = torch.randperm(data.y.size(0))
        train_indices = indices[:int(0.6 * len(indices))]
        val_indices = indices[int(0.6 * len(indices)):int(0.8 * len(indices))]
        test_indices = indices[int(0.8 * len(indices)):]
        
        train_mask[train_indices] = True
        val_mask[val_indices] = True
        test_mask[test_indices] = True
        
        # Initialize model
        logger.info("Initializing GNN model...")
        model = FraudGNN(
            num_features=data.x.size(1),
            **ML_CONFIG['model_params']['gnn']
        )
        
        trainer = GNNTrainer(model)
        trainer.setup_optimizer(lr=ML_CONFIG['model_params']['gnn']['learning_rate'])
        
        # Training loop
        logger.info("Starting training loop...")
        best_val_acc = 0.0
        
        for epoch in range(ML_CONFIG['model_params']['gnn']['epochs']):
            # Training
            model.train()
            trainer.optimizer.zero_grad()
            
            out, _ = model(data.x, data.edge_index)
            loss = trainer.criterion(out[train_mask], data.y[train_mask])
            loss.backward()
            trainer.optimizer.step()
            
            # Validation
            if epoch % 10 == 0:
                model.eval()
                with torch.no_grad():
                    out, _ = model(data.x, data.edge_index)
                    
                    # Training accuracy
                    train_pred = out[train_mask].argmax(dim=1)
                    train_acc = (train_pred == data.y[train_mask]).float().mean()
                    
                    # Validation accuracy
                    val_pred = out[val_mask].argmax(dim=1)
                    val_acc = (val_pred == data.y[val_mask]).float().mean()
                    
                    logger.info(f"Epoch {epoch:3d}: Train Acc: {train_acc:.4f}, Val Acc: {val_acc:.4f}, Loss: {loss:.4f}")
                    
                    # Save best model
                    if val_acc > best_val_acc:
                        best_val_acc = val_acc
                        model_path = os.path.join(ML_CONFIG['model_save_path'], 'best_gnn_model.pth')
                        os.makedirs(ML_CONFIG['model_save_path'], exist_ok=True)
                        torch.save(model.state_dict(), model_path)
                        logger.info(f"New best model saved with validation accuracy: {val_acc:.4f}")
        
        # Final evaluation
        logger.info("Final evaluation...")
        model.eval()
        with torch.no_grad():
            out, _ = model(data.x, data.edge_index)
            test_pred = out[test_mask].argmax(dim=1)
            test_acc = (test_pred == data.y[test_mask]).float().mean()
            
            logger.info(f"Final Test Accuracy: {test_acc:.4f}")
            
            # Classification report
            y_true = data.y[test_mask].numpy()
            y_pred = test_pred.numpy()
            
            report = classification_report(y_true, y_pred, target_names=['Normal', 'Fraud'])
            logger.info(f"Classification Report:\n{report}")
        
        logger.info("Model training completed successfully!")
        
    except Exception as e:
        logger.error(f"Model training failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()