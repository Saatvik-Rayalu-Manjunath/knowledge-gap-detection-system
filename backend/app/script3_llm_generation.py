"""
Script 3: LLM Content Generation
For tickets with gap_flag = true, uses RunPod LLM to generate:
1. Meaningful title
2. Complete content
3. Category classification
All from a single comprehensive prompt.
"""

import asyncio
import json
import time
import uuid
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from .logging_config import get_logger
from .database_schema import DatabaseManager, CollectionName
from .script2_gap_detection import GapTicket, GapDetectionManager
from .runpod_client import invoke as runpod_invoke
from .rag import embed_doc
from .config import settings

logger = get_logger(__name__)


@dataclass
class GeneratedKBArticle:
    """Generated knowledge base article."""
    title: str
    content: str
    category: str
    source_ticket_id: str
    confidence_score: float
    generated_at: int
    generation_id: str


@dataclass
class LLMGenerationResult:
    """Result of LLM content generation operation."""
    success: bool
    gap_tickets_processed: int
    kb_articles_generated: int
    duration_seconds: float
    errors: List[str]
    generation_id: str
    articles: List[GeneratedKBArticle]


class LLMContentGenerator:
    """Generates KB content using LLM for gap tickets."""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.gap_manager = GapDetectionManager()
        
    async def run_llm_generation(self) -> LLMGenerationResult:
        """
        Run LLM content generation for all gap tickets.
        
        Returns:
            LLMGenerationResult with detailed generation information
        """
        generation_id = f"llm_gen_{int(time.time())}"
        start_time = time.time()
        
        logger.info(f"🤖 Starting Script 3: LLM Content Generation [{generation_id}]")
        
        try:
            # Step 1: Get all gap tickets (gap_flag = true)
            logger.info(f"🎫 [{generation_id}] Fetching gap tickets from database...")
            gap_tickets = await self._get_gap_tickets()
            logger.info(f"📊 [{generation_id}] Found {len(gap_tickets)} gap tickets to process")
            
            if not gap_tickets:
                logger.info(f"📭 [{generation_id}] No gap tickets found, nothing to generate")
                return LLMGenerationResult(
                    success=True,
                    gap_tickets_processed=0,
                    kb_articles_generated=0,
                    duration_seconds=time.time() - start_time,
                    errors=[],
                    generation_id=generation_id,
                    articles=[]
                )
            
            # Step 2: Generate KB articles using LLM
            logger.info(f"🤖 [{generation_id}] Starting LLM content generation...")
            generated_articles = []
            
            for i, gap_ticket in enumerate(gap_tickets, 1):
                logger.info(f"📝 [{generation_id}] Generating article {i}/{len(gap_tickets)} for ticket {gap_ticket.ticket_id}...")
                
                try:
                    article = await self._generate_kb_article_with_llm(gap_ticket, generation_id)
                    if article:
                        generated_articles.append(article)
                        logger.info(f"✅ [{generation_id}] Generated: '{article.title}' (category: {article.category})")
                except Exception as e:
                    logger.warning(f"⚠️ [{generation_id}] Failed to generate article for ticket {gap_ticket.ticket_id}: {e}")
                    continue
            
            # Step 3: Save generated articles to vector database
            logger.info(f"💾 [{generation_id}] Saving {len(generated_articles)} articles to vector DB...")
            await self._save_articles_to_db(generated_articles, generation_id)
            
            # Calculate duration
            duration = time.time() - start_time
            
            # Create result
            result = LLMGenerationResult(
                success=True,
                gap_tickets_processed=len(gap_tickets),
                kb_articles_generated=len(generated_articles),
                duration_seconds=duration,
                errors=[],
                generation_id=generation_id,
                articles=generated_articles
            )
            
            logger.info(f"✅ [{generation_id}] Script 3 completed successfully:")
            logger.info(f"   🎫 Gap tickets processed: {result.gap_tickets_processed}")
            logger.info(f"   📝 KB articles generated: {result.kb_articles_generated}")
            logger.info(f"   📈 Success rate: {(result.kb_articles_generated/result.gap_tickets_processed)*100:.1f}%")
            logger.info(f"   ⏱️ Duration: {duration:.2f}s")
            
            # Store generation metadata
            await self._store_generation_metadata(result)
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)
            
            logger.error(f"❌ [{generation_id}] Script 3 failed after {duration:.2f}s: {error_msg}")
            
            return LLMGenerationResult(
                success=False,
                gap_tickets_processed=0,
                kb_articles_generated=0,
                duration_seconds=duration,
                errors=[error_msg],
                generation_id=generation_id,
                articles=[]
            )
    
    async def _get_gap_tickets(self) -> List[GapTicket]:
        """Get all gap tickets that need KB articles."""
        try:
            # Use gap manager to get gap tickets
            gap_tickets = await self.gap_manager.get_gap_tickets(limit=1000)
            return gap_tickets
            
        except Exception as e:
            logger.error(f"❌ Failed to fetch gap tickets: {e}")
            raise
    
    async def _generate_kb_article_with_llm(self, gap_ticket: GapTicket, generation_id: str) -> Optional[GeneratedKBArticle]:
        """
        Generate a complete KB article using LLM from a single prompt.
        
        Args:
            gap_ticket: Ticket with knowledge gap
            generation_id: Generation batch ID
            
        Returns:
            GeneratedKBArticle or None if generation failed
        """
        try:
            # Create comprehensive prompt for LLM
            prompt = self._create_comprehensive_prompt(gap_ticket)
            
            # Call LLM
            logger.debug(f"🤖 Calling LLM for ticket {gap_ticket.ticket_id}...")
            llm_response = await runpod_invoke(prompt, sync_first=True)
            
            # Parse LLM response
            parsed_result = self._parse_llm_response(llm_response)
            
            if not parsed_result:
                logger.warning(f"⚠️ Failed to parse LLM response for ticket {gap_ticket.ticket_id}")
                return None
            
            # Create GeneratedKBArticle
            article = GeneratedKBArticle(
                title=parsed_result['title'],
                content=parsed_result['content'],
                category=parsed_result['category'],
                source_ticket_id=gap_ticket.ticket_id,
                confidence_score=parsed_result.get('confidence', 0.8),
                generated_at=int(time.time()),
                generation_id=generation_id
            )
            
            return article
            
        except Exception as e:
            logger.error(f"❌ LLM generation failed for ticket {gap_ticket.ticket_id}: {e}")
            return None
    
    def _create_comprehensive_prompt(self, gap_ticket: GapTicket) -> str:
        """Create comprehensive prompt for LLM to generate title, content, and category."""
        return f"""You are an expert knowledge base writer. Based on this support ticket, create a comprehensive knowledge base article.

SUPPORT TICKET:
ID: {gap_ticket.ticket_id}
Subject: {gap_ticket.subject}
Description: {gap_ticket.description}
Priority: {gap_ticket.priority}
Current Category: {gap_ticket.category or 'Unspecified'}

TASK: Generate a complete knowledge base article with these components:

1. TITLE: A clear, actionable title (max 80 characters)
2. CATEGORY: Choose the most appropriate category Examples: technical_issues, billing_payment, account_management, integration_setup, general_inquiries, authentication_access, reporting_analytics, system_configuration]
3. CONTENT: Complete article content in Markdown format

REQUIREMENTS:
- Title should be specific and solution-oriented
- Category must be one of the listed options or a new category if it doesn't fit into the listed options
- Content should be comprehensive and help users solve similar issues
- Include troubleshooting steps, examples, and best practices
- Use clear headings and bullet points
- Make it professional but easy to understand

RESPONSE FORMAT (JSON):
{{
    "title": "Your generated title here",
    "category": "selected_category",
    "content": "# Article Title\\n\\n## Overview\\n\\nBrief description...\\n\\n## Solution\\n\\n1. Step one\\n2. Step two\\n\\n## Additional Resources\\n\\n- Link 1\\n- Link 2",
    "confidence": 0.9
}}

Generate the JSON response now:"""
    
    def _parse_llm_response(self, llm_response: str) -> Optional[Dict[str, Any]]:
        """Parse LLM response and extract title, content, and category."""
        try:
            # Clean the response
            cleaned_response = llm_response.strip()
            
            # Try to find JSON in the response
            json_start = cleaned_response.find('{')
            json_end = cleaned_response.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_str = cleaned_response[json_start:json_end]
                parsed = json.loads(json_str)
                
                # Validate required fields
                if all(key in parsed for key in ['title', 'category', 'content']):
                    # Validate category
                    valid_categories = [
                        'technical_issues', 'billing_payment', 'account_management',
                        'integration_setup', 'general_inquiries', 'authentication_access',
                        'reporting_analytics', 'system_configuration'
                    ]
                    
                    if parsed['category'] not in valid_categories:
                        parsed['category'] = 'general_inquiries'  # Default fallback
                    
                    # Clean and validate title
                    title = parsed['title'].strip().strip('"\'')
                    if len(title) > 80:
                        title = title[:77] + "..."
                    parsed['title'] = title
                    
                    return parsed
                else:
                    logger.warning("⚠️ LLM response missing required fields")
                    return None
            else:
                logger.warning("⚠️ No valid JSON found in LLM response")
                return None
                
        except json.JSONDecodeError as e:
            logger.warning(f"⚠️ Failed to parse JSON from LLM response: {e}")
            return None
        except Exception as e:
            logger.warning(f"⚠️ Error parsing LLM response: {e}")
            return None
    
    async def _save_articles_to_db(self, articles: List[GeneratedKBArticle], generation_id: str):
        """Save generated articles to vector database."""
        try:
            if not articles:
                logger.info("📭 No articles to save")
                return
            
            # Prepare points for Qdrant
            points = []
            for article in articles:
                # Create embedding for the article content
                full_content = f"{article.title} {article.content}".strip()
                
                point_data = {
                    "id": str(uuid.uuid4()),
                    "payload": {
                        "title": article.title,
                        "content": article.content,
                        "category": article.category,
                        "source_ticket_id": article.source_ticket_id,
                        "confidence_score": article.confidence_score,
                        "generated_at": article.generated_at,
                        "generation_id": generation_id,
                        "full_content": full_content,
                        "article_type": "generated_kb",
                        "script": "llm_generation",
                        "status": "generated",
                        "needs_review": True
                    }
                }
                
                # Add vector embedding - skip articles that can't be embedded
                try:
                    vector = embed_doc(full_content)
                    point_data["vector"] = vector
                    points.append(point_data)
                except Exception as e:
                    logger.warning(f"⚠️ Failed to embed content for article '{article.title}': {e}")
                    logger.warning(f"⚠️ Skipping article '{article.title}' due to embedding failure")
                    # Skip this point entirely - don't add it to points list
            
            # Store in generated_kb_articles collection
            client = self.db_manager.client
            client.upsert(
                collection_name="generated_kb_articles",
                points=points
            )
            
            logger.info(f"✅ Saved {len(articles)} generated articles to vector database")
            
        except Exception as e:
            logger.error(f"❌ Failed to save articles: {e}")
            raise
    
    async def _store_generation_metadata(self, result: LLMGenerationResult):
        """Store generation metadata for tracking."""
        try:
            metadata = {
                'generation_id': result.generation_id,
                'timestamp': int(time.time()),
                'success': result.success,
                'gap_tickets_processed': result.gap_tickets_processed,
                'kb_articles_generated': result.kb_articles_generated,
                'duration_seconds': result.duration_seconds,
                'success_rate_percentage': (result.kb_articles_generated / result.gap_tickets_processed * 100) if result.gap_tickets_processed > 0 else 0,
                'errors': result.errors,
                'script': 'llm_generation',
                'article_count_by_category': self._count_articles_by_category(result.articles)
            }
            
            # Store in llm_generation_metadata collection
            client = self.db_manager.client
            client.upsert(
                collection_name="llm_generation_metadata",
                points=[{
                    "id": result.generation_id,
                    "payload": metadata
                }]
            )
            
            logger.info(f"📝 LLM generation metadata stored for {result.generation_id}")
            
        except Exception as e:
            logger.warning(f"⚠️ Failed to store generation metadata: {e}")
    
    def _count_articles_by_category(self, articles: List[GeneratedKBArticle]) -> Dict[str, int]:
        """Count articles by category."""
        category_counts = {}
        for article in articles:
            category_counts[article.category] = category_counts.get(article.category, 0) + 1
        return category_counts
    
    async def get_generated_articles(self, limit: int = 100) -> List[GeneratedKBArticle]:
        """Get generated articles from database."""
        try:
            client = self.db_manager.client
            
            # Get generated articles
            result = client.scroll(
                collection_name="generated_kb_articles",
                limit=limit,
                with_payload=True,
                with_vectors=False
            )
            
            articles = []
            for point in result[0]:
                payload = point.payload
                articles.append(GeneratedKBArticle(
                    title=payload.get('title'),
                    content=payload.get('content'),
                    category=payload.get('category'),
                    source_ticket_id=payload.get('source_ticket_id'),
                    confidence_score=payload.get('confidence_score', 0.0),
                    generated_at=payload.get('generated_at'),
                    generation_id=payload.get('generation_id')
                ))
            
            return articles
            
        except Exception as e:
            logger.error(f"❌ Failed to get generated articles: {e}")
            return []


# Convenience function for API usage
async def run_llm_generation() -> LLMGenerationResult:
    """Run LLM content generation and return results."""
    llm_generator = LLMContentGenerator()
    return await llm_generator.run_llm_generation()


# Main execution for testing
if __name__ == "__main__":
    async def main():
        result = await run_llm_generation()
        print(f"LLM generation completed: {result}")
    
    asyncio.run(main())

