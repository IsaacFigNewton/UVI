"""
VerbNet Graph Builder.

This module contains the VerbNetGraphBuilder class for creating semantic graphs
from VerbNet's verb class hierarchies and their semantic relationships.

REFACTORED: Now uses the new pipeline architecture while maintaining backward compatibility.
"""

import networkx as nx
from typing import Dict, Any, Tuple, Optional, List

from .GraphBuilder import GraphBuilder
from .VerbNetPipeline import VerbNetPipeline


class VerbNetGraphBuilder(GraphBuilder):
    """Specialized graph builder for VerbNet verb class hierarchies."""

    def __init__(self):
        """Initialize the VerbNetGraphBuilder."""
        super().__init__()
        # Use new pipeline architecture
        self._pipeline = VerbNetPipeline()
    
    def create_verbnet_graph(
        self,
        verbnet_data: Dict[str, Any],
        num_classes: int = 8,
        max_subclasses_per_class: int = 4,
        include_members: bool = True,
        max_members_per_class: int = 3
    ) -> Tuple[Optional[nx.DiGraph], Dict[str, Any]]:
        """
        Create a semantic graph using VerbNet's verb class hierarchies.

        REFACTORED: Now uses unified pipeline architecture while maintaining identical interface.

        Args:
            verbnet_data: VerbNet data dictionary
            num_classes: Number of top-level verb classes to include
            max_subclasses_per_class: Maximum subclasses per class
            include_members: Whether to include member verbs
            max_members_per_class: Maximum member verbs to show per class

        Returns:
            Tuple of (NetworkX DiGraph, hierarchy dictionary)
        """
        # Delegate to new pipeline architecture
        return self._pipeline.create_verbnet_graph(
            verbnet_data, num_classes, max_subclasses_per_class,
            include_members, max_members_per_class
        )
    
    # BACKWARD COMPATIBILITY: Maintain access to individual methods for existing tests
    def _get_class_members(self, class_data: Dict[str, Any], max_members: int = 5) -> List[str]:
        """Backward compatibility method - delegates to pipeline."""
        return self._pipeline._get_class_members(class_data, max_members)

    def _get_subclasses(self, class_data: Dict[str, Any], max_subclasses: int) -> List[Tuple[str, Dict]]:
        """Backward compatibility method - delegates to pipeline."""
        return self._pipeline._get_subclasses(class_data, max_subclasses)