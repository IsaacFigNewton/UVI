"""
PropBank-specific implementation of the GraphBuilderPipeline.

This module implements a PropBank graph builder using the unified pipeline pattern,
handling predicates, rolesets, roles, examples, and aliases.
"""

import networkx as nx
from typing import Dict, Any, List, Optional, Tuple

from .GraphBuilderPipeline import GraphBuilderPipeline, GraphConfig
from .UnifiedDataProcessor import UnifiedDataProcessor
from .NodeFactory import NodeFactory
from .DataValidator import DataValidationError


class PropBankGraphConfig(GraphConfig):
    """PropBank-specific configuration."""

    def __init__(
        self,
        num_predicates: int = 6,
        max_rolesets_per_predicate: int = 2,
        max_roles_per_roleset: int = 3,
        max_examples_per_roleset: int = 2,
        include_aliases: bool = True,
        **kwargs
    ):
        """
        Initialize PropBank configuration.

        Args:
            num_predicates: Maximum number of predicates to include
            max_rolesets_per_predicate: Maximum rolesets per predicate
            max_roles_per_roleset: Maximum roles per roleset
            max_examples_per_roleset: Maximum examples per roleset
            include_aliases: Whether to include alias nodes
            **kwargs: Additional parameters
        """
        super().__init__(
            corpus="propbank",
            num_nodes=num_predicates,
            max_children_per_node=max_rolesets_per_predicate,
            **kwargs
        )
        self.num_predicates = num_predicates
        self.max_rolesets_per_predicate = max_rolesets_per_predicate
        self.max_roles_per_roleset = max_roles_per_roleset
        self.max_examples_per_roleset = max_examples_per_roleset
        self.include_aliases = include_aliases


class PropBankPipeline(GraphBuilderPipeline):
    """PropBank implementation of the graph builder pipeline."""

    def __init__(self, node_factory: Optional[NodeFactory] = None):
        """Initialize the PropBank pipeline."""
        super().__init__(node_factory)
        self.data_processor = UnifiedDataProcessor()

    def validate_input_data(self, data: Dict[str, Any]) -> bool:
        """Validate PropBank data structure."""
        predicates_data = data.get('predicates', {})
        return predicates_data and isinstance(predicates_data, dict) and len(predicates_data) > 0

    def select_data(self, data: Dict[str, Any], config: PropBankGraphConfig) -> List[Dict[str, Any]]:
        """Select predicates with rolesets for processing."""
        predicates_data = self.data_validator.safe_get(data, 'predicates', default={})

        # Select predicates that have rolesets
        selected_predicates = self.data_processor.select_items_with_content(
            predicates_data,
            max_items=config.num_predicates,
            content_path='rolesets',
            min_content_count=1,
            fallback_to_any=True
        )

        # Convert to list of dictionaries with names included
        predicate_list = []
        for predicate_name, predicate_data in selected_predicates:
            predicate_dict = predicate_data.copy()
            predicate_dict['lemma'] = predicate_data.get('lemma', predicate_name)
            predicate_dict['name'] = predicate_name
            predicate_list.append(predicate_dict)

        return predicate_list

    def add_primary_nodes(
        self,
        graph: nx.DiGraph,
        hierarchy: Dict[str, Any],
        selected_data: List[Dict[str, Any]],
        config: PropBankGraphConfig
    ) -> List[str]:
        """Add predicate nodes as primary nodes."""
        primary_nodes = []

        for predicate_data in selected_data:
            predicate_name = predicate_data.get('name', '')

            # Create node data
            node_data = {
                'node_type': 'predicate',
                'lemma': predicate_data.get('lemma', predicate_name),
                'rolesets': len(predicate_data.get('rolesets', [])),
                'aliases': len(predicate_data.get('aliases', [])),
                'corpus': config.corpus
            }

            # Add node using safe method
            if self.safe_add_node(graph, hierarchy, predicate_name, node_data):
                primary_nodes.append(predicate_name)

        return primary_nodes

    def add_child_nodes(
        self,
        graph: nx.DiGraph,
        hierarchy: Dict[str, Any],
        selected_data: List[Dict[str, Any]],
        primary_nodes: List[str],
        config: PropBankGraphConfig
    ) -> None:
        """Add child nodes (rolesets, roles, examples, aliases) for each predicate."""
        for i, predicate_data in enumerate(selected_data):
            if i >= len(primary_nodes):
                break

            predicate_name = primary_nodes[i]

            # Add rolesets
            rolesets_added = self._add_rolesets(
                graph, hierarchy, predicate_name, predicate_data, config
            )

            # Add roles for each roleset
            self._add_roles(
                graph, hierarchy, predicate_data, rolesets_added, config
            )

            # Add examples for each roleset
            self._add_examples(
                graph, hierarchy, predicate_data, rolesets_added, config
            )

            # Add aliases if enabled
            if config.include_aliases:
                self._add_aliases(
                    graph, hierarchy, predicate_name, predicate_data, config
                )

    def _add_rolesets(
        self,
        graph: nx.DiGraph,
        hierarchy: Dict[str, Any],
        predicate_name: str,
        predicate_data: Dict[str, Any],
        config: PropBankGraphConfig
    ) -> List[Tuple[str, Dict[str, Any]]]:
        """Add roleset nodes for a predicate."""
        rolesets_added = []
        rolesets = predicate_data.get('rolesets', [])

        if not rolesets or isinstance(rolesets, slice):
            return rolesets_added

        # Safely slice rolesets
        try:
            rs_slice = self.data_processor.safe_slice_data(
                rolesets, config.max_rolesets_per_predicate
            )

            for i, roleset in enumerate(rs_slice):
                if isinstance(roleset, (slice, type(None))):
                    continue

                if isinstance(roleset, dict):
                    rs_id = roleset.get('id', f'{predicate_name}.{i:02d}')
                    rs_name = roleset.get('name', f'roleset_{i}')
                    rs_note = roleset.get('note', '')
                else:
                    rs_id = f'{predicate_name}.{i:02d}'
                    rs_name = str(roleset)
                    rs_note = ''

                # Create node data
                node_data = {
                    'node_type': 'roleset',
                    'id': rs_id,
                    'name': rs_name,
                    'note': rs_note,
                    'predicate': predicate_name,
                    'corpus': config.corpus
                }

                # Add node
                if self.safe_add_node(graph, hierarchy, rs_id, node_data, predicate_name):
                    rolesets_added.append((rs_id, roleset if isinstance(roleset, dict) else {}))

        except Exception as e:
            print(f"Warning: Could not process rolesets for {predicate_name}: {e}")

        return rolesets_added

    def _add_roles(
        self,
        graph: nx.DiGraph,
        hierarchy: Dict[str, Any],
        predicate_data: Dict[str, Any],
        rolesets_added: List[Tuple[str, Dict[str, Any]]],
        config: PropBankGraphConfig
    ) -> None:
        """Add role nodes for rolesets."""
        predicate_name = predicate_data.get('name', '')

        for rs_id, roleset_data in rolesets_added:
            roles = roleset_data.get('roles', [])

            if not roles or isinstance(roles, slice):
                continue

            try:
                role_slice = self.data_processor.safe_slice_data(
                    roles, config.max_roles_per_roleset
                )

                for j, role in enumerate(role_slice):
                    if isinstance(role, (slice, type(None))):
                        continue

                    if isinstance(role, dict):
                        role_number = role.get('number', str(j))
                        role_description = role.get('description', f'role_{j}')
                        role_function = role.get('function', '')
                    else:
                        role_number = str(j)
                        role_description = str(role)
                        role_function = ''

                    # Create unique node name
                    role_node_name = f"Arg{role_number}@{rs_id}"

                    # Create node data
                    node_data = {
                        'node_type': 'role',
                        'name': f"Arg{role_number}",
                        'role_number': role_number,
                        'description': role_description,
                        'function': role_function,
                        'predicate': predicate_name,
                        'corpus': config.corpus
                    }

                    # Add node
                    self.safe_add_node(graph, hierarchy, role_node_name, node_data, rs_id)

            except Exception as e:
                print(f"Warning: Could not process roles for {rs_id}: {e}")

    def _add_examples(
        self,
        graph: nx.DiGraph,
        hierarchy: Dict[str, Any],
        predicate_data: Dict[str, Any],
        rolesets_added: List[Tuple[str, Dict[str, Any]]],
        config: PropBankGraphConfig
    ) -> None:
        """Add example nodes for rolesets."""
        for rs_id, roleset_data in rolesets_added:
            examples = roleset_data.get('examples', [])

            if not examples or isinstance(examples, slice):
                continue

            try:
                ex_slice = self.data_processor.safe_slice_data(
                    examples, config.max_examples_per_roleset
                )

                for j, example in enumerate(ex_slice):
                    if isinstance(example, (slice, type(None))):
                        continue

                    if isinstance(example, dict):
                        ex_name = example.get('name', f'example_{j}')
                        ex_text = example.get('text', '')
                        ex_arguments = example.get('arguments', [])
                    else:
                        ex_name = f'example_{j}'
                        ex_text = str(example)
                        ex_arguments = []

                    # Create unique node name
                    ex_node_name = f"{ex_name}#{rs_id}"

                    # Create node data
                    node_data = {
                        'node_type': 'example',
                        'name': ex_name,
                        'text': ex_text,
                        'arguments': len(ex_arguments) if isinstance(ex_arguments, list) else 0,
                        'roleset': rs_id,
                        'corpus': config.corpus
                    }

                    # Add node
                    self.safe_add_node(graph, hierarchy, ex_node_name, node_data, rs_id)

            except Exception as e:
                print(f"Warning: Could not process examples for {rs_id}: {e}")

    def _add_aliases(
        self,
        graph: nx.DiGraph,
        hierarchy: Dict[str, Any],
        predicate_name: str,
        predicate_data: Dict[str, Any],
        config: PropBankGraphConfig
    ) -> None:
        """Add alias nodes for a predicate."""
        aliases = predicate_data.get('aliases', [])

        if not aliases or isinstance(aliases, slice):
            return

        try:
            # Limit to 3 aliases per predicate
            alias_slice = self.data_processor.safe_slice_data(aliases, 3)

            for i, alias in enumerate(alias_slice):
                if isinstance(alias, (slice, type(None))):
                    continue

                if isinstance(alias, dict):
                    alias_name = alias.get('name', f'alias_{i}')
                    alias_pos = alias.get('pos', 'Unknown')
                else:
                    alias_name = str(alias)
                    alias_pos = 'Unknown'

                # Create unique node name
                alias_node_name = f"{alias_name}~{predicate_name}"

                # Create node data
                node_data = {
                    'node_type': 'alias',
                    'name': alias_name,
                    'pos': alias_pos,
                    'predicate': predicate_name,
                    'corpus': config.corpus
                }

                # Add node
                self.safe_add_node(graph, hierarchy, alias_node_name, node_data, predicate_name)

        except Exception as e:
            print(f"Warning: Could not process aliases for {predicate_name}: {e}")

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
        Create PropBank graph with original interface for backward compatibility.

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
        config = PropBankGraphConfig(
            num_predicates=num_predicates,
            max_rolesets_per_predicate=max_rolesets_per_predicate,
            max_roles_per_roleset=max_roles_per_roleset,
            max_examples_per_roleset=max_examples_per_roleset,
            include_aliases=include_aliases
        )

        return self.create_graph(propbank_data, config)
