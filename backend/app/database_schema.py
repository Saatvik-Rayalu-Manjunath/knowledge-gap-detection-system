"""
Clean database schema for Knowledge Gap Detection system.
Defines only the essential Qdrant collections for the 3-script workflow.
"""

import os
import time
import uuid
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct, Filter, FieldCondition, 
    MatchValue, PayloadSchemaType, CreateCollection, CollectionInfo
)

from .config import settings
from .logging_config import get_logger, log_performance

logger = get_logger(__name__)


class CollectionName(Enum):
    """Essential Qdrant collections for the 3-script workflow."""
    # Script 1: Zendesk Sync
    KB_CHUNKS = "kb_chunks"
    TICKETS = "tickets"
    
    # Script 2: Gap Detection
    GAP_ANALYSIS = "gap_analysis"
    GAP_TICKETS = "gap_tickets"
    
    # Script 3: LLM Generation
    GENERATED_KB_ARTICLES = "generated_kb_articles"


@dataclass
class GapAnalysis:
    """Knowledge gap analysis schema."""
    analysis_id: str
    category: str
    ticket_count: int
    kb_coverage: float
    gap_score: float
    analyzed_at: int
    priority: str  # "high", "medium", "low"
    recommended_actions: List[str]
    related_tickets: List[str]


class DatabaseManager:
    """Clean database manager for essential collections only."""
    
    def __init__(self, qdrant_client: Optional[QdrantClient] = None):
        self.client = qdrant_client or QdrantClient(url=settings.QDRANT_URL)
        self.vector_size = None
        
    @log_performance(logger)
    async def initialize_collections(self) -> Dict[str, bool]:
        """
        Initialize only the essential collections for the 3-script workflow.
        
        Returns:
            Dict mapping collection names to creation status (True if created, False if existed)
        """
        logger.info("Initializing essential database collections")
        
        # Get vector size from embeddings model
        if self.vector_size is None:
            from .rag import get_embedder
            self.vector_size = get_embedder().get_sentence_embedding_dimension()
            logger.info(f"Vector dimension: {self.vector_size}")
        
        existing_collections = {c.name for c in self.client.get_collections().collections}
        created_collections = {}
        
        # Essential collection configurations
        collections_config = {
            # Script 1: Zendesk Sync Collections
            CollectionName.KB_CHUNKS.value: {
                "vectors_config": VectorParams(size=self.vector_size, distance=Distance.COSINE),
                "payload_schema": {
                    "title": PayloadSchemaType.KEYWORD,
                    "article_id": PayloadSchemaType.KEYWORD,
                    "product": PayloadSchemaType.KEYWORD,
                    "component": PayloadSchemaType.KEYWORD,
                    "updated_at": PayloadSchemaType.INTEGER
                }
            },
            CollectionName.TICKETS.value: {
                "vectors_config": VectorParams(size=self.vector_size, distance=Distance.COSINE),
                "payload_schema": {
                    "ticket_id": PayloadSchemaType.KEYWORD,
                    "subject": PayloadSchemaType.KEYWORD,
                    "status": PayloadSchemaType.KEYWORD,
                    "priority": PayloadSchemaType.KEYWORD,
                    "created_at": PayloadSchemaType.INTEGER,
                    "updated_at": PayloadSchemaType.INTEGER
                }
            },
            
            # Script 2: Gap Detection Collections
            CollectionName.GAP_ANALYSIS.value: {
                "vectors_config": VectorParams(size=self.vector_size, distance=Distance.COSINE),
                "payload_schema": {
                    "analysis_id": PayloadSchemaType.KEYWORD,
                    "category": PayloadSchemaType.KEYWORD,
                    "priority": PayloadSchemaType.KEYWORD,
                    "gap_score": PayloadSchemaType.FLOAT,
                    "analyzed_at": PayloadSchemaType.INTEGER
                }
            },
            CollectionName.GAP_TICKETS.value: {
                "vectors_config": VectorParams(size=self.vector_size, distance=Distance.COSINE),
                "payload_schema": {
                    "ticket_id": PayloadSchemaType.KEYWORD,
                    "subject": PayloadSchemaType.KEYWORD,
                    "category": PayloadSchemaType.KEYWORD,
                    "priority": PayloadSchemaType.KEYWORD,
                    "similarity_score": PayloadSchemaType.FLOAT,
                    "gap_flag": PayloadSchemaType.KEYWORD,
                    "needs_kb_article": PayloadSchemaType.KEYWORD,
                    "analysis_id": PayloadSchemaType.KEYWORD
                }
            },
            
            # Script 3: LLM Generation Collections
            CollectionName.GENERATED_KB_ARTICLES.value: {
                "vectors_config": VectorParams(size=self.vector_size, distance=Distance.COSINE),
                "payload_schema": {
                    "title": PayloadSchemaType.KEYWORD,
                    "category": PayloadSchemaType.KEYWORD,
                    "source_ticket_id": PayloadSchemaType.KEYWORD,
                    "generation_id": PayloadSchemaType.KEYWORD,
                    "confidence_score": PayloadSchemaType.FLOAT,
                    "generated_at": PayloadSchemaType.INTEGER,
                    "status": PayloadSchemaType.KEYWORD,
                    "needs_review": PayloadSchemaType.KEYWORD
                }
            }
        }
        
        # Create collections
        for collection_name, config in collections_config.items():
            if collection_name not in existing_collections:
                try:
                    # Remove payload_schema as it's not supported in create_collection
                    collection_config = {k: v for k, v in config.items() if k != "payload_schema"}
                    self.client.create_collection(
                        collection_name=collection_name,
                        **collection_config
                    )
                    created_collections[collection_name] = True
                    logger.info(f"Created collection: {collection_name}")
                except Exception as e:
                    logger.error(f"Failed to create collection {collection_name}: {e}")
                    created_collections[collection_name] = False
            else:
                created_collections[collection_name] = False
                logger.debug(f"Collection already exists: {collection_name}")
        
        logger.info(f"Essential collection initialization completed. Created: {sum(created_collections.values())}")
        return created_collections
    
    @log_performance(logger)
    def store_gap_analysis(self, analysis: GapAnalysis) -> str:
        """Store gap analysis result."""
        try:
            from .rag import embed_doc
            
            # Create searchable content
            content = f"gap analysis {analysis.category} score {analysis.gap_score} priority {analysis.priority}"
            vector = embed_doc(content)
            
            point = PointStruct(
                id=analysis.analysis_id,
                vector=vector,
                payload=asdict(analysis)
            )
            
            self.client.upsert(
                collection_name=CollectionName.GAP_ANALYSIS.value,
                points=[point]
            )
            
            logger.info(f"Stored gap analysis: {analysis.analysis_id}")
            return analysis.analysis_id
            
        except Exception as e:
            logger.error(f"Failed to store gap analysis: {e}", exc_info=True)
            raise
    
    def get_collection_info(self) -> Dict[str, CollectionInfo]:
        """Get information about all collections."""
        try:
            collections = self.client.get_collections().collections
            return {c.name: self.client.get_collection(c.name) for c in collections}
        except Exception as e:
            logger.error(f"Failed to get collection info: {e}", exc_info=True)
            return {}


# Global database manager instance
db_manager = DatabaseManager()