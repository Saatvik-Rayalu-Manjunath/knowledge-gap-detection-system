"""
Clean API with 3-Script Workflow
This module provides API endpoints for the 3-script workflow:
- Script 1: Zendesk Sync
- Script 2: Gap Detection  
- Script 3: LLM Generation
"""

import asyncio
import time
from typing import Dict, Any
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .config import settings
from .database_schema import DatabaseManager
from .logging_config import get_logger

logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Knowledge Gap Detection System",
    description="3-Script Workflow: Zendesk Sync → Gap Detection → LLM Generation",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state for tracking operations
active_operations: Dict[str, Dict[str, Any]] = {}


# Response Models
class OperationResponse(BaseModel):
    operation_id: str
    status: str
    message: str
    script: str


class StatusResponse(BaseModel):
    operation_id: str
    status: str
    progress_percentage: float
    current_step: str
    start_time: datetime
    script: str


# Health Check
@app.get("/healthz")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


# =============================================================================
# SCRIPT 1: ZENDESK SYNC
# =============================================================================

@app.post("/api/scripts/1-sync", response_model=OperationResponse)
async def run_script1_sync(background_tasks: BackgroundTasks):
    """Run Script 1: Zendesk Sync."""
    try:
        operation_id = f"script1_{int(time.time())}"
        active_operations[operation_id] = {
            "operation_type": "script1_zendesk_sync",
            "status": "starting",
            "start_time": datetime.now(),
            "progress_percentage": 0.0,
            "current_step": "Initializing Script 1: Zendesk sync",
            "script": "script1"
        }

        background_tasks.add_task(run_script1_with_tracking, operation_id)
        
        return OperationResponse(
            operation_id=operation_id,
            status="started",
            message="Script 1: Zendesk sync started",
            script="script1_zendesk_sync"
        )
    except Exception as e:
        logger.error(f"Failed to start Script 1: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# SCRIPT 2: GAP DETECTION
# =============================================================================

@app.post("/api/scripts/2-gap-detection", response_model=OperationResponse)
async def run_script2_gap_detection(background_tasks: BackgroundTasks, threshold: float = 0.75):
    """Run Script 2: Gap Detection."""
    try:
        operation_id = f"script2_{int(time.time())}"
        active_operations[operation_id] = {
            "operation_type": "script2_gap_detection",
            "status": "starting",
            "start_time": datetime.now(),
            "progress_percentage": 0.0,
            "current_step": "Initializing Script 2: Gap detection",
            "script": "script2",
            "threshold": threshold
        }

        background_tasks.add_task(run_script2_with_tracking, operation_id, threshold)
        
        return OperationResponse(
            operation_id=operation_id,
            status="started",
            message="Script 2: Gap detection started",
            script="script2_gap_detection"
        )
    except Exception as e:
        logger.error(f"Failed to start Script 2: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# SCRIPT 3: LLM GENERATION
# =============================================================================

@app.post("/api/scripts/3-llm-generation", response_model=OperationResponse)
async def run_script3_llm_generation(background_tasks: BackgroundTasks):
    """Run Script 3: LLM Generation."""
    try:
        operation_id = f"script3_{int(time.time())}"
        active_operations[operation_id] = {
            "operation_type": "script3_llm_generation",
            "status": "starting",
            "start_time": datetime.now(),
            "progress_percentage": 0.0,
            "current_step": "Initializing Script 3: LLM generation",
            "script": "script3"
        }

        background_tasks.add_task(run_script3_with_tracking, operation_id)
        
        return OperationResponse(
            operation_id=operation_id,
            status="started",
            message="Script 3: LLM generation started",
            script="script3_llm_generation"
        )
    except Exception as e:
        logger.error(f"Failed to start Script 3: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# COMBINED WORKFLOW: SCRIPT 2 + 3
# =============================================================================

@app.post("/api/scripts/run-gap-analysis", response_model=OperationResponse)
async def run_gap_analysis_workflow(background_tasks: BackgroundTasks, threshold: float = 0.75):
    """Run complete gap analysis workflow: Script 2 → Script 3."""
    try:
        operation_id = f"gap_analysis_{int(time.time())}"
        active_operations[operation_id] = {
            "operation_type": "gap_analysis_workflow",
            "status": "starting",
            "start_time": datetime.now(),
            "progress_percentage": 0.0,
            "current_step": "Starting gap analysis workflow",
            "script": "script2_and_script3",
            "threshold": threshold
        }

        background_tasks.add_task(run_gap_analysis_workflow_with_tracking, operation_id, threshold)
        
        return OperationResponse(
            operation_id=operation_id,
            status="started", 
            message="Gap analysis workflow started (Script 2 → Script 3)",
            script="gap_analysis_workflow"
        )
    except Exception as e:
        logger.error(f"Failed to start gap analysis workflow: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# STATUS AND DATA ENDPOINTS
# =============================================================================

@app.get("/api/operations/{operation_id}/status", response_model=StatusResponse)
async def get_operation_status(operation_id: str):
    """Get the status of a running operation."""
    if operation_id not in active_operations:
        raise HTTPException(status_code=404, detail="Operation not found")
    
    operation = active_operations[operation_id]
    return StatusResponse(**operation, operation_id=operation_id)


@app.get("/api/gap-analysis/latest")
async def get_latest_gap_analysis():
    """Get the latest gap analysis results."""
    try:
        from .database_schema import DatabaseManager, CollectionName
        db_manager = DatabaseManager()
        client = db_manager.client
        
        result, _ = client.scroll(
            collection_name=CollectionName.GAP_ANALYSIS.value,
            limit=10,
            with_payload=True,
            with_vectors=False
        )
        
        if result:
            result = sorted(result, key=lambda x: x.payload.get("generated_at", 0), reverse=True)
        
        if not result:
            return {"status": "no_analysis_found", "message": "No recent gap analysis found."}
        
        latest_analysis = result[0].payload
        return {
            "status": "success",
            "analysis_date": latest_analysis.get("generated_at"),
            "total_tickets": latest_analysis.get("total_tickets", 0),
            "total_categories": latest_analysis.get("total_categories", 0),
            "gap_score": latest_analysis.get("overall_coverage", 0.0),
            "categories": latest_analysis.get("top_gaps", []),
            "top_gaps": latest_analysis.get("top_gaps", [])[:5],
            "summary": latest_analysis.get("summary", ""),
            "recommendations": latest_analysis.get("recommendations", [])
        }
    except Exception as e:
        logger.error(f"Failed to get latest gap analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/gap-analysis/articles")
async def get_generated_articles(limit: int = 50):
    """Get generated KB articles from Script 3."""
    try:
        from .database_schema import DatabaseManager
        db_manager = DatabaseManager()
        client = db_manager.client
        
        result, _ = client.scroll(
            collection_name="generated_kb_articles",
            limit=limit,
            with_payload=True,
            with_vectors=False
        )
        
        articles = []
        for point in result:
            payload = point.payload
            articles.append({
                "id": point.id,
                "title": payload.get("title", ""),
                "content": payload.get("content", ""),
                "category": payload.get("category", ""),
                "source_ticket_id": payload.get("source_ticket_id", ""),
                "generated_at": payload.get("generated_at", ""),
                "confidence_score": payload.get("confidence_score", 0.0)
            })
        
        return {
            "status": "success",
            "articles": articles,
            "total_count": len(articles)
        }
    except Exception as e:
        logger.error(f"Failed to get generated articles: {e}")
        return {"status": "error", "articles": [], "total_count": 0}


@app.get("/api/gap-analysis/articles/{article_id}")
async def get_article_content(article_id: str):
    """Get full content of a generated article."""
    try:
        from .database_schema import DatabaseManager
        db_manager = DatabaseManager()
        client = db_manager.client
        
        result = client.retrieve(
            collection_name="generated_kb_articles",
            ids=[article_id],
            with_payload=True
        )
        
        if not result:
            raise HTTPException(status_code=404, detail="Article not found")
        
        payload = result[0].payload
        return {
            "status": "success",
            "article": {
                "id": article_id,
                "title": payload.get("title", ""),
                "content": payload.get("content", ""),
                "category": payload.get("category", ""),
                "source_ticket_id": payload.get("source_ticket_id", ""),
                "generated_at": payload.get("generated_at", ""),
                "confidence_score": payload.get("confidence_score", 0.0)
            }
        }
    except Exception as e:
        logger.error(f"Failed to get article content: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/top-uncovered-topics")
async def get_top_uncovered_topics(limit: int = 3):
    """Get top uncovered topics from generated articles."""
    try:
        from .database_schema import DatabaseManager
        db_manager = DatabaseManager()
        client = db_manager.client
        
        result, _ = client.scroll(
            collection_name="generated_kb_articles",
            limit=100,
            with_payload=True,
            with_vectors=False
        )
        
        # Count categories
        category_counts = {}
        for point in result:
            category = point.payload.get("category", "unknown")
            category_counts[category] = category_counts.get(category, 0) + 1
        
        # Get top categories
        top_categories = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)[:limit]
        
        topics = []
        for category, count in top_categories:
            topics.append({
                "category": category,
                "count": count,
                "percentage": round((count / len(result)) * 100, 1) if result else 0
            })
        
        return {
            "status": "success",
            "topics": topics,
            "total_articles": len(result)
        }
    except Exception as e:
        logger.error(f"Failed to get top uncovered topics: {e}")
        return {"status": "error", "topics": [], "total_articles": 0}


@app.post("/api/articles/{article_id}/approve")
async def approve_article(article_id: str):
    """Approve a generated article and move it to knowledge base."""
    try:
        from .database_schema import DatabaseManager
        db_manager = DatabaseManager()
        client = db_manager.client
        
        # Get the article from generated_kb_articles
        result = client.retrieve(
            collection_name="generated_kb_articles",
            ids=[article_id],
            with_payload=True,
            with_vectors=True
        )
        
        if not result:
            raise HTTPException(status_code=404, detail="Article not found")
        
        article = result[0]
        
        # Move to kb_chunks collection (approved articles)
        client.upsert(
            collection_name="kb_chunks",
            points=[{
                "id": article_id + "_approved",
                "vector": article.vector,
                "payload": {
                    **article.payload,
                    "status": "approved",
                    "approved_at": int(time.time()),
                    "source": "generated"
                }
            }]
        )
        
        # Remove from generated_kb_articles
        client.delete(
            collection_name="generated_kb_articles",
            points_selector=[article_id]
        )
        
        logger.info(f"Article {article_id} approved and moved to knowledge base")
        return {"status": "success", "message": "Article approved and added to knowledge base"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to approve article {article_id}: {e}")
        return {"status": "error", "message": str(e)}


@app.delete("/api/articles/{article_id}/cancel")
async def cancel_article(article_id: str):
    """Cancel/delete a generated article."""
    try:
        from .database_schema import DatabaseManager
        db_manager = DatabaseManager()
        client = db_manager.client
        
        # Delete from generated_kb_articles
        client.delete(
            collection_name="generated_kb_articles",
            points_selector=[article_id]
        )
        
        logger.info(f"Article {article_id} canceled and deleted")
        return {"status": "success", "message": "Article canceled and deleted"}
        
    except Exception as e:
        logger.error(f"Failed to cancel article {article_id}: {e}")
        return {"status": "error", "message": str(e)}


# =============================================================================
# BACKGROUND TASK FUNCTIONS
# =============================================================================

async def run_script1_with_tracking(operation_id: str):
    """Run Script 1 with progress tracking."""
    try:
        from .script1_zendesk_sync import run_zendesk_sync
        
        active_operations[operation_id]["status"] = "running"
        active_operations[operation_id]["current_step"] = "Running Zendesk sync..."
        active_operations[operation_id]["progress_percentage"] = 10.0
        
        result = await run_zendesk_sync()
        
        active_operations[operation_id]["status"] = "completed"
        active_operations[operation_id]["current_step"] = f"Synced {result.kb_articles_synced} KB articles and {result.tickets_synced} tickets"
        active_operations[operation_id]["progress_percentage"] = 100.0
        active_operations[operation_id]["result"] = {
            "kb_articles_synced": result.kb_articles_synced,
            "tickets_synced": result.tickets_synced,
            "duration_seconds": result.duration_seconds
        }
        
    except Exception as e:
        logger.error(f"Script 1 failed: {e}")
        active_operations[operation_id]["status"] = "failed"
        active_operations[operation_id]["current_step"] = f"Error: {str(e)}"
        active_operations[operation_id]["error"] = str(e)


async def run_script2_with_tracking(operation_id: str, threshold: float):
    """Run Script 2 with progress tracking."""
    try:
        from .script2_gap_detection import run_gap_detection
        
        active_operations[operation_id]["status"] = "running"
        active_operations[operation_id]["current_step"] = "Running gap detection..."
        active_operations[operation_id]["progress_percentage"] = 10.0
        
        result = await run_gap_detection(similarity_threshold=threshold)
        
        active_operations[operation_id]["status"] = "completed"
        active_operations[operation_id]["current_step"] = f"Found {result.gap_tickets_found} gaps out of {result.total_tickets_analyzed} tickets"
        active_operations[operation_id]["progress_percentage"] = 100.0
        active_operations[operation_id]["result"] = {
            "gaps_found": result.gap_tickets_found,
            "tickets_analyzed": result.total_tickets_analyzed,
            "gap_percentage": (result.gap_tickets_found / result.total_tickets_analyzed * 100) if result.total_tickets_analyzed > 0 else 0,
            "duration_seconds": result.duration_seconds
        }
        
    except Exception as e:
        logger.error(f"Script 2 failed: {e}")
        active_operations[operation_id]["status"] = "failed"
        active_operations[operation_id]["current_step"] = f"Error: {str(e)}"
        active_operations[operation_id]["error"] = str(e)


async def run_script3_with_tracking(operation_id: str):
    """Run Script 3 with progress tracking."""
    try:
        from .script3_llm_generation import run_llm_generation
        
        active_operations[operation_id]["status"] = "running"
        active_operations[operation_id]["current_step"] = "Running LLM generation..."
        active_operations[operation_id]["progress_percentage"] = 10.0
        
        result = await run_llm_generation()
        
        active_operations[operation_id]["status"] = "completed"
        active_operations[operation_id]["current_step"] = f"Generated {result.kb_articles_generated} KB articles from {result.gap_tickets_processed} gap tickets"
        active_operations[operation_id]["progress_percentage"] = 100.0
        active_operations[operation_id]["result"] = {
            "kb_articles_generated": result.kb_articles_generated,
            "gap_tickets_processed": result.gap_tickets_processed,
            "success_rate": (result.kb_articles_generated / result.gap_tickets_processed * 100) if result.gap_tickets_processed > 0 else 0,
            "duration_seconds": result.duration_seconds
        }
        
    except Exception as e:
        logger.error(f"Script 3 failed: {e}")
        active_operations[operation_id]["status"] = "failed"
        active_operations[operation_id]["current_step"] = f"Error: {str(e)}"
        active_operations[operation_id]["error"] = str(e)


async def run_gap_analysis_workflow_with_tracking(operation_id: str, threshold: float):
    """Run Script 2 followed by Script 3 with progress tracking."""
    try:
        from .script2_gap_detection import run_gap_detection
        from .script3_llm_generation import run_llm_generation
        
        # Script 2
        active_operations[operation_id]["status"] = "running"
        active_operations[operation_id]["current_step"] = "Running gap detection (Script 2)..."
        active_operations[operation_id]["progress_percentage"] = 10.0
        
        script2_result = await run_gap_detection(similarity_threshold=threshold)
        
        active_operations[operation_id]["current_step"] = f"Gap detection complete: {script2_result.gap_tickets_found} gaps found"
        active_operations[operation_id]["progress_percentage"] = 50.0
        
        # Script 3
        active_operations[operation_id]["current_step"] = "Running LLM generation (Script 3)..."
        active_operations[operation_id]["progress_percentage"] = 60.0
        
        script3_result = await run_llm_generation()
        
        active_operations[operation_id]["status"] = "completed"
        active_operations[operation_id]["current_step"] = f"Workflow complete: {script3_result.kb_articles_generated} articles generated"
        active_operations[operation_id]["progress_percentage"] = 100.0
        active_operations[operation_id]["result"] = {
            "script2_result": {
                "gaps_found": script2_result.gap_tickets_found,
                "tickets_analyzed": script2_result.total_tickets_analyzed,
                "gap_percentage": (script2_result.gap_tickets_found / script2_result.total_tickets_analyzed * 100) if script2_result.total_tickets_analyzed > 0 else 0
            },
            "script3_result": {
                "kb_articles_generated": script3_result.kb_articles_generated,
                "gap_tickets_processed": script3_result.gap_tickets_processed,
                "success_rate": (script3_result.kb_articles_generated / script3_result.gap_tickets_processed * 100) if script3_result.gap_tickets_processed > 0 else 0
            },
            "total_duration_seconds": script2_result.duration_seconds + script3_result.duration_seconds
        }
        
    except Exception as e:
        logger.error(f"Gap analysis workflow failed: {e}")
        active_operations[operation_id]["status"] = "failed"
        active_operations[operation_id]["current_step"] = f"Error: {str(e)}"
        active_operations[operation_id]["error"] = str(e)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
