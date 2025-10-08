import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GCNConv, GATConv, global_mean_pool
from torch_geometric.data import Data, DataLoader
import numpy as np
from typing import Dict, List, Tuple
import logging

class FraudGNN(nn.Module):
    def __init__(self, num_features: int, hidden_dim: int = 64, num_classes: int = 2, 
                 num_layers: int = 3, dropout: float = 0.2):
        super(FraudGNN, self).__init__()
        
        self.num_layers = num_layers
        self.dropout = dropout
        
        # GCN layers
        self.convs = nn.ModuleList()
        self.convs.append(GCNConv(num_features, hidden_dim))
        
        for _ in range(num_layers - 2):
            self.convs.append(GCNConv(hidden_dim, hidden_dim))
        
        self.convs.append(GCNConv(hidden_dim, hidden_dim))
        
        # Classification head
        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, num_classes)
        )
        
        # Attention mechanism for important features
        self.attention = nn.MultiheadAttention(hidden_dim, num_heads=4, batch_first=True)
    
    def forward(self, x, edge_index, batch=None):
        # Apply GCN layers
        for i, conv in enumerate(self.convs[:-1]):
            x = conv(x, edge_index)
            x = F.relu(x)
            x = F.dropout(x, p=self.dropout, training=self.training)
        
        # Final GCN layer
        x = self.convs[-1](x, edge_index)
        
        # Apply attention mechanism
        if batch is not None:
            # For batch processing
            x_pooled = global_mean_pool(x, batch)
        else:
            x_pooled = x
        
        # Classification
        out = self.classifier(x_pooled)
        
        return F.log_softmax(out, dim=1), x

class GNNTrainer:
    def __init__(self, model: FraudGNN, device: str = 'cpu'):
        self.model = model.to(device)
        self.device = device
        self.logger = logging.getLogger(__name__)
        self.optimizer = None
        self.criterion = nn.NLLLoss()
    
    def setup_optimizer(self, lr: float = 0.01, weight_decay: float = 5e-4):
        """Setup optimizer"""
        self.optimizer = torch.optim.Adam(
            self.model.parameters(), 
            lr=lr, 
            weight_decay=weight_decay
        )
    
    def train_epoch(self, data_loader: DataLoader) -> float:
        """Train for one epoch"""
        self.model.train()
        total_loss = 0
        
        for batch in data_loader:
            batch = batch.to(self.device)
            self.optimizer.zero_grad()
            
            out, _ = self.model(batch.x, batch.edge_index, batch.batch)
            loss = self.criterion(out, batch.y)
            
            loss.backward()
            self.optimizer.step()
            
            total_loss += loss.item()
        
        return total_loss / len(data_loader)
    
    def evaluate(self, data_loader: DataLoader) -> Tuple[float, float]:
        """Evaluate model"""
        self.model.eval()
        total_loss = 0
        correct = 0
        total = 0
        
        with torch.no_grad():
            for batch in data_loader:
                batch = batch.to(self.device)
                out, _ = self.model(batch.x, batch.edge_index, batch.batch)
                loss = self.criterion(out, batch.y)
                
                total_loss += loss.item()
                pred = out.argmax(dim=1)
                correct += (pred == batch.y).sum().item()
                total += batch.y.size(0)
        
        accuracy = correct / total
        avg_loss = total_loss / len(data_loader)
        
        return avg_loss, accuracy