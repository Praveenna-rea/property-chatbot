"""
Robust comparison query handler with balanced result allocation
"""
from typing import List, Dict, Tuple
import logging
from .logger import get_logger

logger = get_logger()


class ComparisonHandler:
    """
    Handles multi-entity comparison queries with intelligent result allocation.
    Ensures fair distribution of results across all entities.
    """
    
    def __init__(self):
        self.min_results_per_entity = 3
        self.max_entities = 5
    
    def validate_entities(self, entities: List[str]) -> Tuple[List[str], List[str]]:
        """
        Validate and clean entities, return (valid_entities, warnings).
        
        Args:
            entities: List of entity names to validate
            
        Returns:
            (valid_entities, warnings)
        """
        valid = []
        warnings = []
        seen = set()
        
        for entity in entities:
            if not entity or len(entity) < 2:
                warnings.append(f"Skipped invalid entity: '{entity}' (too short)")
                continue
            
            # Normalize for duplicate detection
            entity_normalized = entity.lower().strip()
            
            if entity_normalized in seen:
                warnings.append(f"Skipped duplicate entity: '{entity}'")
                continue
            
            # Check for common invalid patterns
            if entity_normalized in ['the', 'a', 'an', 'in', 'at', 'near', 'properties', 'property']:
                warnings.append(f"Skipped invalid entity: '{entity}' (common word)")
                continue
            
            seen.add(entity_normalized)
            valid.append(entity)
        
        return valid, warnings
    
    def calculate_allocation(self, total_budget: int, num_entities: int) -> Dict:
        """
        Calculate fair result allocation for multi-entity comparison.
        
        Strategy:
        1. Ensure minimum results per entity (3)
        2. Distribute remaining budget proportionally
        3. Cap at max_entities (5)
        
        Args:
            total_budget: Total number of results requested (top_k)
            num_entities: Number of entities to compare
            
        Returns:
            Dict with allocation strategy
        """
        if num_entities > self.max_entities:
            logger.warning(f"Too many entities ({num_entities}), capping at {self.max_entities}")
            num_entities = self.max_entities
        
        # Minimum allocation
        min_total = self.min_results_per_entity * num_entities
        
        if total_budget < min_total:
            # Budget too small, use minimum
            per_entity = self.min_results_per_entity
            actual_total = min_total
            logger.warning(f"Budget {total_budget} < minimum {min_total}, using {per_entity} per entity")
        else:
            # Fair distribution
            per_entity = max(total_budget // num_entities, self.min_results_per_entity)
            actual_total = per_entity * num_entities
        
        return {
            'per_entity': per_entity,
            'total': actual_total,
            'num_entities': num_entities,
            'min_per_entity': self.min_results_per_entity,
            'budget_exceeded': actual_total > total_budget
        }
    
    def detect_comparison_type(self, query: str) -> Dict:
        """
        Detect type of comparison query and extract comparison intent.
        
        Types:
        - explicit: "compare A and B", "A vs B"
        - implicit: "A or B", "A and B prices"
        - analytical: "which is better A or B"
        - ranking: "rank A, B, C by price"
        
        Returns:
            Dict with comparison_type, intent, confidence
        """
        query_lower = query.lower()
        
        # Explicit comparison keywords
        explicit_patterns = [
            'compare', 'comparison', 'versus', 'vs', 'vs.', 
            'compared to', 'compare with', 'difference between'
        ]
        
        # Implicit comparison patterns
        implicit_patterns = [
            ' or ', ' and ', 'between', 'which', 'what are'
        ]
        
        # Analytical comparison patterns
        analytical_patterns = [
            'which is better', 'which is cheaper', 'which is more expensive',
            'which has better', 'which area', 'which district',
            'best between', 'better option'
        ]
        
        # Ranking patterns
        ranking_patterns = [
            'rank', 'ranking', 'order by', 'sort by', 'top', 'best', 'worst'
        ]
        
        # Check patterns
        if any(p in query_lower for p in explicit_patterns):
            return {
                'comparison_type': 'explicit',
                'intent': 'direct_comparison',
                'confidence': 0.95,
                'requires_balanced_results': True
            }
        
        if any(p in query_lower for p in analytical_patterns):
            return {
                'comparison_type': 'analytical',
                'intent': 'analytical_comparison',
                'confidence': 0.90,
                'requires_balanced_results': True
            }
        
        if any(p in query_lower for p in ranking_patterns):
            return {
                'comparison_type': 'ranking',
                'intent': 'ranking_comparison',
                'confidence': 0.85,
                'requires_balanced_results': True
            }
        
        if any(p in query_lower for p in implicit_patterns):
            # Lower confidence for implicit
            return {
                'comparison_type': 'implicit',
                'intent': 'implicit_comparison',
                'confidence': 0.70,
                'requires_balanced_results': True
            }
        
        return {
            'comparison_type': 'none',
            'intent': 'single_entity',
            'confidence': 0.0,
            'requires_balanced_results': False
        }
    
    def merge_results(self, entity_results: List[Dict], strategy: str = 'interleave') -> List[Dict]:
        """
        Merge results from multiple entity searches.
        
        Strategies:
        - interleave: Alternate between entities (A1, B1, C1, A2, B2, C2, ...)
        - sequential: All from A, then all from B, then all from C
        - balanced: Ensure equal representation
        
        Args:
            entity_results: List of dicts with {'entity': str, 'projects': List}
            strategy: Merge strategy
            
        Returns:
            Merged list of projects
        """
        if strategy == 'interleave':
            merged = []
            max_len = max(len(er['projects']) for er in entity_results)
            
            for i in range(max_len):
                for er in entity_results:
                    if i < len(er['projects']):
                        project = er['projects'][i]
                        # Tag with source entity for tracking
                        project['_source_entity'] = er['entity']
                        merged.append(project)
            
            return merged
        
        elif strategy == 'sequential':
            merged = []
            for er in entity_results:
                for project in er['projects']:
                    project['_source_entity'] = er['entity']
                    merged.append(project)
            return merged
        
        elif strategy == 'balanced':
            # Ensure equal representation from each entity
            min_len = min(len(er['projects']) for er in entity_results)
            merged = []
            
            for i in range(min_len):
                for er in entity_results:
                    project = er['projects'][i]
                    project['_source_entity'] = er['entity']
                    merged.append(project)
            
            return merged
        
        else:
            raise ValueError(f"Unknown merge strategy: {strategy}")
    
    def add_comparison_metadata(self, projects: List[Dict], entities: List[str]) -> List[Dict]:
        """
        Add comparison-specific metadata to projects.
        
        Adds:
        - entity_group: Which entity this project belongs to
        - comparison_rank: Rank within its entity group
        - is_comparison_result: Flag for comparison queries
        
        Args:
            projects: List of project dicts
            entities: List of entity names
            
        Returns:
            Projects with added metadata
        """
        # Group by source entity
        entity_groups = {entity: [] for entity in entities}
        
        for project in projects:
            source = project.get('_source_entity')
            if source in entity_groups:
                entity_groups[source].append(project)
        
        # Add metadata
        for entity, group_projects in entity_groups.items():
            for rank, project in enumerate(group_projects, 1):
                project['entity_group'] = entity
                project['comparison_rank'] = rank
                project['is_comparison_result'] = True
        
        return projects
