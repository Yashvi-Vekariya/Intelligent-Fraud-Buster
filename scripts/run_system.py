#!/usr/bin/env python3
"""
Main script to run the complete fraud detection system
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import threading
import time
import argparse
from src.data_generator.transaction_generator import TransactionGenerator
from src.kafka_pipeline.producer import FraudTransactionProducer
from src.kafka_pipeline.consumer import FraudTransactionConsumer
from src.graph_builder.graph_updater import GraphUpdater
from src.ml_models.fraud_detector import FraudDetector
from src.visualization.dashboard import FraudDashboard
from src.utils.logger import setup_logger

class FraudDetectionSystem:
    def __init__(self):
        self.logger = setup_logger('fraud_system')
        self.producer = None
        self.consumer = None
        self.graph_updater = None
        self.fraud_detector = None
        self.running = False
        
    def initialize(self):
        """Initialize all system components"""
        try:
            self.logger.info("Initializing Fraud Detection System...")
            
            # Initialize components
            self.producer = FraudTransactionProducer()
            self.graph_updater = GraphUpdater()
            self.fraud_detector = FraudDetector()
            
            # Setup consumer callback
            self.consumer = FraudTransactionConsumer(self.process_transaction)
            
            # Initialize graph with base entities
            transaction_gen = TransactionGenerator()
            entities = transaction_gen.get_entities()
            self.graph_updater.initialize_entities(entities)
            
            self.logger.info("System initialization completed")
            
        except Exception as e:
            self.logger.error(f"System initialization failed: {e}")
            raise
    
    def process_transaction(self, transaction):
        """Process incoming transaction"""
        try:
            # Validate transaction
            if not self._validate_transaction(transaction):
                self.logger.warning(f"Invalid transaction received: {transaction.get('transaction_id')}")
                return
            
            # Update graph
            self.graph_updater.process_transaction(transaction)
            
            # Log processing
            if transaction.get('is_fraud'):
                self.logger.warning(f"Fraud transaction processed: {transaction['transaction_id']}")
            else:
                self.logger.debug(f"Transaction processed: {transaction['transaction_id']}")
                
        except Exception as e:
            self.logger.error(f"Transaction processing failed: {e}")
    
    def _validate_transaction(self, transaction):
        """Basic transaction validation"""
        required_fields = ['transaction_id', 'user_id', 'amount']
        return all(field in transaction for field in required_fields)
    
    def start_producer_thread(self, interval=1.0, max_transactions=None):
        """Start transaction producer in separate thread"""
        def run_producer():
            try:
                self.logger.info("Starting transaction producer...")
                self.producer.start_streaming(interval, max_transactions)
            except Exception as e:
                self.logger.error(f"Producer thread failed: {e}")
        
        producer_thread = threading.Thread(target=run_producer, daemon=True)
        producer_thread.start()
        return producer_thread
    
    def start_consumer_thread(self):
        """Start transaction consumer in separate thread"""
        def run_consumer():
            try:
                self.logger.info("Starting transaction consumer...")
                self.consumer.start_consuming()
            except Exception as e:
                self.logger.error(f"Consumer thread failed: {e}")
        
        consumer_thread = threading.Thread(target=run_consumer, daemon=True)
        consumer_thread.start()
        return consumer_thread
    
    def run_fraud_detection_loop(self, interval=300):  # 5 minutes
        """Run periodic fraud detection"""
        def detection_loop():
            while self.running:
                try:
                    self.logger.info("Running fraud detection...")
                    communities = self.fraud_detector.detect_fraud_communities()
                    
                    if communities:
                        self.logger.warning(f"Detected {len(communities)} suspicious communities")
                        for i, community in enumerate(communities):
                            self.logger.warning(f"Community {i+1}: {community['size']} members, "
                                              f"risk score: {community['avg_fraud_score']:.3f}")
                    else:
                        self.logger.info("No suspicious communities detected")
                    
                    time.sleep(interval)
                    
                except Exception as e:
                    self.logger.error(f"Fraud detection loop failed: {e}")
                    time.sleep(60)  # Wait before retrying
        
        detection_thread = threading.Thread(target=detection_loop, daemon=True)
        detection_thread.start()
        return detection_thread
    
    def start_dashboard(self):
        """Start dashboard"""
        try:
            self.logger.info("Starting dashboard...")
            dashboard = FraudDashboard()
            dashboard.run()
        except Exception as e:
            self.logger.error(f"Dashboard failed: {e}")
    
    def run_complete_system(self, producer_interval=1.0, detection_interval=300):
        """Run the complete fraud detection system"""
        try:
            self.initialize()
            self.running = True
            
            # Start all threads
            producer_thread = self.start_producer_thread(producer_interval)
            consumer_thread = self.start_consumer_thread()
            detection_thread = self.run_fraud_detection_loop(detection_interval)
            
            self.logger.info("All system components started successfully!")
            self.logger.info("Starting dashboard... (This will block)")
            
            # Start dashboard (blocking)
            self.start_dashboard()
            
        except KeyboardInterrupt:
            self.logger.info("System shutdown requested")
        except Exception as e:
            self.logger.error(f"System run failed: {e}")
        finally:
            self.shutdown()
    
    def shutdown(self):
        """Shutdown system gracefully"""
        self.logger.info("Shutting down system...")
        self.running = False
        
        if self.producer:
            self.producer.close()
        if self.consumer:
            self.consumer.stop()
        if self.graph_updater:
            self.graph_updater.close()
        if self.fraud_detector:
            self.fraud_detector.close()
        
        self.logger.info("System shutdown completed")

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Fraud Detection System')
    parser.add_argument('--mode', choices=['complete', 'producer', 'consumer', 'dashboard'], 
                       default='complete', help='System mode to run')
    parser.add_argument('--producer-interval', type=float, default=1.0, 
                       help='Transaction generation interval in seconds')
    parser.add_argument('--detection-interval', type=int, default=300,
                       help='Fraud detection interval in seconds')
    parser.add_argument('--max-transactions', type=int, default=None,
                       help='Maximum transactions to generate (for testing)')
    
    args = parser.parse_args()
    
    system = FraudDetectionSystem()
    
    try:
        if args.mode == 'complete':
            system.run_complete_system(args.producer_interval, args.detection_interval)
        elif args.mode == 'producer':
            system.initialize()
            system.start_producer_thread(args.producer_interval, args.max_transactions)
            print("Producer started. Press Ctrl+C to stop.")
            while True:
                time.sleep(1)
        elif args.mode == 'consumer':
            system.initialize()
            system.start_consumer_thread()
            print("Consumer started. Press Ctrl+C to stop.")
            while True:
                time.sleep(1)
        elif args.mode == 'dashboard':
            system.start_dashboard()
        
    except KeyboardInterrupt:
        print("\nShutdown requested...")
    finally:
        system.shutdown()

if __name__ == "__main__":
    main()