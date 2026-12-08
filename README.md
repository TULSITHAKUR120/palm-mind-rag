
# Palm Mind AI – Document RAG Backend

A backend application built with FastAPI that supports document ingestion, text processing, semantic search, conversational question answering, Redis conversation memory, and interview booking.

## Technologies Used

- Python
- FastAPI
- Sentence Transformers
- Qdrant Vector Database
- Google Gemini API
- Redis
- SQLite
- SQLAlchemy
- PyMuPDF

## Features

### 1. Document Ingestion
- Upload PDF and TXT documents.
- Extract text from uploaded documents.
- Supports fixed-size and recursive chunking.
- Generate embeddings using all-MiniLM-L6-v2.
- Store document embeddings in Qdrant.
- Save document metadata in SQLite.

### 2. Conversational RAG
- Retrieve relevant document chunks using semantic similarity.
- Generate answers using Google Gemini.
- Return document source information.
- Maintain session-based conversation history using Redis.

### 3. Interview Booking
- Guided conversational booking process.
- Collect candidate name, email, interview date, and time.
- Validate email and date/time inputs.
- Confirm or cancel bookings.
- Store confirmed bookings in SQLite.
- Preserve booking progress using Redis.

## Project Structure

```text
app/
├── api/
│   ├── ingestion.py
│   ├── chat.py
│   └── booking.py
├── database/
│   ├── db.py
│   └── models.py
├── models/
│   └── schemas.py
├── services/
│   ├── chunking.py
│   ├── embeddings.py
│   ├── document_service.py
│   ├── retrieval.py
│   ├── llm_service.py
│   ├── vector_store.py
│   └── redis_memory.py
└── main.py

uploads/
qdrant_data/
requirements.txt
.env
```

## Installation

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd palm-mind-rag
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

### 5. Start Redis

Ensure Redis Server is running.

### 6. Run the application

```bash
uvicorn app.main:app --reload
```

Open the interactive API documentation:

http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Application status |
| GET | /health | Health check |
| POST | /documents/upload | Upload PDF/TXT |
| POST | /chat/ask | Conversational RAG and booking |
| POST | /bookings/ | Create interview booking |
| GET | /bookings/ | Retrieve bookings |

## Vector Database

Qdrant is used for storing and retrieving document embeddings through semantic similarity search.

## Database

SQLite stores document metadata and interview booking records.

## Conversation Memory

Redis stores session-based booking progress and chat history.

## Author

Tulsi Thakur
