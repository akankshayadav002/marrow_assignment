# IMDb Content Upload & Review System

A backend service built for IMDb's content team to **upload movie and TV show data via CSV** and **browse that data** through a CRM-style API with pagination, filtering, and sorting.

Built with **FastAPI** and **MongoDB**, designed to handle CSV files up to **1 GB** without running out of memory.

---

## Table of Contents

- [What This System Does](#what-this-system-does)
- [Tech Stack](#tech-stack)
- [How It Works](#how-it-works)
- [Project Structure](#project-structure)
- [Database Design](#database-design)
- [Setup & Installation](#setup--installation)
- [Running the Application](#running-the-application)
- [API Endpoints](#api-endpoints)
- [Testing with Swagger UI](#testing-with-swagger-ui)
- [CSV File Format](#csv-file-format)
- [Testing](#testing)
- [Environment Variables](#environment-variables)
- [Design Decisions](#design-decisions)

---

## What This System Does

This system solves two problems for the content team:

### 1. CSV Upload
Content editors can upload a CSV file containing movie/show metadata. The system:
- Accepts files up to **1 GB**
- Streams the file to disk (no full-file memory load)
- Processes rows in the **background**
- Stores parsed records in **MongoDB**
- Tracks upload progress via a **job ID**

### 2. Content Review (CRM API)
Once data is uploaded, the team can browse it via a REST API that supports:
- **Pagination** — page through large datasets
- **Filtering** — by release year and language
- **Sorting** — by release date or ratings (ascending/descending)

---

## Tech Stack

| Layer        | Technology              |
|--------------|-------------------------|
| Framework    | FastAPI                 |
| Database     | MongoDB (async via Motor)|
| Validation   | Pydantic v2             |
| Server       | Uvicorn                 |
| Testing      | Pytest + HTTPX          |

---

## How It Works

### Upload Flow

```
Client uploads CSV
       │
       ▼
POST /api/v1/uploads
       │
       ├── Stream file to disk (1 MB chunks)
       ├── Create upload job in MongoDB (status: pending)
       └── Return job_id immediately (HTTP 202)
       │
       ▼
Background task starts
       │
       ├── Read CSV row-by-row (no full-file load)
       ├── Validate & parse each row
       ├── Batch-insert into MongoDB (1000 rows/batch)
       └── Update job status → completed / failed
       │
       ▼
GET /api/v1/uploads/{job_id}  →  check progress
```

### Content Listing Flow

```
GET /api/v1/content?release_year=1995&language=en&sort_by=ratings&sort_order=desc
       │
       ├── Build MongoDB query (filters)
       ├── Apply sort (release_date or vote_average)
       ├── Skip/limit for pagination
       └── Return paginated JSON response
```

### Architecture Layers

```
┌─────────────────────────────────────────┐
│  API Layer (app/api/v1/)                │  ← HTTP routes, request validation
├─────────────────────────────────────────┤
│  Service Layer (app/services/)          │  ← Business logic (upload, parse, list)
├─────────────────────────────────────────┤
│  Model Layer (app/models/)              │  ← MongoDB document builders
├─────────────────────────────────────────┤
│  Database Layer (app/db/)               │  ← Connection, indexes
└─────────────────────────────────────────┘
```

---

## Project Structure

```
marrow_assignment/
├── app/
│   ├── api/
│   │   ├── deps.py              # Dependency injection (DB, services)
│   │   └── v1/
│   │       ├── router.py        # Route aggregator
│   │       ├── upload.py        # CSV upload endpoints
│   │       └── content.py       # Content listing endpoint
│   ├── core/
│   │   └── exceptions.py        # Custom app exceptions
│   ├── db/
│   │   ├── mongodb.py           # Async MongoDB connection
│   │   └── indexes.py           # Database index definitions
│   ├── models/
│   │   ├── content.py           # Content document schema
│   │   └── upload_job.py        # Upload job document schema
│   ├── schemas/
│   │   ├── common.py            # Shared response models (pagination)
│   │   ├── content.py           # Content request/response models
│   │   └── upload.py            # Upload request/response models
│   ├── services/
│   │   ├── csv_parser.py        # CSV validation & row parsing
│   │   ├── upload_service.py    # Upload & background processing
│   │   └── content_service.py   # Filtering, sorting, pagination
│   ├── config.py                # Environment-based settings
│   └── main.py                  # FastAPI app entry point
├── tests/                       # Unit & integration tests
├── samples/
│   └── sample_movies.csv        # Sample CSV for testing (20 rows)
├── postman/
│   └── IMDb_Content_API.postman_collection.json
├── docker-compose.yml           # MongoDB + API containers
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
```

---

## Database Design

### Collection: `contents`

Stores parsed movie/show records from uploaded CSVs.

| Field                  | Type       | Description                        |
|------------------------|------------|------------------------------------|
| `_id`                  | ObjectId   | Auto-generated MongoDB ID          |
| `upload_job_id`        | string     | Links record to upload job         |
| `title`                | string     | Display title                      |
| `original_title`       | string     | Original language title            |
| `overview`             | string     | Plot summary                       |
| `release_date`         | datetime   | Release date (parsed from CSV)     |
| `release_year`         | int        | Year extracted from release_date   |
| `original_language`    | string     | ISO language code (e.g. `en`)      |
| `languages`            | string[]   | List of languages                  |
| `vote_average`         | float      | Rating (used for sort_by=ratings)  |
| `vote_count`           | float      | Number of votes                    |
| `runtime`              | int        | Runtime in minutes                 |
| `budget`               | float      | Production budget                  |
| `revenue`              | float      | Box office revenue                 |
| `status`               | string     | Release status (e.g. Released)     |
| `genre_id`             | int        | Genre identifier                   |
| `production_company_id`| int        | Production company ID              |
| `homepage`             | string     | Official website URL               |
| `created_at`           | datetime   | When record was inserted           |

**Indexes:** `release_year`, `original_language`, `languages`, `release_date`, `vote_average`, `upload_job_id`

### Collection: `upload_jobs`

Tracks CSV upload and processing status.

| Field            | Type     | Description                              |
|------------------|----------|------------------------------------------|
| `_id`            | string   | UUID job ID                              |
| `filename`       | string   | Original uploaded filename               |
| `file_path`      | string   | Path to saved CSV on disk                |
| `status`         | string   | `pending` → `processing` → `completed` / `failed` |
| `total_rows`     | int      | Total rows encountered                   |
| `processed_rows` | int      | Successfully inserted rows               |
| `failed_rows`    | int      | Rows skipped due to validation errors    |
| `error_message`  | string   | Error details if job failed              |
| `created_at`     | datetime | Job creation time                        |
| `updated_at`     | datetime | Last status update time                  |

---

## Setup & Installation

### Prerequisites

- **Python 3.11+**
- **MongoDB 6+** (local install or Docker)

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd marrow_assignment
```

### 2. Create virtual environment and install dependencies

```bash
python3.11 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env` if needed (defaults work for local development).

### 4. Start MongoDB

**Option A — Docker (recommended):**

```bash
docker compose up mongodb -d
```

**Option B — Local MongoDB:**

Ensure MongoDB is running on `mongodb://localhost:27017`.

---

## Running the Application

### Local development

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Docker (API + MongoDB together)

```bash
docker compose up --build
```

### Useful URLs once running

| URL                              | Description              |
|----------------------------------|--------------------------|
| http://localhost:8000/docs       | Swagger UI (interactive) |
| http://localhost:8000/redoc      | ReDoc API documentation  |
| http://localhost:8000/openapi.json | OpenAPI spec JSON      |
| http://localhost:8000/health     | Health check endpoint    |

---

## API Endpoints

Base URL: `http://localhost:8000`

---

### 1. Health Check

```
GET /health
```

Check if the API is running.

**Response `200 OK`:**

```json
{
  "status": "healthy"
}
```

---

### 2. Upload CSV

```
POST /api/v1/uploads
Content-Type: multipart/form-data
```

Upload a CSV file containing movie/show data. Returns immediately with a job ID; processing happens in the background.

**Request:**

| Field | Type | Required | Description              |
|-------|------|----------|--------------------------|
| `file`| file | Yes      | CSV file (max 1 GB)      |

**Response `202 Accepted`:**

```json
{
  "job_id": "37d4e790-8748-4ada-89e5-345b7c0bc187",
  "filename": "sample_movies.csv",
  "status": "pending",
  "message": "Upload accepted. Processing has started in the background."
}
```

**Error responses:**

| Status | Reason                              |
|--------|-------------------------------------|
| 422    | File is not a CSV or exceeds 1 GB   |
| 422    | Uploaded file is empty              |

**curl example:**

```bash
curl -X POST http://localhost:8000/api/v1/uploads \
  -F "file=@samples/sample_movies.csv"
```

---

### 3. Get Upload Status

```
GET /api/v1/uploads/{job_id}
```

Check the processing status of a previously uploaded CSV.

**Path parameter:**

| Parameter | Type   | Description        |
|-----------|--------|--------------------|
| `job_id`  | string | UUID from upload   |

**Response `200 OK`:**

```json
{
  "job_id": "37d4e790-8748-4ada-89e5-345b7c0bc187",
  "filename": "sample_movies.csv",
  "status": "completed",
  "total_rows": 20,
  "processed_rows": 20,
  "failed_rows": 0,
  "error_message": null,
  "created_at": "2026-06-06T09:41:24.985000",
  "updated_at": "2026-06-06T09:41:24.990000"
}
```

**Upload status values:**

| Status       | Meaning                                    |
|--------------|--------------------------------------------|
| `pending`    | File saved, waiting to be processed        |
| `processing` | CSV is being parsed and inserted           |
| `completed`  | All rows processed successfully            |
| `failed`     | Fatal error during processing              |

**Error responses:**

| Status | Reason           |
|--------|------------------|
| 404    | Job ID not found |

**curl example:**

```bash
curl http://localhost:8000/api/v1/uploads/37d4e790-8748-4ada-89e5-345b7c0bc187
```

---

### 4. List Content

```
GET /api/v1/content
```

Browse all uploaded movies/shows with pagination, filtering, and sorting.

**Query parameters:**

| Parameter      | Type   | Default        | Required | Description                                      |
|----------------|--------|----------------|----------|--------------------------------------------------|
| `page`         | int    | `1`            | No       | Page number (starts at 1)                        |
| `page_size`    | int    | `20`           | No       | Items per page (max 100)                         |
| `release_year` | int    | —              | No       | Filter by year of release (e.g. `1995`)          |
| `language`     | string | —              | No       | Filter by language code or name (e.g. `en`)       |
| `sort_by`      | enum   | `release_date` | No       | Sort field: `release_date` or `ratings`          |
| `sort_order`   | enum   | `desc`         | No       | Sort direction: `asc` or `desc`                  |

**Response `200 OK`:**

```json
{
  "items": [
    {
      "id": "6a23eb446ff30ea03f4c2f74",
      "title": "Casino",
      "original_title": "Casino",
      "overview": "The life of the gambling paradise – Las Vegas...",
      "release_date": "1995-11-22T00:00:00",
      "release_year": 1995,
      "original_language": "en",
      "languages": ["English"],
      "vote_average": 7.8,
      "vote_count": 1343.0,
      "runtime": 178,
      "budget": 52000000.0,
      "revenue": 116112375.0,
      "status": "Released",
      "genre_id": 18,
      "production_company_id": 33,
      "homepage": null
    }
  ],
  "total": 20,
  "page": 1,
  "page_size": 10,
  "total_pages": 2
}
```

**Example queries:**

```bash
# Default — page 1, 20 items, sorted by release_date descending
curl "http://localhost:8000/api/v1/content"

# Filter by year
curl "http://localhost:8000/api/v1/content?release_year=1995"

# Filter by language
curl "http://localhost:8000/api/v1/content?language=en"

# Sort by highest ratings
curl "http://localhost:8000/api/v1/content?sort_by=ratings&sort_order=desc"

# Sort by earliest release date
curl "http://localhost:8000/api/v1/content?sort_by=release_date&sort_order=asc"

# Combined — 1995 English movies, top rated, page 1
curl "http://localhost:8000/api/v1/content?release_year=1995&language=en&sort_by=ratings&sort_order=desc&page=1&page_size=10"
```

---

## Testing with Swagger UI

Swagger UI is built into FastAPI and is the easiest way to test all endpoints interactively.

### Steps

1. **Start MongoDB** (see [Setup](#setup--installation))

2. **Start the server:**

   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

3. **Open Swagger UI:**

   http://localhost:8000/docs

4. **Test Health Check:**
   - Expand **GET /health** → **Try it out** → **Execute**
   - Expect: `{"status": "healthy"}`

5. **Upload a CSV:**
   - Expand **POST /api/v1/uploads** → **Try it out**
   - Click **Choose File** → select `samples/sample_movies.csv`
   - Click **Execute**
   - Copy the `job_id` from the response

6. **Check upload status:**
   - Expand **GET /api/v1/uploads/{job_id}** → **Try it out**
   - Paste the `job_id` → **Execute**
   - Repeat until `status` is `completed`

7. **Browse content:**
   - Expand **GET /api/v1/content** → **Try it out**
   - Set parameters (e.g. `release_year: 1995`, `sort_by: ratings`)
   - Click **Execute** → view paginated results

---

## CSV File Format

The uploaded CSV must contain these **15 columns** (header row required):

```
budget,homepage,original_language,original_title,overview,release_date,revenue,runtime,status,title,vote_average,vote_count,production_company_id,genre_id,languages
```

### Column details

| Column                  | Type    | Example                          |
|-------------------------|---------|----------------------------------|
| `budget`                | float   | `30000000.0`                     |
| `homepage`              | string  | `http://toystory.disney.com/...` |
| `original_language`     | string  | `en`                             |
| `original_title`        | string  | `Toy Story`                      |
| `overview`              | string  | `Led by Woody, Andy's toys...`   |
| `release_date`          | date    | `1995-10-30` (YYYY-MM-DD)        |
| `revenue`               | float   | `373554033.0`                    |
| `runtime`               | int     | `81`                             |
| `status`                | string  | `Released`                       |
| `title`                 | string  | `Toy Story`                      |
| `vote_average`          | float   | `7.7`                            |
| `vote_count`            | float   | `5415.0`                         |
| `production_company_id` | int     | `3`                              |
| `genre_id`              | int     | `16`                             |
| `languages`             | list    | `['English']` or `['English', 'Français']` |

### Sample row

```csv
30000000.0,http://toystory.disney.com/toy-story,en,Toy Story,"Led by Woody, Andy's toys live happily in his room...",1995-10-30,373554033.0,81,Released,Toy Story,7.7,5415.0,3,16,['English']
```

A ready-to-use sample file is included at `samples/sample_movies.csv` (20 rows).

The full assignment dataset (~45,000 rows) is available on [Google Drive](https://drive.google.com/file/d/1xyeqXiCn4q9fufFGLaMIhyt-U7LGfeVY/view).

---

## Testing

### Automated tests (pytest)

Requires MongoDB running locally.

```bash
pytest -v
```

Tests cover:
- CSV header validation and row parsing
- CSV upload and job status lifecycle
- Content pagination, filtering, and sorting

### Postman collection

Import `postman/IMDb_Content_API.postman_collection.json` into Postman.

The collection includes all endpoints with pre-configured query parameters. The **Upload CSV** request automatically saves the `job_id` for subsequent requests.

### Manual curl

```bash
# 1. Upload
curl -X POST http://localhost:8000/api/v1/uploads \
  -F "file=@samples/sample_movies.csv"

# 2. Check status (replace JOB_ID)
curl http://localhost:8000/api/v1/uploads/JOB_ID

# 3. List content
curl "http://localhost:8000/api/v1/content?page=1&page_size=5&sort_by=ratings&sort_order=desc"
```

---

## Environment Variables

All settings are in `.env` (see `.env.example`).

| Variable                | Default                   | Description                        |
|-------------------------|---------------------------|------------------------------------|
| `MONGODB_URL`           | `mongodb://localhost:27017` | MongoDB connection URI           |
| `MONGODB_DB_NAME`       | `imdb_content`            | Database name                      |
| `UPLOAD_DIR`            | `./uploads`               | Directory where CSV files are saved|
| `CSV_BATCH_SIZE`        | `1000`                    | Rows per MongoDB batch insert      |
| `MAX_UPLOAD_SIZE_BYTES` | `1073741824` (1 GB)       | Maximum allowed upload file size   |

---

## Design Decisions

### Handling 1 GB CSV files

| Challenge              | Solution                                           |
|------------------------|----------------------------------------------------|
| File too large for RAM | Stream to disk in 1 MB chunks                      |
| Parsing memory usage   | Read CSV row-by-row with Python's `csv` module     |
| Slow single inserts    | Batch insert 1000 records at a time into MongoDB   |
| Long upload wait time  | Return job ID immediately; process in background   |

### Error handling strategy

- **Invalid CSV headers** → entire upload rejected with `422`
- **Malformed individual rows** → row skipped, counted in `failed_rows`; job still completes
- **Fatal processing error** → job marked `failed` with `error_message`

### Why MongoDB?

- Flexible schema handles varied CSV fields without migrations
- Indexed queries on `release_year`, `language`, `release_date`, and `vote_average` keep filtering and sorting fast at scale
- Native support for array fields (`languages`)

### Code organization

The codebase follows a layered architecture:

- **Routes** only handle HTTP concerns (validation, status codes)
- **Services** contain all business logic
- **Models** define how data is stored in MongoDB
- **Schemas** define API request/response shapes

This separation makes each layer independently testable and easy to extend.
