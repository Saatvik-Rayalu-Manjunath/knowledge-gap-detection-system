# Enhanced Zendesk Integration Module - Phase 1

## Overview

The enhanced Zendesk integration module provides comprehensive synchronization capabilities between Zendesk and your knowledge base system. This Phase 1 implementation includes incremental sync, rate limiting, error handling, and comprehensive metadata tracking.

## Features

### ✅ Implemented in Phase 1

- **Incremental Sync with Tracking**: Smart sync that tracks last sync time in vector DB
- **Full KB Article Sync**: Complete article synchronization on first run
- **Incremental Ticket Sync**: Delta sync for tickets (7 days initially, then intelligent)
- **Sync Metadata Storage**: Comprehensive metadata storage in Qdrant collection "sync_metadata"
- **Rate Limiting & Pagination**: Handles API limits and large datasets
- **Error Handling & Retry Logic**: Comprehensive error handling with exponential backoff
- **Structured Logging**: INFO for progress, ERROR for failures, WARNING for rate limits

## Architecture

### Core Components

```
ZendeskSyncService
├── ZendeskConfig (Configuration management)
├── ZendeskRateLimiter (Rate limiting with sliding window)
├── DatabaseManager (Qdrant integration)
└── SyncResult (Result tracking)
```

### Data Flow

1. **Configuration Loading**: Load Zendesk credentials from environment
2. **Collection Initialization**: Ensure required Qdrant collections exist
3. **Sync Decision**: Determine full vs incremental sync based on metadata
4. **Data Fetching**: Paginated API calls with rate limiting
5. **Processing**: Transform and embed content
6. **Storage**: Store in appropriate Qdrant collections
7. **Metadata Update**: Track sync progress and results

## Configuration

### Environment Variables

Add these to your `.env` file:

```bash
# Zendesk API Configuration
ZENDESK_BASE_URL=https://your-company.zendesk.com
ZENDESK_EMAIL=your-email@company.com
ZENDESK_API_TOKEN=your-zendesk-api-token

# Sync Configuration
ZENDESK_RATE_LIMIT_PER_MINUTE=100    # API calls per minute (max: 700)
ZENDESK_MAX_RETRIES=3                # Retry attempts for failed requests
ZENDESK_TIMEOUT_SECONDS=30           # Request timeout
```

### Configuration Validation

The `ZendeskConfig` class provides comprehensive validation:

- **URL Validation**: Ensures proper HTTPS Zendesk domain
- **Rate Limit Bounds**: Validates reasonable rate limits (1-700 per minute)
- **Timeout Limits**: Ensures reasonable timeout values (5-300 seconds)

## Usage

### Basic Usage

```python
from backend.app.zendesk_sync import run_full_sync, run_incremental_sync

# Run full sync (articles + tickets, 30 days)
result = await run_full_sync()

# Run incremental sync (delta changes only)
result = await run_incremental_sync()
```

### Advanced Usage

```python
from backend.app.zendesk_sync import ZendeskConfig, ZendeskSyncService, DatabaseManager

# Create custom configuration
config = ZendeskConfig(
    base_url="https://company.zendesk.com",
    email="admin@company.com",
    api_token="your_token",
    rate_limit_per_minute=50  # Conservative rate limit
)

# Create service
db_manager = DatabaseManager()
async with ZendeskSyncService(config, db_manager) as service:
    # Sync articles only
    article_result = await service.sync_articles(force_full=True)
    
    # Sync tickets for specific period
    ticket_result = await service.sync_tickets(force_days=14)
    
    # Get sync status
    status = await service.get_sync_status()
```

### CLI Usage

```bash
# Run from backend directory
python -m app.zendesk_sync full        # Full sync
python -m app.zendesk_sync incremental # Incremental sync
python -m app.zendesk_sync status      # Get status
```

## Sync Types

### Full Sync

- **When**: First run or forced refresh
- **Articles**: All articles from Zendesk
- **Tickets**: Last 30 days of tickets
- **Duration**: 10-60 minutes depending on data volume

### Incremental Sync

- **When**: Regular sync operations
- **Articles**: Only articles updated since last sync
- **Tickets**: Intelligent window based on last sync time
- **Duration**: 1-10 minutes typically

## Data Storage

### Collections Used

1. **`kb_chunks`**: Knowledge base articles
2. **`tickets`**: Ticket data with comments
3. **`sync_metadata`**: Sync operation metadata

### Article Storage Schema

```json
{
  "article_id": "12345",
  "title": "How to configure settings",
  "body": "Full article content...",
  "url": "https://company.zendesk.com/articles/12345",
  "section_id": 123,
  "category_id": 456,
  "locale": "en-us",
  "created_at": 1672531200,
  "updated_at": 1672617600,
  "source_type": "zendesk_article"
}
```

### Ticket Storage Schema

```json
{
  "ticket_id": "67890",
  "subject": "Login issues",
  "description": "User cannot log in...",
  "status": "solved",
  "priority": "normal",
  "type": "incident",
  "created_at": 1672531200,
  "updated_at": 1672617600,
  "comment_count": 5,
  "source_type": "zendesk_ticket"
}
```

### Sync Metadata Schema

```json
{
  "sync_id": "uuid-here",
  "sync_type": "incremental",
  "status": "completed",
  "last_sync_time": 1672617600,
  "total_articles": 150,
  "total_tickets": 75,
  "created_at": 1672617500,
  "completed_at": 1672617700,
  "error_message": null
}
```

## Rate Limiting

### Sliding Window Algorithm

The rate limiter implements a sliding window algorithm:

- **Window Size**: 60 seconds
- **Default Limit**: 100 requests/minute (configurable)
- **Zendesk Limit**: 700 requests/minute (maximum)
- **Backoff**: Automatic waiting when limit reached

### Best Practices

- Use conservative rate limits in production (100-200/min)
- Monitor Zendesk API usage in admin panel
- Increase limits only if needed and approved

## Error Handling

### Retry Strategy

- **Exponential Backoff**: 2^attempt seconds with jitter
- **Max Retries**: 3 attempts (configurable)
- **Retry Conditions**: Network errors, rate limits, server errors

### Error Types Handled

1. **Network Errors**: Connection timeouts, DNS issues
2. **Authentication**: Invalid credentials, expired tokens
3. **Rate Limiting**: API quota exceeded
4. **Server Errors**: Zendesk service unavailable
5. **Data Errors**: Invalid article/ticket format

### Error Recovery

- Partial sync results are preserved
- Failed items are logged with details
- Sync can be resumed from last successful point

## Logging

### Log Levels

- **INFO**: Sync progress, successful operations
- **WARNING**: Rate limits, retries, recoverable errors
- **ERROR**: Failed operations, data issues
- **DEBUG**: Detailed request/response info

### Log Examples

```
INFO: Starting incremental article sync
INFO: Retrieved 45 articles for processing
INFO: Processed article batch 1: 25/25 articles
WARNING: Rate limit reached, waiting 30.5 seconds
ERROR: Failed to process article 12345: Invalid JSON response
INFO: Article sync completed successfully: 45 articles processed
```

## Performance

### Optimization Features

- **Concurrent Processing**: Batch processing of articles/tickets
- **Smart Pagination**: Efficient API pagination handling
- **Embedding Caching**: Avoids recomputing embeddings
- **Collection Indexing**: Optimized Qdrant storage

### Performance Metrics

- **Articles**: ~100-200 articles/minute
- **Tickets**: ~50-100 tickets/minute (includes comments)
- **Memory Usage**: ~100-200MB during sync
- **Storage**: ~1KB per article, ~2KB per ticket

## Monitoring

### Sync Status API

```python
status = await get_sync_status()
print(status)
```

### Status Response

```json
{
  "current_sync": {
    "sync_id": "uuid",
    "sync_type": "incremental",
    "status": "running",
    "articles_processed": 25,
    "tickets_processed": 10,
    "start_time": 1672617600
  },
  "last_completed_sync": {
    "sync_id": "uuid",
    "status": "completed",
    "total_articles": 150,
    "total_tickets": 75,
    "duration_seconds": 300
  },
  "collection_stats": {
    "kb_chunks": {"points_count": 1500},
    "tickets": {"points_count": 5000},
    "sync_metadata": {"points_count": 10}
  }
}
```

## Troubleshooting

### Common Issues

1. **Authentication Failures**
   - Verify API token in Zendesk admin
   - Check email format (must be admin user)
   - Ensure API access is enabled

2. **Rate Limit Errors**
   - Reduce `ZENDESK_RATE_LIMIT_PER_MINUTE`
   - Check other applications using same API
   - Consider sync during off-peak hours

3. **Network Timeouts**
   - Increase `ZENDESK_TIMEOUT_SECONDS`
   - Check network connectivity
   - Verify Zendesk domain accessibility

4. **Database Errors**
   - Ensure Qdrant is running and accessible
   - Check collection initialization
   - Verify embedding model is loaded

### Debug Mode

Enable debug logging for detailed troubleshooting:

```bash
export LOG_LEVEL=DEBUG
python -m app.zendesk_sync incremental
```

## Testing

### Unit Tests

Run the comprehensive test suite:

```bash
cd backend
python -m pytest tests/test_zendesk_integration.py -v
```

### Integration Tests

Test with real Zendesk instance (requires valid credentials):

```bash
# Set test credentials
export ZENDESK_BASE_URL=https://test.zendesk.com
export ZENDESK_EMAIL=test@example.com
export ZENDESK_API_TOKEN=test_token

# Run integration tests
python -m pytest tests/test_zendesk_integration.py::test_real_api -v
```

## Security

### API Token Security

- Store tokens in environment variables only
- Use dedicated API user with minimal permissions
- Rotate tokens regularly (every 3-6 months)
- Monitor API usage in Zendesk admin

### Data Protection

- Article content is embedded and stored in Qdrant
- No PII from tickets is stored in embeddings
- Sync metadata contains no sensitive information
- All API communication uses HTTPS

## Roadmap

### Phase 2 Planned Features

- **Real-time Webhooks**: Instant sync on Zendesk changes
- **Advanced Filtering**: Sync specific categories/sections
- **Delta Sync Optimization**: More efficient change detection
- **Multi-tenant Support**: Support multiple Zendesk instances
- **Custom Field Mapping**: Map Zendesk custom fields
- **Attachment Sync**: Sync article attachments

### Phase 3 Features

- **Bidirectional Sync**: Sync changes back to Zendesk
- **AI-powered Categorization**: Auto-categorize synced content
- **Conflict Resolution**: Handle sync conflicts intelligently
- **Performance Analytics**: Detailed sync performance metrics

## API Reference

### Main Functions

#### `run_full_sync() -> Dict[str, Any]`

Runs a complete synchronization of all articles and tickets.

**Returns**: Dictionary with sync results and status

#### `run_incremental_sync() -> Dict[str, Any]`

Runs an incremental synchronization based on last sync time.

**Returns**: Dictionary with sync results and status

#### `get_sync_status() -> Dict[str, Any]`

Gets current sync status and collection statistics.

**Returns**: Dictionary with current status information

### Classes

#### `ZendeskConfig`

Configuration class with validation for Zendesk API settings.

**Methods**:
- `from_settings()`: Create config from environment variables
- `validate()`: Validate configuration parameters

#### `ZendeskSyncService`

Main service class for Zendesk synchronization.

**Methods**:
- `sync_articles(force_full: bool = False)`: Sync articles
- `sync_tickets(days_back: int = 7)`: Sync tickets
- `get_sync_status()`: Get current status

#### `ZendeskRateLimiter`

Rate limiting implementation with sliding window algorithm.

**Methods**:
- `acquire()`: Acquire permission for API request
- `reset()`: Reset rate limit window

## Support

For issues or questions:

1. Check the troubleshooting section above
2. Review logs for error details
3. Test with debug logging enabled
4. Verify Zendesk API credentials and permissions
5. Ensure all dependencies are installed and up to date

## Changelog

### v1.0.0 (Phase 1)

- Initial implementation with all Phase 1 requirements
- Incremental sync with metadata tracking
- Comprehensive error handling and retry logic
- Rate limiting with sliding window algorithm
- Full test coverage
- Complete documentation
