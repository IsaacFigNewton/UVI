"""
Graph construction utilities for UVI.

This module provides classes and utilities for building graphs from corpus data.
Includes both legacy builders and new unified pipeline architecture.
"""

# Legacy builder classes (now use pipelines internally)
from .GraphBuilder import GraphBuilder
from .FrameNetGraphBuilder import FrameNetGraphBuilder
from .WordNetGraphBuilder import WordNetGraphBuilder
from .PropBankGraphBuilder import PropBankGraphBuilder
from .VerbNetGraphBuilder import VerbNetGraphBuilder

# New pipeline architecture
from .GraphBuilderPipeline import GraphBuilderPipeline, GraphConfig
from .FrameNetPipeline import FrameNetPipeline, FrameNetGraphConfig
from .PropBankPipeline import PropBankPipeline, PropBankGraphConfig
from .VerbNetPipeline import VerbNetPipeline, VerbNetGraphConfig
from .WordNetPipeline import WordNetPipeline, WordNetGraphConfig

# Data processing and validation
from .UnifiedDataProcessor import UnifiedDataProcessor
from .DataValidator import DataValidator, DataValidationError

# Node processing
from .BaseNodeProcessor import BaseNodeProcessor
from .NodeFactory import (
    NodeFactory,
    FrameNodeProcessor,
    LexicalUnitNodeProcessor,
    FrameElementNodeProcessor,
    PredicateNodeProcessor,
    RolesetNodeProcessor,
    VerbClassNodeProcessor,
    SynsetNodeProcessor,
    default_node_factory
)

__all__ = [
    # Legacy builders
    'GraphBuilder',
    'FrameNetGraphBuilder',
    'WordNetGraphBuilder',
    'PropBankGraphBuilder',
    'VerbNetGraphBuilder',

    # Pipeline architecture
    'GraphBuilderPipeline',
    'GraphConfig',
    'FrameNetPipeline',
    'FrameNetGraphConfig',
    'PropBankPipeline',
    'PropBankGraphConfig',
    'VerbNetPipeline',
    'VerbNetGraphConfig',
    'WordNetPipeline',
    'WordNetGraphConfig',

    # Data processing
    'UnifiedDataProcessor',
    'DataValidator',
    'DataValidationError',

    # Node processing
    'BaseNodeProcessor',
    'NodeFactory',
    'FrameNodeProcessor',
    'LexicalUnitNodeProcessor',
    'FrameElementNodeProcessor',
    'PredicateNodeProcessor',
    'RolesetNodeProcessor',
    'VerbClassNodeProcessor',
    'SynsetNodeProcessor',
    'default_node_factory'
]