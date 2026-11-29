"""
PropBank Graph Builder.

This module contains the PropBankGraphBuilder class for constructing NetworkX graphs
from PropBank data, including predicates, rolesets, roles, examples, and aliases.

REFACTORED: Now uses the new pipeline architecture while maintaining backward compatibility.
"""

import networkx as nx
from collections import defaultdict
from typing import Dict, Any, Tuple, Optional, List

from .GraphBuilder import GraphBuilder
from .PropBankPipeline import PropBankPipeline


class PropBankGraphBuilder(GraphBuilder):
    """Builder class for creating PropBank semantic graphs."""

    def __init__(self):
        """Initialize the PropBankGraphBuilder."""
        super().__init__()
        # Use new pipeline architecture
        self._pipeline = PropBankPipeline()
    
    def create_propbank_graph(
        self,
        propbank_data: Dict[str, Any],
        num_predicates: int = 6,
        max_rolesets_per_predicate: int = 2,
        max_roles_per_roleset: int = 3,
        max_examples_per_roleset: int = 2,
        include_aliases: bool = True
    ) -> Tuple[Optional[nx.DiGraph], Dict[str, Any]]:
        """
        Create a demo graph using actual PropBank predicates, their rolesets, roles, and examples.

        REFACTORED: Now uses unified pipeline architecture while maintaining identical interface.

        Args:
            propbank_data: PropBank data dictionary
            num_predicates: Maximum number of predicates to include
            max_rolesets_per_predicate: Maximum rolesets per predicate
            max_roles_per_roleset: Maximum roles per roleset
            max_examples_per_roleset: Maximum examples per roleset
            include_aliases: Whether to include alias nodes

        Returns:
            Tuple of (NetworkX DiGraph, hierarchy dictionary)
        """
        # Delegate to new pipeline architecture
        return self._pipeline.create_propbank_graph(
            propbank_data, num_predicates, max_rolesets_per_predicate,
            max_roles_per_roleset, max_examples_per_roleset, include_aliases
        )
    
    # BACKWARD COMPATIBILITY: Maintain access to individual methods for existing tests
    def _select_predicates_with_content(self, predicates_data: Dict[str, Any], num_predicates: int) -> List[str]:
        """Backward compatibility method - delegates to pipeline."""
        return [item[0] for item in self._pipeline.data_processor.select_items_with_content(
            predicates_data, num_predicates, 'rolesets', 1, True
        )]

    def _add_predicates_to_graph(self, G: nx.DiGraph, hierarchy: Dict[str, Any], predicates_data: Dict[str, Any], selected_predicates: List[str]) -> None:
        """Backward compatibility method for tests."""
        for predicate_name in selected_predicates:
            predicate_data = predicates_data.get(predicate_name, {})
            node_data = {
                'node_type': 'predicate',
                'lemma': predicate_data.get('lemma', predicate_name),
                'rolesets': len(predicate_data.get('rolesets', [])),
                'aliases': len(predicate_data.get('aliases', []))
            }
            self._pipeline.safe_add_node(G, hierarchy, predicate_name, node_data)
    
    def _add_rolesets_to_graph(self, G: nx.DiGraph, hierarchy: Dict[str, Any], predicates_data: Dict[str, Any], selected_predicates: List[str], max_rolesets_per_predicate: int) -> None:
        """Backward compatibility method for tests."""
        config = type('Config', (), {
            'max_rolesets_per_predicate': max_rolesets_per_predicate,
            'max_roles_per_roleset': 3,
            'max_examples_per_roleset': 2,
            'corpus': 'propbank'
        })()

        for predicate_name in selected_predicates:
            predicate_data = predicates_data.get(predicate_name, {})
            predicate_data['name'] = predicate_name
            self._pipeline._add_rolesets(G, hierarchy, predicate_name, predicate_data, config)
    
    def _create_predicate_connections(self, G: nx.DiGraph, hierarchy: Dict[str, Any], selected_predicates: List[str]) -> None:
        """Backward compatibility method for tests."""
        config = type('Config', (), {'connection_strategy': 'sequential', 'include_connections': True})()
        self._pipeline.create_connections(G, hierarchy, selected_predicates, config)