"""
Script 1: Zendesk Sync
Syncs all Knowledge Base articles and tickets from Zendesk.
"""

import asyncio
import time
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from .logging_config import get_logger
from .database_schema import DatabaseManager, CollectionName
# Zendesk sync functionality implemented directly in this script
from .config import settings

logger = get_logger(__name__)


@dataclass
class SyncResult:
    """Result of sync operation."""
    success: bool
    kb_articles_synced: int
    tickets_synced: int
    duration_seconds: float
    errors: List[str]
    sync_id: str


class ZendeskSyncManager:
    """Manages Zendesk synchronization operations."""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        
    async def run_complete_sync(self) -> SyncResult:
        """
        Run complete sync of KB articles and tickets from Zendesk.
        
        Returns:
            SyncResult with detailed sync information
        """
        sync_id = f"sync_{int(time.time())}"
        start_time = time.time()
        
        logger.info(f"🔄 Starting Script 1: Zendesk Sync [{sync_id}]")
        
        try:
            # Initialize collections
            await self._ensure_collections_exist()
            
            # Step 1: Sync Knowledge Base articles
            logger.info(f"📚 [{sync_id}] Syncing Knowledge Base articles from Zendesk...")
            kb_result = await self._sync_kb_articles()
            
            # Step 2: Sync Tickets
            logger.info(f"🎫 [{sync_id}] Syncing tickets from Zendesk...")
            tickets_result = await self._sync_tickets()
            
            # Calculate duration
            duration = time.time() - start_time
            
            # Create result
            result = SyncResult(
                success=True,
                kb_articles_synced=kb_result.get('synced_count', 0),
                tickets_synced=tickets_result.get('synced_count', 0),
                duration_seconds=duration,
                errors=[],
                sync_id=sync_id
            )
            
            logger.info(f"✅ [{sync_id}] Script 1 completed successfully:")
            logger.info(f"   📚 KB Articles: {result.kb_articles_synced}")
            logger.info(f"   🎫 Tickets: {result.tickets_synced}")
            logger.info(f"   ⏱️ Duration: {duration:.2f}s")
            
            # Sync metadata storage skipped (not essential for core functionality)
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)
            
            logger.error(f"❌ [{sync_id}] Script 1 failed after {duration:.2f}s: {error_msg}")
            
            return SyncResult(
                success=False,
                kb_articles_synced=0,
                tickets_synced=0,
                duration_seconds=duration,
                errors=[error_msg],
                sync_id=sync_id
            )
    
    async def _ensure_collections_exist(self):
        """Ensure all required collections exist."""
        logger.info("🏗️ Ensuring database collections exist...")
        await self.db_manager.initialize_collections()
        logger.info("✅ Database collections ready")
    
    async def _sync_kb_articles(self) -> Dict[str, Any]:
        """Sync Knowledge Base articles from Zendesk."""
        try:
            from .zendesk_api import perform_zendesk_sync
            
            logger.info("📚 Fetching KB articles from Zendesk API...")
            
            # Perform actual Zendesk sync
            sync_result = await perform_zendesk_sync()
            
            # Cache the result for tickets sync method
            self._last_sync_result = sync_result
            
            kb_count = sync_result.get('kb_articles_stored', 0)
            data_source = sync_result.get('data_source', 'unknown')
            
            if sync_result.get('success'):
                logger.info(f"✅ Synced {kb_count} KB articles to vector database ({data_source})")
            else:
                logger.error(f"❌ KB sync failed: {sync_result.get('error', 'Unknown error')}")
            
            return {
                'synced_count': kb_count,
                'last_sync': int(time.time()),
                'data_source': data_source,
                'success': sync_result.get('success', False)
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to sync KB articles: {e}")
            raise
    
    async def _sync_tickets(self) -> Dict[str, Any]:
        """Sync tickets from Zendesk - handled by the KB sync method."""
        try:
            # Note: Tickets are synced together with KB articles in _sync_kb_articles
            # This method just returns the cached result to maintain compatibility
            
            if hasattr(self, '_last_sync_result'):
                tickets_count = self._last_sync_result.get('tickets_stored', 0)
                data_source = self._last_sync_result.get('data_source', 'unknown')
                logger.info(f"✅ Tickets already synced: {tickets_count} ({data_source})")
                
                return {
                    'synced_count': tickets_count,
                    'last_sync': int(time.time()),
                    'data_source': data_source
                }
            else:
                # Fallback - shouldn't happen in normal flow
                logger.warning("⚠️ Tickets sync called without prior KB sync")
                return {
                    'synced_count': 0,
                    'last_sync': int(time.time()),
                    'data_source': 'none'
                }
            
        except Exception as e:
            logger.error(f"❌ Failed to sync tickets: {e}")
            raise
    
    # Metadata storage method removed (not essential for core functionality)
    
    async def get_last_sync_info(self) -> Optional[Dict[str, Any]]:
        """Get information about the last sync operation."""
        try:
            client = self.db_manager.client
            
            # Get latest sync metadata
            result = client.scroll(
                collection_name="sync_metadata",
                limit=1,
                with_payload=True,
                with_vectors=False
            )
            
            if result[0]:
                return result[0][0].payload
            return None
            
        except Exception as e:
            logger.warning(f"⚠️ Failed to get last sync info: {e}")
            return None


# Convenience function for API usage
async def run_zendesk_sync() -> SyncResult:
    """Run Zendesk sync and return results."""
    sync_manager = ZendeskSyncManager()
    return await sync_manager.run_complete_sync()


# Main execution for testing
if __name__ == "__main__":
    async def main():
        result = await run_zendesk_sync()
        print(f"Sync completed: {result}")
    
    asyncio.run(main())

