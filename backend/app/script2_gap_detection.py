"""
Script 2: Gap Detection
Compares tickets with Knowledge Base using similarity threshold.
Marks tickets with gaps and saves them to vector DB with gap_flag = true.
"""

import asyncio
import time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from .logging_config import get_logger
from .database_schema import DatabaseManager, CollectionName
from .rag import get_qdrant, embed_doc
from .config import settings

logger = get_logger(__name__)


@dataclass
class GapTicket:
    """Ticket identified as having a knowledge gap."""
    ticket_id: str
    subject: str
    description: str
    category: Optional[str]
    priority: str
    similarity_score: float
    best_match_title: Optional[str]
    gap_identified_at: int


@dataclass
class GapDetectionResult:
    """Result of gap detection operation."""
    success: bool
    total_tickets_analyzed: int
    gap_tickets_found: int
    similarity_threshold: float
    duration_seconds: float
    errors: List[str]
    analysis_id: str


class GapDetectionManager:
    """Manages gap detection between tickets and knowledge base."""
    
    def __init__(self, similarity_threshold: float = 0.75):
        self.db_manager = DatabaseManager()
        self.similarity_threshold = similarity_threshold
        self.qdrant_client = get_qdrant()
        
    async def run_gap_detection(self) -> GapDetectionResult:
        """
        Run complete gap detection analysis.
        
        Returns:
            GapDetectionResult with detailed analysis information
        """
        analysis_id = f"gap_analysis_{int(time.time())}"
        start_time = time.time()
        
        logger.info(f"🔍 Starting Script 2: Gap Detection [{analysis_id}]")
        logger.info(f"📊 Using similarity threshold: {self.similarity_threshold}")
        
        try:
            # Step 1: Get all tickets from database
            logger.info(f"🎫 [{analysis_id}] Fetching all tickets from database...")
            tickets = await self._get_all_tickets()
            logger.info(f"📊 [{analysis_id}] Found {len(tickets)} tickets to analyze")
            
            # Step 2: Analyze each ticket for knowledge gaps
            logger.info(f"🔍 [{analysis_id}] Starting gap analysis...")
            gap_tickets = []
            
            for i, ticket in enumerate(tickets, 1):
                if i % 100 == 0:
                    logger.info(f"📈 [{analysis_id}] Analyzed {i}/{len(tickets)} tickets...")
                
                gap_ticket = await self._analyze_ticket_for_gaps(ticket)
                if gap_ticket:
                    gap_tickets.append(gap_ticket)
            
            # Step 3: Save gap tickets to vector database
            logger.info(f"💾 [{analysis_id}] Saving {len(gap_tickets)} gap tickets to vector DB...")
            await self._save_gap_tickets_to_db(gap_tickets, analysis_id)
            
            # Calculate duration
            duration = time.time() - start_time
            
            # Create result
            result = GapDetectionResult(
                success=True,
                total_tickets_analyzed=len(tickets),
                gap_tickets_found=len(gap_tickets),
                similarity_threshold=self.similarity_threshold,
                duration_seconds=duration,
                errors=[],
                analysis_id=analysis_id
            )
            
            logger.info(f"✅ [{analysis_id}] Script 2 completed successfully:")
            logger.info(f"   📊 Tickets analyzed: {result.total_tickets_analyzed}")
            logger.info(f"   🚨 Gaps found: {result.gap_tickets_found}")
            logger.info(f"   📈 Gap rate: {(result.gap_tickets_found/result.total_tickets_analyzed)*100:.1f}%")
            logger.info(f"   ⏱️ Duration: {duration:.2f}s")
            
            # Analysis metadata storage skipped (not essential for core functionality)
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)
            
            logger.error(f"❌ [{analysis_id}] Script 2 failed after {duration:.2f}s: {error_msg}")
            
            return GapDetectionResult(
                success=False,
                total_tickets_analyzed=0,
                gap_tickets_found=0,
                similarity_threshold=self.similarity_threshold,
                duration_seconds=duration,
                errors=[error_msg],
                analysis_id=analysis_id
            )
    
    async def _get_all_tickets(self) -> List[Dict[str, Any]]:
        """Get all tickets from the database."""
        try:
            client = self.db_manager.client
            
            # Scroll through all tickets
            tickets = []
            scroll_result = client.scroll(
                collection_name=CollectionName.TICKETS.value,
                limit=10000,  # Get all tickets
                with_payload=True,
                with_vectors=False
            )
            
            for point in scroll_result[0]:
                if point.payload:
                    tickets.append({
                        'ticket_id': point.payload.get('ticket_id'),
                        'subject': point.payload.get('subject', ''),
                        'description': point.payload.get('description', ''),
                        'category': point.payload.get('category'),
                        'priority': point.payload.get('priority', 'normal'),
                        'created_at': point.payload.get('created_at'),
                        'status': point.payload.get('status', 'open')
                    })
            
            return tickets
            
        except Exception as e:
            logger.error(f"❌ Failed to fetch tickets: {e}")
            raise
    
    async def _analyze_ticket_for_gaps(self, ticket: Dict[str, Any]) -> Optional[GapTicket]:
        """
        Analyze a single ticket to determine if it has a knowledge gap.
        
        Args:
            ticket: Ticket data
            
        Returns:
            GapTicket if gap found, None otherwise
        """
        try:
            ticket_id = ticket['ticket_id']
            subject = ticket['subject']
            description = ticket.get('description', '')
            
            # Create search query from ticket
            search_query = f"{subject} {description}".strip()
            
            if not search_query:
                return None
            
            # Search knowledge base for similar content
            similarity_score, best_match = await self._search_knowledge_base(search_query)
            
            # Check if similarity is below threshold (indicating a gap)
            if similarity_score < self.similarity_threshold:
                logger.debug(f"🚨 Gap found in ticket {ticket_id}: similarity {similarity_score:.3f} < {self.similarity_threshold}")
                
                return GapTicket(
                    ticket_id=ticket_id,
                    subject=subject,
                    description=description,
                    category=ticket.get('category'),
                    priority=ticket.get('priority', 'normal'),
                    similarity_score=similarity_score,
                    best_match_title=best_match.get('title') if best_match else None,
                    gap_identified_at=int(time.time())
                )
            
            return None
            
        except Exception as e:
            logger.warning(f"⚠️ Failed to analyze ticket {ticket.get('ticket_id', 'unknown')}: {e}")
            return None
    
    async def _search_knowledge_base(self, query: str) -> Tuple[float, Optional[Dict]]:
        """
        Search knowledge base for similar content.
        
        Args:
            query: Search query
            
        Returns:
            Tuple of (similarity_score, best_match_data)
        """
        try:
            # Generate query vector from text
            from .rag import embed_doc
            query_vector = embed_doc(query)
            
            # Search in kb_chunks collection (the actual KB collection)
            search_results = self.qdrant_client.search(
                collection_name="kb_chunks",  # Correct KB collection name
                query_vector=query_vector,
                limit=1,
                with_payload=True
            )
            
            if search_results:
                best_match = search_results[0]
                similarity_score = best_match.score
                match_data = {
                    'title': best_match.payload.get('title', 'Unknown'),
                    'url': best_match.payload.get('url', ''),
                    'content': best_match.payload.get('content', ''),
                    'score': similarity_score
                }
                return similarity_score, match_data
            
            return 0.0, None
            
        except Exception as e:
            logger.warning(f"⚠️ Knowledge base search failed: {e}")
            return 0.0, None
    
    async def _save_gap_tickets_to_db(self, gap_tickets: List[GapTicket], analysis_id: str):
        """Save identified gap tickets to vector database."""
        try:
            if not gap_tickets:
                logger.info("📭 No gap tickets to save")
                return
            
            # Prepare points for Qdrant
            points = []
            for gap_ticket in gap_tickets:
                # Create embedding for the ticket content
                content = f"{gap_ticket.subject} {gap_ticket.description}".strip()
                
                # Generate proper UUID for point ID
                import uuid
                point_id = str(uuid.uuid4())
                
                point_data = {
                    "id": point_id,
                    "payload": {
                        "ticket_id": gap_ticket.ticket_id,
                        "subject": gap_ticket.subject,
                        "description": gap_ticket.description,
                        "category": gap_ticket.category,
                        "priority": gap_ticket.priority,
                        "similarity_score": gap_ticket.similarity_score,
                        "best_match_title": gap_ticket.best_match_title,
                        "gap_identified_at": gap_ticket.gap_identified_at,
                        "gap_flag": True,  # Key flag indicating this is a gap
                        "analysis_id": analysis_id,
                        "content": content,
                        "needs_kb_article": True,
                        "script": "gap_detection"
                    }
                }
                
                # Add vector - skip points that can't be embedded
                try:
                    vector = embed_doc(content)
                    point_data["vector"] = vector
                    points.append(point_data)
                except Exception as e:
                    logger.warning(f"⚠️ Failed to embed content for ticket {gap_ticket.ticket_id}: {e}")
                    logger.warning(f"⚠️ Skipping ticket {gap_ticket.ticket_id} due to embedding failure")
                    # Skip this point entirely - don't add it to points list
            
            # Store in gap_tickets collection
            client = self.db_manager.client
            client.upsert(
                collection_name="gap_tickets",
                points=points
            )
            
            logger.info(f"✅ Saved {len(gap_tickets)} gap tickets to vector database")
            
        except Exception as e:
            logger.error(f"❌ Failed to save gap tickets: {e}")
            raise
    
    async def _store_analysis_metadata(self, result: GapDetectionResult):
        """Store gap analysis metadata for tracking."""
        try:
            metadata = {
                'analysis_id': result.analysis_id,
                'timestamp': int(time.time()),
                'success': result.success,
                'total_tickets_analyzed': result.total_tickets_analyzed,
                'gap_tickets_found': result.gap_tickets_found,
                'similarity_threshold': result.similarity_threshold,
                'duration_seconds': result.duration_seconds,
                'gap_rate_percentage': (result.gap_tickets_found / result.total_tickets_analyzed * 100) if result.total_tickets_analyzed > 0 else 0,
                'errors': result.errors,
                'script': 'gap_detection'
            }
            
            # Store in gap_analysis_metadata collection
            client = self.db_manager.client
            client.upsert(
                collection_name="gap_analysis_metadata",
                points=[{
                    "id": result.analysis_id,
                    "payload": metadata
                }]
            )
            
            logger.info(f"📝 Gap analysis metadata stored for {result.analysis_id}")
            
        except Exception as e:
            logger.warning(f"⚠️ Failed to store analysis metadata: {e}")
    
    async def get_gap_tickets(self, limit: int = 100) -> List[GapTicket]:
        """Get gap tickets from database."""
        try:
            client = self.db_manager.client
            
            # Get gap tickets
            result = client.scroll(
                collection_name="gap_tickets",
                scroll_filter={
                    "must": [{"key": "gap_flag", "match": {"value": True}}]
                },
                limit=limit,
                with_payload=True,
                with_vectors=False
            )
            
            gap_tickets = []
            for point in result[0]:
                payload = point.payload
                gap_tickets.append(GapTicket(
                    ticket_id=payload.get('ticket_id'),
                    subject=payload.get('subject'),
                    description=payload.get('description'),
                    category=payload.get('category'),
                    priority=payload.get('priority'),
                    similarity_score=payload.get('similarity_score', 0.0),
                    best_match_title=payload.get('best_match_title'),
                    gap_identified_at=payload.get('gap_identified_at')
                ))
            
            return gap_tickets
            
        except Exception as e:
            logger.error(f"❌ Failed to get gap tickets: {e}")
            return []


# Convenience function for API usage
async def run_gap_detection(similarity_threshold: float = 0.75) -> GapDetectionResult:
    """Run gap detection and return results."""
    gap_manager = GapDetectionManager(similarity_threshold)
    return await gap_manager.run_gap_detection()


# Main execution for testing
if __name__ == "__main__":
    async def main():
        result = await run_gap_detection()
        print(f"Gap detection completed: {result}")
    
    asyncio.run(main())
