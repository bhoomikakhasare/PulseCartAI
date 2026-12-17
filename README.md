# 🛍️ AI E-commerce Recommendation System

An AI-powered product recommendation engine built as a full-stack portfolio project.  
Uses **collaborative filtering (SVD)** and **content-based filtering (TF-IDF)** to deliver 
personalized product recommendations via a **FastAPI** backend backed by **MongoDB**.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    FastAPI Backend                       │
│                                                         │
│  /products      -> MongoDB ('products' collection)      │
│  /recommendations -> SVD + live behavior ranking        │
│  /similar       -> TF-IDF cosine similarity (content)   │
│  /trending      -> Popularity score (cold-start)        │
│  /interactions  -> Log events -> MongoDB ('interactions')│
│                                                         │
├─────────────┬───────────────────┬───────────────────────┤
│  SVD Model  │  TF-IDF Model     │  Trending Scores      │
│  (surprise) │  (scikit-learn)   │  (pandas aggregation) │
└─────────────┴───────────────────┴───────────────────────┘
```

## 🚀 Quick Start

### 1. Install dependencies
```bash
cd "AI ecommerce"
pip install -r requirements.txt
```

### 2. Run the ML pipeline (generate data + train models)
```bash
python run_pipeline.py
```
This generates ~500 users, ~200 products, ~5000 interactions, trains both models,
and saves all artifacts to the `data/` directory.

Data files and trained model artifacts under `data/` are not tracked in Git.
For a clean clone, generate the demo catalog and models with the synthetic
dataset. In PowerShell, run `$env:DATA_SOURCE="synthetic"` before
`python run_pipeline.py`; in bash, run `DATA_SOURCE=synthetic python run_pipeline.py`.
If you separately provide the Flipkart sample at
`data/archive/flipkart_com-ecommerce_sample.csv`, the default pipeline selects
400 image-backed products and creates demo interactions for training.

### 3. Start the API server
Make sure MongoDB is running first. The backend connects to
`mongodb://localhost:27017` by default; configure `MONGO_URI` and `MONGO_DB` to
use a different instance or database.

```bash
uvicorn backend.main:app --reload
```
Server runs at **http://127.0.0.1:8000**  
Interactive API docs at **http://127.0.0.1:8000/docs**

### 4. Start the React frontend
Open a second terminal:
```bash
cd frontend
npm install
npm run dev
```
The website runs at **http://127.0.0.1:5173**. During local development, Vite proxies
`/api/*` requests to the FastAPI server at `http://127.0.0.1:8000`.

### 5. Run the unit tests
The tests use Python's built-in `unittest` runner; pytest is not required.
```bash
python -m unittest discover -s tests -v
```

The frontend connects these live endpoints:
- `GET /recommendations/{user_id}` for personalized feeds
- `GET /trending` for cold-start and trending products
- `GET /products/{product_id}` and `GET /similar/{product_id}` for product detail pages
- `GET /products` for search and category browsing
- `POST /interactions` for views, clicks, and purchases

For a deployed frontend, set `VITE_API_URL` to the public FastAPI base URL before running
`npm run build`.

---

## 📡 API Endpoints

### Health Check
```bash
curl http://127.0.0.1:8000/health
```

### Products — Browse & Search
```bash
# List all products (paginated)
curl "http://127.0.0.1:8000/products?page=1&per_page=5"

# Search by name/description
curl "http://127.0.0.1:8000/products?search=laptop"

# Filter by category
curl "http://127.0.0.1:8000/products?category=Electronics"

# Combine search + category
curl "http://127.0.0.1:8000/products?search=wireless&category=Electronics"

# Get single product
curl http://127.0.0.1:8000/products/5
```

### Recommendations — Personalized (Collaborative Filtering)
```bash
# Get recommendations for user 1
curl "http://127.0.0.1:8000/recommendations/1?n=5"

# Compare with user 2 (should be different!)
curl "http://127.0.0.1:8000/recommendations/2?n=5"

# Unknown user → falls back to trending
curl "http://127.0.0.1:8000/recommendations/99999?n=5"
```

### Similar Products — Content-Based
```bash
# Find products similar to product 0 (should be same category)
curl "http://127.0.0.1:8000/similar/0?n=5"

# Try a product from another category
curl "http://127.0.0.1:8000/similar/40?n=5"
```

### Trending — Popularity Fallback
```bash
curl "http://127.0.0.1:8000/trending?n=10"
```

### Log Interactions
```bash
# Log a product view
curl -X POST http://127.0.0.1:8000/interactions \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "product_id": 5, "event_type": "view"}'

# Log an add-to-cart event
curl -X POST http://127.0.0.1:8000/interactions \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "product_id": 10, "event_type": "add_to_cart"}'

# Log a rating
curl -X POST http://127.0.0.1:8000/interactions \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "product_id": 5, "event_type": "rating", "rating": 4}'
```

---

## 📁 Project Structure

```
AI ecommerce/
├── backend/
│   ├── main.py              # FastAPI app, CORS, startup lifecycle
│   ├── database.py          # PyMongo connection, indexes, lifecycle
│   ├── models.py            # MongoDB document helpers
│   ├── schemas.py           # Pydantic request/response schemas
│   └── routers/
│       ├── products.py      # /products endpoints
│       ├── recommendations.py  # /recommendations, /similar, /trending
│       └── interactions.py  # POST /interactions
├── ml/
│   ├── generate_dataset.py  # Synthetic dataset generator
│   ├── prepare_data.py      # Data cleaning & train/test split
│   ├── collaborative.py     # SVD collaborative filtering
│   ├── content_based.py     # TF-IDF content-based filtering
│   └── evaluate.py          # Precision@K & sanity checks
├── data/                    # Generated CSVs and model pickles
├── requirements.txt
├── run_pipeline.py          # One-click ML pipeline
└── README.md
```

## 🧠 How It Works

### Collaborative Filtering (SVD)
- Builds a user-item rating matrix from interaction data
- Factorizes it using **SVD** (Singular Value Decomposition) via the `surprise` library
- For each user, predicts ratings on all unseen products and returns the top-N highest predicted ratings
- Precomputed for all 500 users and served from memory

### Content-Based Filtering (TF-IDF)
- Combines product category + name + description into a text feature
- Vectorizes using **TF-IDF** (Term Frequency-Inverse Document Frequency) with bigrams
- Computes **cosine similarity** between all product pairs
- Returns the most similar products for any given product

### Trending (Cold-Start Fallback)
- Aggregates interaction count and average rating per product
- Computes a weighted score: `0.6 × normalized_count + 0.4 × normalized_avg_rating`
- Starts the feed for users with no interaction history

### Live Behavioral Personalization
- Signup opens the product feed immediately; taste-profile preferences remain optional.
- Recent interaction events update the feed without retraining SVD; the UI records views, clicks, saves, unsaves, and cart additions.
- Similar products and category/brand affinities are weighted by action strength and recency; products already interacted with are omitted.
- Users with no history see trending products until their first shopping signals are recorded.
- Personalized, similar-product, and trending lists show at most two entries with the same product name.

---

## 🔮 Future Improvements

- [ ] **PostgreSQL** — Migrate from MongoDB to PostgreSQL for production
- [ ] **Real-time inference** — Run SVD predictions on-the-fly instead of precomputing
- [ ] **Online learning** — Periodically retrain models as new interactions arrive
- [ ] **Hybrid recommendations** — Blend collaborative + content-based scores
- [ ] **A/B testing framework** — Compare recommendation algorithms in production
- [ ] **User authentication** — JWT-based auth instead of raw user_id
- [ ] **Caching layer** — Redis for frequently requested recommendations
- [ ] **Rate limiting** — Protect the API from abuse
- [ ] **CORS restrictions** — Lock down to specific frontend origins
- [ ] **Frontend** — React/Next.js UI with product cards, filters, and recommendation carousels
- [ ] **Search feedback** — Use search queries as an additional personalization signal
- [ ] **Deep learning** — Neural collaborative filtering, two-tower models

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI (Python 3.11) |
| Database | MongoDB (via PyMongo) |
| ML - Collaborative | SVD via scikit-surprise |
| ML - Content-Based | TF-IDF + cosine similarity (scikit-learn) |
| Data | pandas, numpy |
| Serialization | joblib (model artifacts) |
