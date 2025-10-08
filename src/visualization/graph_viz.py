import networkx as nx
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict, List, Any
import numpy as np

class GraphVisualizer:
    def __init__(self):
        pass
    
    def create_interactive_graph(self, graph: nx.Graph, 
                                node_colors: Dict[str, str] = None,
                                node_sizes: Dict[str, float] = None,
                                title: str = "Graph Visualization") -> go.Figure:
        """Create an interactive graph visualization"""
        
        if graph.number_of_nodes() == 0:
            return go.Figure().add_annotation(
                text="No data available",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False
            )
        
        # Create layout
        pos = nx.spring_layout(graph, k=1, iterations=50)
        
        # Prepare node data
        node_x = []
        node_y = []
        node_text = []
        node_color = []
        node_size = []
        
        for node in graph.nodes():
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            node_text.append(f"Node: {node}<br>Degree: {graph.degree(node)}")
            
            if node_colors and node in node_colors:
                node_color.append(node_colors[node])
            else:
                node_color.append(graph.degree(node))
            
            if node_sizes and node in node_sizes:
                node_size.append(node_sizes[node])
            else:
                node_size.append(max(10, graph.degree(node) * 2))
        
        # Create edge traces
        edge_x = []
        edge_y = []
        for edge in graph.edges():
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
        
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y,
            line=dict(width=0.5, color='lightgray'),
            hoverinfo='none',
            mode='lines'
        )
        
        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode='markers',
            hoverinfo='text',
            text=node_text,
            marker=dict(
                showscale=True,
                colorscale='YlOrRd',
                reversescale=True,
                color=node_color,
                size=node_size,
                colorbar=dict(
                    thickness=15,
                    len=0.5,
                    x=1.02,
                    title="Node Importance"
                ),
                line=dict(width=2)
            )
        )
        
        fig = go.Figure(data=[edge_trace, node_trace])
        fig.update_layout(
            title=title,
            showlegend=False,
            hovermode='closest',
            margin=dict(b=20,l=5,r=5,t=40),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=600
        )
        
        return fig
    
    def create_community_visualization(self, communities: List[List[str]], 
                                     graph: nx.Graph) -> go.Figure:
        """Visualize detected communities"""
        
        if not communities or graph.number_of_nodes() == 0:
            return go.Figure().add_annotation(
                text="No communities to visualize",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False
            )
        
        pos = nx.spring_layout(graph)
        
        # Color mapping for communities
        colors = px.colors.qualitative.Set3
        
        traces = []
        
        # Add edges
        edge_x = []
        edge_y = []
        for edge in graph.edges():
            if edge[0] in pos and edge[1] in pos:
                x0, y0 = pos[edge[0]]
                x1, y1 = pos[edge[1]]
                edge_x.extend([x0, x1, None])
                edge_y.extend([y0, y1, None])
        
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y,
            line=dict(width=0.5, color='lightgray'),
            hoverinfo='none',
            mode='lines',
            showlegend=False
        )
        traces.append(edge_trace)
        
        # Add community nodes
        for i, community in enumerate(communities):
            color = colors[i % len(colors)]
            
            node_x = []
            node_y = []
            node_text = []
            
            for node in community:
                if node in pos:
                    x, y = pos[node]
                    node_x.append(x)
                    node_y.append(y)
                    node_text.append(f"Node: {node}<br>Community: {i+1}")
            
            if node_x:  # Only add trace if there are nodes
                community_trace = go.Scatter(
                    x=node_x, y=node_y,
                    mode='markers',
                    name=f'Community {i+1}',
                    text=node_text,
                    hoverinfo='text',
                    marker=dict(
                        size=15,
                        color=color,
                        line=dict(width=2, color='black')
                    )
                )
                traces.append(community_trace)
        
        fig = go.Figure(data=traces)
        fig.update_layout(
            title="Fraud Communities Visualization",
            hovermode='closest',
            margin=dict(b=20,l=5,r=5,t=40),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=600,
            legend=dict(x=0, y=1)
        )
        
        return fig