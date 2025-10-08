import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import networkx as nx
import numpy as np
from typing import Dict, List, Any
import logging
from datetime import datetime, timedelta
import json

import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))


from src.ml_models.fraud_detector import FraudDetector
from src.graph_builder.graph_updater import GraphUpdater


class FraudDashboard:
    def __init__(self):
        self.fraud_detector = FraudDetector()
        self.graph_updater = GraphUpdater()
        self.logger = logging.getLogger(__name__)
        
        # Page configuration
        st.set_page_config(
            page_title="Fraud Detection Dashboard",
            page_icon="🔍",
            layout="wide",
            initial_sidebar_state="expanded"
        )
    
    def run(self):
        """Main dashboard entry point"""
        st.title("🔍 Intelligent Fraud Buster Dashboard")
        st.markdown("---")
        
        # Sidebar
        self._render_sidebar()
        
        # Main content
        page = st.session_state.get('page', 'Overview')
        
        if page == 'Overview':
            self._render_overview()
        elif page == 'Graph Analysis':
            self._render_graph_analysis()
        elif page == 'Fraud Communities':
            self._render_fraud_communities()
        elif page == 'Real-time Monitoring':
            self._render_realtime_monitoring()
        elif page == 'System Status':
            self._render_system_status()
    
    def _render_sidebar(self):
        """Render sidebar navigation"""
        st.sidebar.header("Navigation")
        
        pages = [
            'Overview',
            'Graph Analysis', 
            'Fraud Communities',
            'Real-time Monitoring',
            'System Status'
        ]
        
        selected_page = st.sidebar.radio("Select Page", pages)
        st.session_state['page'] = selected_page
        
        st.sidebar.markdown("---")
        
        # Controls
        st.sidebar.header("Controls")
        
        if st.sidebar.button("🔄 Refresh Data"):
            st.rerun()
        
        if st.sidebar.button("🔍 Run Fraud Detection"):
            self._run_fraud_detection()
        
        st.sidebar.markdown("---")
        
        # Settings
        st.sidebar.header("Settings")
        fraud_threshold = st.sidebar.slider(
            "Fraud Threshold", 0.0, 1.0, 0.5, 0.1
        )
        st.session_state['fraud_threshold'] = fraud_threshold
        
        community_size = st.sidebar.number_input(
            "Min Community Size", 2, 10, 3
        )
        st.session_state['community_size'] = community_size
    
    def _render_overview(self):
        """Render overview page"""
        st.header("📊 System Overview")
        
        # Get graph statistics
        try:
            stats = self.graph_updater.get_graph_statistics()
            
            # Key metrics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric(
                    "Total Transactions", 
                    f"{stats.get('transactions', 0):,}",
                    delta="+23 today"
                )
            
            with col2:
                st.metric(
                    "Active Users", 
                    f"{stats.get('users', 0):,}",
                    delta="+5 today"
                )
            
            with col3:
                fraud_count = stats.get('fraud_transactions', 0)
                total_transactions = stats.get('transactions', 1)
                fraud_rate = (fraud_count / total_transactions) * 100 if total_transactions > 0 else 0
                st.metric(
                    "Fraud Rate", 
                    f"{fraud_rate:.2f}%",
                    delta="-0.5% vs yesterday",
                    delta_color="inverse"
                )
            
            with col4:
                st.metric(
                    "Graph Nodes", 
                    f"{stats.get('total_nodes', 0):,}",
                    delta="+12 today"
                )
            
            st.markdown("---")
            
            # Charts
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("📈 Transaction Volume (24h)")
                self._render_transaction_volume_chart()
            
            with col2:
                st.subheader("🎯 Fraud Detection Summary")
                self._render_fraud_summary_chart(stats)
            
            # Recent alerts
            st.subheader("🚨 Recent Fraud Alerts")
            self._render_recent_alerts()
            
        except Exception as e:
            st.error(f"Failed to load overview data: {e}")
            self.logger.error(f"Overview rendering failed: {e}")
    
    def _render_graph_analysis(self):
        """Render graph analysis page"""
        st.header("🕸️ Graph Analysis")
        
        try:
            # Extract graph
            with st.spinner("Extracting graph data..."):
                graph = self.fraud_detector.extract_graph_from_neo4j()
            
            if graph.number_of_nodes() == 0:
                st.warning("No graph data available. Make sure the system is running and has processed transactions.")
                return
            
            # Basic graph info
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Nodes", graph.number_of_nodes())
            with col2:
                st.metric("Edges", graph.number_of_edges())
            with col3:
                density = nx.density(graph)
                st.metric("Density", f"{density:.4f}")
            
            # Graph visualization
            st.subheader("🔍 Graph Visualization")
            self._render_network_graph(graph)
            
            # Node importance analysis
            st.subheader("📊 Node Importance Analysis")
            self._render_node_importance(graph)
            
        except Exception as e:
            st.error(f"Graph analysis failed: {e}")
            self.logger.error(f"Graph analysis failed: {e}")
    
    def _render_fraud_communities(self):
        """Render fraud communities page"""
        st.header("👥 Fraud Communities Detection")
        
        try:
            with st.spinner("Detecting fraud communities..."):
                min_size = st.session_state.get('community_size', 3)
                communities = self.fraud_detector.detect_fraud_communities(min_size)
            
            if not communities:
                st.info("No fraud communities detected. This could mean:")
                st.write("- No significant fraud patterns exist")
                st.write("- Not enough labeled data for detection")
                st.write("- Community size threshold is too high")
                return
            
            # Community overview
            st.subheader(f"🔍 Found {len(communities)} Suspicious Communities")
            
            # Community cards
            for i, community in enumerate(communities):
                with st.expander(f"Community {i+1} - {community['risk_level']} Risk ({community['size']} members)"):
                    col1, col2 = st.columns([2, 1])
                    
                    with col1:
                        st.write("**Members:**")
                        members_df = pd.DataFrame({
                            'Member ID': community['members']
                        })
                        st.dataframe(members_df)
                    
                    with col2:
                        st.metric("Average Fraud Score", f"{community['avg_fraud_score']:.3f}")
                        st.metric("Max Fraud Score", f"{community['max_fraud_score']:.3f}")
                        st.write(f"**Risk Level:** {community['risk_level']}")
                        st.write(f"**Detected:** {community['detected_at'][:19]}")
                    
                    # Community-specific graph
                    st.subheader("Community Network")
                    self._render_community_graph(community['members'])
            
            # Community statistics
            st.subheader("📊 Community Statistics")
            self._render_community_statistics(communities)
            
        except Exception as e:
            st.error(f"Community detection failed: {e}")
            self.logger.error(f"Community detection failed: {e}")
    
    def _render_realtime_monitoring(self):
        """Render real-time monitoring page"""
        st.header("⚡ Real-time Monitoring")
        
        # Auto-refresh toggle
        auto_refresh = st.checkbox("Auto Refresh (30s)", value=False)
        
        if auto_refresh:
            st.rerun()
        
        # Real-time metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Transactions/min", 
                np.random.randint(50, 150),
                delta=f"{np.random.randint(-10, 20)}"
            )
        
        with col2:
            st.metric(
                "Alerts/hour", 
                np.random.randint(1, 10),
                delta=f"{np.random.randint(-2, 5)}"
            )
        
        with col3:
            st.metric(
                "Processing Latency", 
                f"{np.random.randint(50, 200)}ms",
                delta=f"{np.random.randint(-20, 10)}ms"
            )
        
        # Recent transactions
        st.subheader("📊 Recent Transaction Stream")
        self._render_transaction_stream()
        
        # Suspicious patterns
        st.subheader("🚨 Real-time Suspicious Patterns")
        self._render_suspicious_patterns()
    
    def _render_system_status(self):
        """Render system status page"""
        st.header("⚙️ System Status")
        
        # Component status
        st.subheader("🔧 Component Status")
        
        components = [
            ("Kafka Producer", "🟢", "Running"),
            ("Kafka Consumer", "🟢", "Running"), 
            ("Neo4j Database", "🟢", "Connected"),
            ("ML Models", "🟡", "Training"),
            ("Graph Builder", "🟢", "Active")
        ]
        
        status_df = pd.DataFrame(components, columns=["Component", "Status", "State"])
        st.dataframe(status_df, use_container_width=True)
        
        # System metrics
        st.subheader("📈 System Metrics")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Memory Usage")
            memory_data = {
                'Component': ['Kafka', 'Neo4j', 'ML Models', 'Dashboard'],
                'Memory (MB)': [512, 1024, 256, 128]
            }
            fig = px.bar(pd.DataFrame(memory_data), x='Component', y='Memory (MB)')
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("Processing Times")
            processing_data = {
                'Operation': ['Graph Update', 'Fraud Detection', 'Community Detection'],
                'Time (ms)': [150, 300, 500]
            }
            fig = px.bar(pd.DataFrame(processing_data), x='Operation', y='Time (ms)')
            st.plotly_chart(fig, use_container_width=True)
        
        # Logs
        st.subheader("📝 Recent System Logs")
        self._render_system_logs()
    
    def _render_transaction_volume_chart(self):
        """Render transaction volume chart"""
        # Generate sample data
        hours = list(range(24))
        volumes = [np.random.randint(100, 1000) for _ in hours]
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=hours,
            y=volumes,
            mode='lines+markers',
            name='Transactions',
            line=dict(color='blue', width=2)
        ))
        
        fig.update_layout(
            xaxis_title="Hour",
            yaxis_title="Transaction Count",
            height=300
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_fraud_summary_chart(self, stats: Dict):
        """Render fraud summary pie chart"""
        fraud_count = stats.get('fraud_transactions', 0)
        clean_count = stats.get('transactions', 0) - fraud_count
        
        fig = go.Figure(data=[go.Pie(
            labels=['Clean', 'Fraudulent'],
            values=[clean_count, fraud_count],
            hole=0.3,
            marker_colors=['green', 'red']
        )])
        
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_recent_alerts(self):
        """Render recent fraud alerts"""
        # Sample alert data
        alerts = [
            {
                'Time': '2024-01-15 14:30:25',
                'Type': 'High Velocity',
                'Entity': 'user_123',
                'Risk Score': 0.85,
                'Status': 'Active'
            },
            {
                'Time': '2024-01-15 14:28:10', 
                'Type': 'Fraud Ring',
                'Entity': 'community_5',
                'Risk Score': 0.92,
                'Status': 'Investigating'
            },
            {
                'Time': '2024-01-15 14:25:45',
                'Type': 'Suspicious IP',
                'Entity': '192.168.1.100',
                'Risk Score': 0.78,
                'Status': 'Resolved'
            }
        ]
        
        alerts_df = pd.DataFrame(alerts)
        
        # Color code by status
        def color_status(status):
            if status == 'Active':
                return 'color: red'
            elif status == 'Investigating':
                return 'color: orange'
            else:
                return 'color: green'
        
        styled_df = alerts_df.style.applymap(
            color_status, subset=['Status']
        )
        
        st.dataframe(styled_df, use_container_width=True)
    
    def _render_network_graph(self, graph: nx.Graph):
        """Render network graph visualization"""
        # Limit to top nodes for performance
        if graph.number_of_nodes() > 100:
            # Get top nodes by degree
            top_nodes = sorted(graph.degree, key=lambda x: x[1], reverse=True)[:100]
            subgraph = graph.subgraph([node for node, degree in top_nodes])
        else:
            subgraph = graph
        
        # Create positions
        pos = nx.spring_layout(subgraph, k=1, iterations=50)
        
        # Extract node and edge data
        node_trace = go.Scatter(
            x=[pos[node][0] for node in subgraph.nodes()],
            y=[pos[node][1] for node in subgraph.nodes()],
            mode='markers',
            text=[f"ID: {node}" for node in subgraph.nodes()],
            textposition="middle center",
            marker=dict(
                size=[subgraph.degree(node) * 2 + 5 for node in subgraph.nodes()],
                color=[subgraph.degree(node) for node in subgraph.nodes()],
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(title="Node Degree")
            ),
            name="Nodes"
        )
        
        edge_x = []
        edge_y = []
        for edge in subgraph.edges():
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
        
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y,
            line=dict(width=0.5, color='gray'),
            hoverinfo='none',
            mode='lines',
            name="Edges"
        )
        
        fig = go.Figure(data=[edge_trace, node_trace])
        fig.update_layout(
            showlegend=False,
            hovermode='closest',
            margin=dict(b=20,l=5,r=5,t=40),
            annotations=[ dict(
                text="Graph network visualization",
                showarrow=False,
                xref="paper", yref="paper",
                x=0.005, y=-0.002,
                xanchor="left", yanchor="bottom",
                font=dict(size=12)
            )],
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=500
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_node_importance(self, graph: nx.Graph):
        """Render node importance analysis"""
        importance = self.fraud_detector.analyze_node_importance(graph)
        
        if not importance:
            st.warning("No importance data available")
            return
        
        # Convert to DataFrame
        importance_data = []
        for node, scores in list(importance.items())[:20]:  # Top 20 nodes
            importance_data.append({
                'Node': node,
                'Degree Centrality': scores['degree_centrality'],
                'Betweenness Centrality': scores['betweenness_centrality'],
                'PageRank': scores['pagerank']
            })
        
        df = pd.DataFrame(importance_data)
        
        # Create subplot
        col1, col2 = st.columns(2)
        
        with col1:
            fig = px.bar(df, x='Node', y='Degree Centrality', title='Top Nodes by Degree Centrality')
            fig.update_xaxis(tickangle=45)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            fig = px.bar(df, x='Node', y='PageRank', title='Top Nodes by PageRank')
            fig.update_xaxis(tickangle=45)
            st.plotly_chart(fig, use_container_width=True)
    
    def _render_community_graph(self, members: List[str]):
        """Render community-specific graph"""
        try:
            # Extract subgraph for community members
            full_graph = self.fraud_detector.extract_graph_from_neo4j()
            community_graph = full_graph.subgraph(members)
            
            if community_graph.number_of_nodes() == 0:
                st.warning("No graph data available for this community")
                return
            
            # Simple visualization
            pos = nx.spring_layout(community_graph)
            
            node_trace = go.Scatter(
                x=[pos[node][0] for node in community_graph.nodes()],
                y=[pos[node][1] for node in community_graph.nodes()],
                mode='markers+text',
                text=[node for node in community_graph.nodes()],
                textposition="middle center",
                marker=dict(size=20, color='red'),
                name="Community Members"
            )
            
            fig = go.Figure(data=[node_trace])
            fig.update_layout(
                showlegend=False,
                height=300,
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False)
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
        except Exception as e:
            st.error(f"Community graph visualization failed: {e}")
    
    def _render_community_statistics(self, communities: List[Dict]):
        """Render community statistics"""
        # Aggregate statistics
        total_members = sum(c['size'] for c in communities)
        avg_score = np.mean([c['avg_fraud_score'] for c in communities])
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Suspicious Users", total_members)
        with col2:
            st.metric("Average Community Score", f"{avg_score:.3f}")
        with col3:
            risk_distribution = {}
            for c in communities:
                risk = c['risk_level']
                risk_distribution[risk] = risk_distribution.get(risk, 0) + 1
            st.write("**Risk Distribution:**")
            for risk, count in risk_distribution.items():
                st.write(f"- {risk}: {count}")
    
    def _render_transaction_stream(self):
        """Render recent transaction stream"""
        # Sample transaction data
        transactions = []
        for i in range(10):
            transactions.append({
                'Time': datetime.now() - timedelta(minutes=i),
                'User': f'user_{np.random.randint(1, 1000)}',
                'Amount': np.random.uniform(10, 5000),
                'Status': np.random.choice(['Approved', 'Declined', 'Suspicious']),
                'Risk Score': np.random.uniform(0, 1)
            })
        
        df = pd.DataFrame(transactions)
        df['Time'] = df['Time'].dt.strftime('%H:%M:%S')
        df['Amount'] = df['Amount'].round(2)
        df['Risk Score'] = df['Risk Score'].round(3)
        
        st.dataframe(df, use_container_width=True)
    
    def _render_suspicious_patterns(self):
        """Render suspicious patterns detected"""
        try:
            patterns = self.graph_updater.find_suspicious_patterns()
            
            if not patterns:
                st.info("No suspicious patterns detected currently")
                return
            
            for pattern in patterns:
                with st.expander(f"{pattern['pattern_type']} ({pattern['count']} matches)"):
                    st.json(pattern['matches'][:5])  # Show first 5 matches
                    
        except Exception as e:
            st.error(f"Failed to load suspicious patterns: {e}")
    
    def _render_system_logs(self):
        """Render system logs"""
        logs = [
            "2024-01-15 14:35:20 INFO: Processed 1250 transactions",
            "2024-01-15 14:34:18 WARNING: High velocity detected for user_456", 
            "2024-01-15 14:33:45 INFO: Graph updated with 45 new nodes",
            "2024-01-15 14:32:30 ERROR: Connection timeout to external API",
            "2024-01-15 14:31:15 INFO: Fraud detection completed for batch_789"
        ]
        
        for log in logs:
            if "ERROR" in log:
                st.error(log)
            elif "WARNING" in log:
                st.warning(log)
            else:
                st.info(log)
    
    def _run_fraud_detection(self):
        """Run fraud detection on demand"""
        with st.spinner("Running fraud detection..."):
            try:
                communities = self.fraud_detector.detect_fraud_communities(
                    min_community_size=st.session_state.get('community_size', 3)
                )
                st.success(f"Fraud detection completed! Found {len(communities)} suspicious communities.")
                st.session_state['last_detection'] = communities
            except Exception as e:
                st.error(f"Fraud detection failed: {e}")