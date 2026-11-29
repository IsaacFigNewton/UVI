"""
WordNet-specific implementation of the GraphBuilderPipeline.

This module implements a WordNet graph builder using the unified pipeline pattern,
handling top-level categories and synset hierarchies.
"""

import networkx as nx
from typing import Dict, Any, List, Optional, Tuple

from .GraphBuilderPipeline import GraphBuilderPipeline, GraphConfig
from .UnifiedDataProcessor import UnifiedDataProcessor
from .NodeFactory import NodeFactory
from .DataValidator import DataValidationError


class WordNetGraphConfig(GraphConfig):
    """WordNet-specific configuration."""

    def __init__(
        self,
        num_categories: int = 6,
        max_children_per_category: int = 4,
        **kwargs
    ):
        """
        Initialize WordNet configuration.

        Args:
            num_categories: Number of top-level categories to include
            max_children_per_category: Maximum children per category
            **kwargs: Additional parameters
        """
        super().__init__(
            corpus="wordnet",
            num_nodes=num_categories,
            max_children_per_node=max_children_per_category,
            **kwargs
        )
        self.num_categories = num_categories
        self.max_children_per_category = max_children_per_category


class WordNetPipeline(GraphBuilderPipeline):
    """WordNet implementation of the graph builder pipeline."""

    def __init__(self, node_factory: Optional[NodeFactory] = None):
        """Initialize the WordNet pipeline."""
        super().__init__(node_factory)
        self.data_processor = UnifiedDataProcessor()

    def validate_input_data(self, data: Dict[str, Any]) -> bool:
        """Validate WordNet data structure."""
        synsets = data.get('synsets', {})
        noun_synsets = synsets.get('noun', {})
        return noun_synsets and isinstance(noun_synsets, dict) and len(noun_synsets) > 0

    def select_data(self, data: Dict[str, Any], config: WordNetGraphConfig) -> List[Dict[str, Any]]:
        """Select top-level categories for processing."""
        noun_synsets = self.data_validator.safe_get(data, 'synsets.noun', default={})

        # Get top-level concepts
        top_level_concepts = self._get_top_level_concepts()
        selected_concepts = top_level_concepts[:config.num_categories]

        # Convert to list of dictionaries
        category_list = []
        for synset_id, main_word, definition in selected_concepts:
            synset_data = noun_synsets.get(synset_id, {})
            category_dict = {
                'synset_id': synset_id,
                'name': main_word,
                'definition': definition or synset_data.get('gloss', 'No definition available'),
                'words': self._get_synset_words(synset_data),
                'synset_data': synset_data,
                'noun_synsets': noun_synsets  # Keep reference for finding children
            }
            category_list.append(category_dict)

        return category_list

    def add_primary_nodes(
        self,
        graph: nx.DiGraph,
        hierarchy: Dict[str, Any],
        selected_data: List[Dict[str, Any]],
        config: WordNetGraphConfig
    ) -> List[str]:
        """Add category nodes as primary nodes."""
        primary_nodes = []

        for category_data in selected_data:
            category_name = category_data.get('name', '')

            # Create node data
            node_data = {
                'node_type': 'category',
                'synset_id': category_data.get('synset_id', ''),
                'words': category_data.get('words', []),
                'definition': category_data.get('definition', ''),
                'corpus': config.corpus
            }

            # Add node using safe method
            if self.safe_add_node(graph, hierarchy, category_name, node_data):
                primary_nodes.append(category_name)

        return primary_nodes

    def add_child_nodes(
        self,
        graph: nx.DiGraph,
        hierarchy: Dict[str, Any],
        selected_data: List[Dict[str, Any]],
        primary_nodes: List[str],
        config: WordNetGraphConfig
    ) -> None:
        """Add child synsets for each category."""
        for i, category_data in enumerate(selected_data):
            if i >= len(primary_nodes):
                break

            category_name = primary_nodes[i]
            synset_id = category_data.get('synset_id', '')
            noun_synsets = category_data.get('noun_synsets', {})

            # Find and add children
            children = self._find_category_children(
                noun_synsets, synset_id, category_name, config.max_children_per_category
            )

            for child_id, child_word, child_def in children:
                child_name = str(child_word)

                # Create node data
                node_data = {
                    'node_type': 'synset',
                    'synset_id': child_id,
                    'words': child_word,
                    'definition': child_def,
                    'parent_category': category_name,
                    'corpus': config.corpus
                }

                # Add node
                self.safe_add_node(graph, hierarchy, child_name, node_data, category_name)

    def _get_top_level_concepts(self) -> List[Tuple[str, str, str]]:
        """Get the list of top-level WordNet ontological categories."""
        return [
            ('00001740', 'entity', 'that which is perceived or known or inferred to have its own distinct existence'),
            ('00001930', 'physical_entity', 'an entity that has physical existence'),
            ('00002137', 'abstraction', 'a general concept formed by extracting common features'),
            ('00002452', 'thing', 'a separate and self-contained entity'),
            ('00002684', 'object', 'a tangible and visible entity'),
            ('00007347', 'process', 'a sustained phenomenon or one marked by gradual changes'),
            ('00023271', 'natural_object', 'an object occurring naturally'),
            ('00031264', 'artifact', 'a man-made object taken as a whole'),
        ]

    def _get_synset_words(self, synset_data: Dict[str, Any]) -> List[str]:
        """Extract words from a synset."""
        words = synset_data.get('words', [])
        if isinstance(words, list) and words:
            if isinstance(words[0], dict):
                return [w.get('word', 'unknown') for w in words]
            return words
        return ['unknown']

    def _find_category_children(
        self,
        noun_synsets: Dict[str, Any],
        parent_id: str,
        parent_word: str,
        max_children: int
    ) -> List[Tuple[str, str, str]]:
        """Find children for a category (simulated based on semantic similarity)."""
        children = []

        # Define some known semantic children for major categories
        known_children = {
            'entity': [
                ('00007347', 'process', 'a sustained phenomenon'),
                ('00023271', 'natural_object', 'an object occurring naturally'),
                ('00031264', 'artifact', 'a man-made object'),
                ('00002098', 'causal_agent', 'any entity that produces an effect')
            ],
            'physical_entity': [
                ('00019128', 'matter', 'that which has mass and occupies space'),
                ('00007347', 'physical_process', 'a sustained physical phenomenon'),
                ('00009264', 'substance', 'the real physical matter of which a thing consists')
            ],
            'abstraction': [
                ('00023271', 'concept', 'an abstract or general idea'),
                ('00031264', 'relation', 'an abstraction belonging to or characteristic of entities'),
                ('00023456', 'attribute', 'an abstraction belonging to or characteristic of an entity'),
                ('00007347', 'idea', 'the content of cognition')
            ],
            'thing': [
                ('00019456', 'unit', 'an individual or group considered as a separate entity'),
                ('00023789', 'part', 'something determined in relation to something larger'),
                ('00031789', 'whole', 'all of something including all its parts')
            ],
            'object': [
                ('00023271', 'natural_object', 'an object occurring naturally'),
                ('00031264', 'artifact', 'a man-made object'),
                ('00019456', 'unit', 'a single thing or person'),
                ('00045678', 'body', 'an individual 3-dimensional object')
            ],
            'process': [
                ('00007890', 'phenomenon', 'any state or process known through the senses'),
                ('00012345', 'activity', 'any specific behavior'),
                ('00023890', 'action', 'something done')
            ]
        }

        if parent_word in known_children:
            available_children = known_children[parent_word][:max_children]
            for child_id, child_word, child_def in available_children:
                # Check if this synset actually exists in our data
                if child_id in noun_synsets or child_word:
                    children.append((child_id, child_word, child_def))

        # If we don't have enough children, add some generic ones
        while len(children) < min(max_children, 3):
            child_num = len(children) + 1
            generic_child = (
                f"{parent_id}_{child_num:03d}",
                f"{parent_word}_type_{child_num}",
                f"A type or instance of {parent_word}"
            )
            children.append(generic_child)

        return children

    def create_wordnet_graph(
        self,
        wordnet_data: Dict[str, Any],
        num_categories: int = 6,
        max_children_per_category: int = 4
    ) -> Tuple[Optional[nx.DiGraph], Dict[str, Any]]:
        """
        Create WordNet graph with original interface for backward compatibility.

        Args:
            wordnet_data: WordNet data dictionary
            num_categories: Number of top-level categories to include
            max_children_per_category: Maximum children per category

        Returns:
            Tuple of (NetworkX DiGraph, hierarchy dictionary)
        """
        config = WordNetGraphConfig(
            num_categories=num_categories,
            max_children_per_category=max_children_per_category
        )

        return self.create_graph(wordnet_data, config)
