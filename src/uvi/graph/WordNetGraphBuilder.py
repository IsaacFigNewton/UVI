"""
WordNet Graph Builder.

This module contains the WordNetGraphBuilder class for creating semantic graphs
from WordNet's top-level ontological categories and their hierarchical relationships.

REFACTORED: Now uses the new pipeline architecture while maintaining backward compatibility.
"""

import networkx as nx
from typing import Dict, Any, Tuple, Optional, List

from .GraphBuilder import GraphBuilder
from .WordNetPipeline import WordNetPipeline


class WordNetGraphBuilder(GraphBuilder):
    """Specialized graph builder for WordNet semantic hierarchies."""

    def __init__(self):
        """Initialize the WordNetGraphBuilder."""
        super().__init__()
        # Use new pipeline architecture
        self._pipeline = WordNetPipeline()
    
    def create_wordnet_graph(
        self,
        wordnet_data: Dict[str, Any],
        num_categories: int = 6,
        max_children_per_category: int = 4
    ) -> Tuple[Optional[nx.DiGraph], Dict[str, Any]]:
        """
        Create a semantic graph using WordNet's top-level ontological categories.

        REFACTORED: Now uses unified pipeline architecture while maintaining identical interface.

        Args:
            wordnet_data: WordNet data dictionary
            num_categories: Number of top-level categories to include
            max_children_per_category: Maximum children per category

        Returns:
            Tuple of (NetworkX DiGraph, hierarchy dictionary)
        """
        # Delegate to new pipeline architecture
        return self._pipeline.create_wordnet_graph(
            wordnet_data, num_categories, max_children_per_category
        )

    # BACKWARD COMPATIBILITY: Maintain access to individual methods for existing tests
    def _get_top_level_concepts(self) -> List[Tuple[str, str, str]]:
        """Backward compatibility method - delegates to pipeline."""
        return self._pipeline._get_top_level_concepts()

    def _get_synset_words(self, synset_data: Dict[str, Any]) -> List[str]:
        """Backward compatibility method - delegates to pipeline."""
        return self._pipeline._get_synset_words(synset_data)

    def _find_category_children(self, noun_synsets: Dict[str, Any], parent_id: str, parent_word: str, max_children: int) -> List[Tuple[str, str, str]]:
        """Backward compatibility method - delegates to pipeline."""
        return self._pipeline._find_category_children(noun_synsets, parent_id, parent_word, max_children)