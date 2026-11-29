"""
VerbNet-specific implementation of the GraphBuilderPipeline.

This module implements a VerbNet graph builder using the unified pipeline pattern,
handling verb classes, subclasses, and member verbs.
"""

import networkx as nx
from typing import Dict, Any, List, Optional, Tuple

from .GraphBuilderPipeline import GraphBuilderPipeline, GraphConfig
from .UnifiedDataProcessor import UnifiedDataProcessor
from .NodeFactory import NodeFactory
from .DataValidator import DataValidationError


class VerbNetGraphConfig(GraphConfig):
    """VerbNet-specific configuration."""

    def __init__(
        self,
        num_classes: int = 8,
        max_subclasses_per_class: int = 4,
        include_members: bool = True,
        max_members_per_class: int = 3,
        **kwargs
    ):
        """
        Initialize VerbNet configuration.

        Args:
            num_classes: Number of top-level verb classes to include
            max_subclasses_per_class: Maximum subclasses per class
            include_members: Whether to include member verbs
            max_members_per_class: Maximum member verbs per class
            **kwargs: Additional parameters
        """
        super().__init__(
            corpus="verbnet",
            num_nodes=num_classes,
            max_children_per_node=max_subclasses_per_class,
            **kwargs
        )
        self.num_classes = num_classes
        self.max_subclasses_per_class = max_subclasses_per_class
        self.include_members = include_members
        self.max_members_per_class = max_members_per_class


class VerbNetPipeline(GraphBuilderPipeline):
    """VerbNet implementation of the graph builder pipeline."""

    def __init__(self, node_factory: Optional[NodeFactory] = None):
        """Initialize the VerbNet pipeline."""
        super().__init__(node_factory)
        self.data_processor = UnifiedDataProcessor()

    def validate_input_data(self, data: Dict[str, Any]) -> bool:
        """Validate VerbNet data structure."""
        vn_classes = data.get('classes', {})
        return vn_classes and isinstance(vn_classes, dict) and len(vn_classes) > 0

    def select_data(self, data: Dict[str, Any], config: VerbNetGraphConfig) -> List[Dict[str, Any]]:
        """Select verb classes for processing."""
        vn_classes = self.data_validator.safe_get(data, 'classes', default={})

        # Sort classes by ID and select top N
        sorted_classes = sorted(vn_classes.items())[:config.num_classes]

        # Convert to list of dictionaries with IDs included
        class_list = []
        for class_id, class_data in sorted_classes:
            class_dict = class_data.copy()
            class_dict['class_id'] = class_id
            class_dict['name'] = self._create_class_name(class_id)
            class_list.append(class_dict)

        return class_list

    def add_primary_nodes(
        self,
        graph: nx.DiGraph,
        hierarchy: Dict[str, Any],
        selected_data: List[Dict[str, Any]],
        config: VerbNetGraphConfig
    ) -> List[str]:
        """Add verb class nodes as primary nodes."""
        primary_nodes = []

        for class_data in selected_data:
            class_id = class_data.get('class_id', '')
            class_name = class_data.get('name', '')

            # Create node data
            node_data = {
                'node_type': 'verb_class',
                'class_id': class_id,
                'members': self._get_class_members(class_data, config.max_members_per_class),
                'frames': len(class_data.get('frames', [])),
                'themroles': len(class_data.get('themroles', [])),
                'corpus': config.corpus
            }

            # Add node using safe method
            if self.safe_add_node(graph, hierarchy, class_name, node_data):
                primary_nodes.append(class_name)

        return primary_nodes

    def add_child_nodes(
        self,
        graph: nx.DiGraph,
        hierarchy: Dict[str, Any],
        selected_data: List[Dict[str, Any]],
        primary_nodes: List[str],
        config: VerbNetGraphConfig
    ) -> None:
        """Add child nodes (subclasses and members) for each verb class."""
        for i, class_data in enumerate(selected_data):
            if i >= len(primary_nodes):
                break

            class_name = primary_nodes[i]
            class_id = class_data.get('class_id', '')
            main_verb = class_id.split('-')[0]

            # Add subclasses
            subclasses = self._get_subclasses(class_data, config.max_subclasses_per_class)

            for subclass_id, subclass_data in subclasses:
                self._add_subclass(
                    graph, hierarchy, class_name, main_verb,
                    subclass_id, subclass_data, config
                )

            # Add member verbs for main class if requested and no subclasses
            if config.include_members and not subclasses:
                self._add_members(
                    graph, hierarchy, class_name, class_data, config
                )

    def _add_subclass(
        self,
        graph: nx.DiGraph,
        hierarchy: Dict[str, Any],
        parent_class_name: str,
        main_verb: str,
        subclass_id: str,
        subclass_data: Dict[str, Any],
        config: VerbNetGraphConfig
    ) -> None:
        """Add a subclass node."""
        subclass_name = f"{main_verb}-{subclass_id.split('-')[-1]}"

        # Create node data
        node_data = {
            'node_type': 'verb_subclass',
            'class_id': subclass_id,
            'parent_class': parent_class_name,
            'members': self._get_class_members(subclass_data, config.max_members_per_class),
            'frames': len(subclass_data.get('frames', [])),
            'corpus': config.corpus
        }

        # Add node
        if self.safe_add_node(graph, hierarchy, subclass_name, node_data, parent_class_name):
            # Add member verbs if requested
            if config.include_members:
                self._add_members(graph, hierarchy, subclass_name, subclass_data, config)

    def _add_members(
        self,
        graph: nx.DiGraph,
        hierarchy: Dict[str, Any],
        parent_class_name: str,
        class_data: Dict[str, Any],
        config: VerbNetGraphConfig
    ) -> None:
        """Add member verb nodes for a class."""
        members = self._get_class_members(class_data, config.max_members_per_class)

        for member in members[:config.max_members_per_class]:
            member_name = str(member)

            # Check if member node already exists (members can belong to multiple classes)
            if member_name not in graph.nodes():
                # Create node data
                node_data = {
                    'node_type': 'verb_member',
                    'lemma': member,
                    'parent_class': parent_class_name,
                    'corpus': config.corpus
                }

                # Add node
                self.safe_add_node(graph, hierarchy, member_name, node_data, parent_class_name)
            else:
                # Just add edge if node exists
                if not graph.has_edge(parent_class_name, member_name):
                    graph.add_edge(parent_class_name, member_name)
                    if parent_class_name in hierarchy:
                        if 'children' not in hierarchy[parent_class_name]:
                            hierarchy[parent_class_name]['children'] = []
                        hierarchy[parent_class_name]['children'].append(member_name)
                    if member_name in hierarchy:
                        if 'parents' not in hierarchy[member_name]:
                            hierarchy[member_name]['parents'] = []
                        hierarchy[member_name]['parents'].append(parent_class_name)

    def _create_class_name(self, class_id: str) -> str:
        """Create a standardized class name from class ID."""
        parts = class_id.split('-')
        if len(parts) >= 2:
            main_verb = parts[0]
            class_num = parts[1]
            return f"{main_verb}-{class_num}"
        return class_id

    def _get_class_members(self, class_data: Dict[str, Any], max_members: int = 5) -> List[str]:
        """Extract member verbs from a VerbNet class."""
        members = class_data.get('members', [])
        if isinstance(members, list):
            # Handle different member formats
            if members and isinstance(members[0], dict):
                return [m.get('name', m.get('lemma', 'unknown')) for m in members[:max_members]]
            return members[:max_members]
        return []

    def _get_subclasses(self, class_data: Dict[str, Any], max_subclasses: int) -> List[Tuple[str, Dict]]:
        """Get subclasses of a VerbNet class."""
        subclasses = []

        # Check for subclasses field
        if 'subclasses' in class_data:
            subclass_data = class_data['subclasses']
            if isinstance(subclass_data, dict):
                for subclass_id, subclass_info in list(subclass_data.items())[:max_subclasses]:
                    subclasses.append((subclass_id, subclass_info))
            elif isinstance(subclass_data, list):
                for subclass_info in subclass_data[:max_subclasses]:
                    if isinstance(subclass_info, dict):
                        subclass_id = subclass_info.get('id', subclass_info.get('class_id', 'unknown'))
                        subclasses.append((subclass_id, subclass_info))

        return subclasses

    def create_verbnet_graph(
        self,
        verbnet_data: Dict[str, Any],
        num_classes: int = 8,
        max_subclasses_per_class: int = 4,
        include_members: bool = True,
        max_members_per_class: int = 3
    ) -> Tuple[Optional[nx.DiGraph], Dict[str, Any]]:
        """
        Create VerbNet graph with original interface for backward compatibility.

        Args:
            verbnet_data: VerbNet data dictionary
            num_classes: Number of top-level verb classes to include
            max_subclasses_per_class: Maximum subclasses per class
            include_members: Whether to include member verbs
            max_members_per_class: Maximum member verbs per class

        Returns:
            Tuple of (NetworkX DiGraph, hierarchy dictionary)
        """
        config = VerbNetGraphConfig(
            num_classes=num_classes,
            max_subclasses_per_class=max_subclasses_per_class,
            include_members=include_members,
            max_members_per_class=max_members_per_class
        )

        return self.create_graph(verbnet_data, config)
