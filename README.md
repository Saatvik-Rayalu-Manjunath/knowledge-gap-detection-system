# Knowledge Gap Detection System

**Production-Ready AI-Powered Knowledge Management**

[![Docker](https://img.shields.io/badge/Docker-Ready-blue?logo=docker)](https://www.docker.com/)
[![Python](https://img.shields.io/badge/Python-3.11-green?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-Framework-teal?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Production](https://img.shields.io/badge/Status-Production%20Ready-success)](/)

A comprehensive AI-powered system that automatically detects knowledge gaps in your support documentation by analyzing ticket patterns and generating intelligent content recommendations.

## 🚀 Quick Start

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd livingkb-runpod-stack

# 2. Configure environment
cp PRODUCTION_SETUP.md .env
# Edit .env with your API credentials

# 3. Deploy with Docker
docker-compose up -d

# 4. Verify deployment
python production_test.py

# 5. Access application
# Frontend: http://localhost:8088
# API: http://localhost:8000
```

## 🎯 Overview

Knowledge Gap Radar transforms your support ticket data into actionable insights by:

- **Intelligent Analysis**: Uses vector similarity search and ML categorization to identify patterns
- **Gap Detection**: Automatically finds areas where documentation is insufficient
- **Smart Generation**: Creates draft articles using AI when gaps are detected
- **Workflow Management**: Provides approval workflows for content creation and publishing

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Zendesk API   │    │   FastAPI App   │    │  Qdrant Vector  │
│                 │◄──►│                 │◄──►│    Database     │
│  Tickets & KB   │    │  Analysis Engine│    │   Embeddings    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │   RunPod LLM    │
                    │  Draft Generation│
                    └─────────────────┘
```

### Core Components

- **Enhanced FastAPI Backend**: Production-ready API with comprehensive error handling
- **Vector Database**: Qdrant for semantic search and similarity matching
- **ML Pipeline**: Ticket categorization using TF-IDF + clustering or sentence transformers
- **Gap Detection Engine**: Identifies knowledge gaps using statistical analysis
- **Draft Management**: Template-based article generation with approval workflows
- **Modern Dashboard**: Real-time analytics and management interface

## 🚀 Features

### 📊 Knowledge Gap Detection
- **Automated Analysis**: Continuously monitors ticket patterns vs KB coverage
- **Priority Scoring**: Ranks gaps by impact (ticket volume × coverage deficit)
- **Trend Analysis**: Identifies growing knowledge gaps over time
- **Category Insights**: Breaks down gaps by support categories

### 🤖 AI-Powered Content Generation
- **Template Engine**: Multiple article templates (troubleshooting, how-to, FAQ, etc.)
- **LLM Integration**: Uses RunPod for intelligent content generation
- **Context-Aware**: Incorporates related tickets and existing articles
- **Quality Control**: Human-in-the-loop approval workflow

### 🔄 Zendesk Integration
- **Incremental Sync**: Efficient synchronization with rate limiting
- **Full Coverage**: Imports both tickets and knowledge base articles
- **Metadata Preservation**: Maintains categories, tags, and relationships
- **Error Resilience**: Comprehensive retry logic and error handling

### 📈 Analytics & Reporting
- **Real-time Dashboard**: Live metrics and gap visualization
- **Comprehensive Reports**: Detailed gap analysis with recommendations
- **Performance Tracking**: Monitor coverage improvements over time
- **Export Capabilities**: JSON/CSV export for external analysis

## 🛠️ Installation

### Prerequisites

- Python 3.9+
- Docker & Docker Compose
- 8GB+ RAM (for local models)
- Zendesk API access
- RunPod account (optional, for LLM features)

### Quick Start

1. **Clone the repository**
```bash
git clone <repository-url>
cd livingkb-runpod-stack
```

2. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start the services**
```bash
docker-compose up -d
```

4. **Access the dashboard**
- Dashboard: http://localhost:8088/dashboard.html
- API Documentation: http://localhost:8000/docs
- Original Interface: http://localhost:8088

### Environment Configuration

Create a `.env` file with the following variables:

```env
# Zendesk Configuration
ZENDESK_BASE_URL=https://your-domain.zendesk.com
ZENDESK_EMAIL=your-email@company.com
ZENDESK_API_TOKEN=your-api-token

# RunPod Configuration (Optional)
RUNPOD_ENDPOINT_ID=your-endpoint-id
RUNPOD_API_KEY=your-api-key

# Database Configuration
QDRANT_URL=http://qdrant:6333

# Analysis Configuration
GAP_THRESHOLD=0.75
TOPK=8
BATCH_SIZE=50

# Logging
LOG_LEVEL=INFO
LOG_CONSOLE=true
LOG_FILE=true
```

## 📖 Usage

### 1. Initial Setup

**Sync your Zendesk data:**
```bash
# Full sync (first time)
curl -X POST "http://localhost:8000/sync" \
  -H "Content-Type: application/json" \
  -d '{"sync_type": "full", "force": false}'
```

**Train categorization models:**
```bash
# Categorize existing tickets
curl -X POST "http://localhost:8000/categorize/all"
```

### 2. Gap Analysis

**Run gap detection:**
```bash
# Analyze gaps for the last 30 days
curl -X GET "http://localhost:8000/gaps/detect?days=30&min_tickets=3"
```

**Generate comprehensive report:**
```bash
curl -X POST "http://localhost:8000/gaps/report" \
  -H "Content-Type: application/json" \
  -d '{"days": 30, "min_tickets": 3}'
```

### 3. Draft Management

**Create a draft:**
```bash
curl -X POST "http://localhost:8000/drafts" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Troubleshooting Login Issues",
    "category": "login_authentication", 
    "template_type": "troubleshooting",
    "use_llm": true
  }'
```

**Approve and publish:**
```bash
# Approve draft
curl -X POST "http://localhost:8000/drafts/{draft_id}/approve"

# Publish to KB
curl -X POST "http://localhost:8000/drafts/{draft_id}/publish"
```

### 4. Dashboard Usage

Access the dashboard at `http://localhost:8088/dashboard.html` for:

- **Real-time Metrics**: KB coverage, gap counts, draft status
- **Gap Visualization**: Interactive charts and priority rankings  
- **Quick Actions**: One-click analysis, reporting, and draft creation
- **System Health**: Service status and sync monitoring

## 🧪 Testing

### Run the Test Suite

```bash
# Install test dependencies
pip install -r backend/test-requirements.txt

# Run all tests
pytest

# Run specific test categories
pytest -m unit          # Unit tests only
pytest -m integration   # Integration tests only
pytest -m performance   # Performance tests only

# Run with coverage
pytest --cov=app --cov-report=html
```

### Test Categories

- **Unit Tests**: Fast, isolated component testing
- **Integration Tests**: API endpoint and workflow testing
- **Performance Tests**: Load and timing analysis
- **Smoke Tests**: Basic functionality verification

## 📊 API Documentation

### Core Endpoints

#### Health & Status
- `GET /healthz` - Health check
- `GET /status` - Detailed system status

#### Sync Operations  
- `POST /sync` - Trigger Zendesk synchronization
- `GET /sync/status` - Check sync progress

#### Analysis
- `POST /analyze/ticket` - Analyze single ticket
- `POST /analyze/batch` - Batch analyze tickets
- `GET /analyze/gaps` - Get knowledge gaps summary

#### Gap Detection
- `GET /gaps/detect` - Detect knowledge gaps
- `POST /gaps/report` - Generate gap report
- `GET /gaps/trending` - Get trending gaps

#### Draft Management
- `POST /drafts` - Create new draft
- `GET /drafts` - Search/list drafts
- `GET /drafts/{id}` - Get specific draft
- `PUT /drafts/{id}` - Update draft
- `POST /drafts/{id}/approve` - Approve draft
- `POST /drafts/{id}/publish` - Publish to KB

#### Categorization
- `POST /categorize/all` - Categorize all tickets
- `GET /categorize/insights` - Get category statistics

### Interactive Documentation

Visit `http://localhost:8000/docs` for complete interactive API documentation with request/response examples.

## 🔧 Configuration

### Analysis Settings

```python
# Gap detection threshold (0.0 - 1.0)
GAP_THRESHOLD = 0.75

# Number of similar articles to retrieve
TOPK = 8

# Batch processing size
BATCH_SIZE = 50

# Minimum tickets per category for gap analysis
MIN_TICKETS_FOR_GAP = 3
```

### Model Configuration

```python
# Embedding model path
EMBED_MODEL = "/models/embeddings/bge-small-en-v1.5"

# Enable reranking for better results
ENABLE_RERANK = 1
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
```

### Template Types

Available article templates:
- `troubleshooting` - Problem diagnosis and resolution
- `how_to` - Step-by-step guides
- `faq` - Frequently asked questions
- `concept` - Conceptual explanations
- `reference` - API/technical reference
- `tutorial` - Comprehensive learning guides

## 🏗️ Development

### Project Structure

```
livingkb-runpod-stack/
├── backend/
│   ├── app/
│   │   ├── enhanced_main.py      # FastAPI application
│   │   ├── ticket_analyzer.py    # Gap analysis engine
│   │   ├── ticket_categorizer.py # ML categorization
│   │   ├── gap_detector.py       # Gap detection logic
│   │   ├── draft_manager.py      # Content management
│   │   ├── zendesk_sync.py       # Zendesk integration
│   │   ├── database_schema.py    # Data models
│   │   └── logging_config.py     # Logging setup
│   ├── tests/                    # Test suite
│   └── requirements.txt
├── frontend/
│   ├── dashboard.html            # Modern dashboard
│   └── index.html               # Original interface
├── models/                      # Local AI models
├── data/                        # Application data
└── docker-compose.yml
```

### Adding New Features

1. **Create feature branch**
2. **Add comprehensive tests**
3. **Update API documentation**
4. **Add logging and error handling**
5. **Update dashboard if needed**

### Code Quality

- **Type Hints**: All functions use type annotations
- **Documentation**: Comprehensive docstrings
- **Testing**: 80%+ code coverage required
- **Logging**: Structured JSON logging
- **Error Handling**: Graceful degradation

## 🔍 Monitoring

### Metrics to Track

- **Coverage Percentage**: Tickets with adequate KB coverage
- **Gap Score Distribution**: Priority and severity of gaps
- **Response Time**: Analysis and generation performance
- **Approval Rate**: Draft acceptance percentage
- **Sync Health**: Zendesk integration status

### Logging

Structured JSON logs include:
- **Performance**: Function execution times
- **Errors**: Detailed error context and stack traces
- **Business Events**: Gap detection, draft creation, publishing
- **System Health**: Service status and resource usage

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

### Development Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r backend/requirements.txt
pip install -r backend/test-requirements.txt

# Run tests
pytest

# Start development server
uvicorn app.enhanced_main:app --reload --host 0.0.0.0 --port 8000
```

## 📄 License

MIT License - see LICENSE file for details.

## 🆘 Support

- **Documentation**: Check the `/docs` endpoint for API reference
- **Issues**: Report bugs and feature requests via GitHub issues
- **Discussions**: Join community discussions for questions and ideas

## 🎯 Roadmap

### Upcoming Features

- [ ] **Multi-language Support**: Analyze tickets in multiple languages
- [ ] **Advanced ML Models**: Transformer-based categorization
- [ ] **Slack Integration**: Real-time notifications and commands
- [ ] **Advanced Analytics**: Predictive gap analysis
- [ ] **Custom Templates**: User-defined article templates
- [ ] **A/B Testing**: Test different content approaches
- [ ] **Auto-Publishing**: Confidence-based automatic publishing

### Performance Improvements

- [ ] **Caching Layer**: Redis for frequently accessed data
- [ ] **Async Processing**: Background job queue for heavy operations
- [ ] **Model Optimization**: Quantized models for faster inference
- [ ] **Database Sharding**: Scale for larger datasets

---

**Knowledge Gap Radar** - Transforming support insights into actionable knowledge, one ticket at a time. 🎯

#   k n o w l e d g e - g a p - d e t e c t i o n - s y s t e m  
 