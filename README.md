# ReviewSense-AI

**Product-Wise Customer Review Sentiment Analysis and Analytics Platform**

ReviewSense-AI is a full-stack machine-learning application that organizes product reviews and classifies their sentiment as **positive, negative, or neutral**. It combines a historical review dataset with reviews submitted through the application. Regular users can browse products, read and submit comments, while an administrator can inspect sentiment predictions and product-level analytics.

The project demonstrates an end-to-end ML application: model training and evaluation, saved model artifacts, a FastAPI backend, PostgreSQL persistence, JWT-based authentication, and a React dashboard.

> **Project scope:** This is an academic/prototype decision-support application. It does not connect to Flipkart or Amazon, and it does not currently provide aspect-based sentiment analysis, topic modeling, AI-generated summaries, or automated seller recommendations.

## Contents

- [Features](#features)
- [Application architecture](#application-architecture)
- [End-to-end workflows](#end-to-end-workflows)
- [Machine-learning pipeline](#machine-learning-pipeline)
- [Database design](#database-design)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [API overview](#api-overview)
- [Local setup](#local-setup)
- [Real-world use case](#real-world-use-case)
- [Limitations and future improvements](#limitations-and-future-improvements)
- [Interview-ready explanation](#interview-ready-explanation)

## Features

### Regular user

- Sign up and log in using an email address and password.
- Browse and search the available product catalogue.
- View historical and user-submitted comments for a product.
- Submit a product comment and optionally provide a rating from 1 to 5.
- See a submission confirmation without seeing the model's sentiment prediction.

### Administrator

- Sign in using a separately configured administrator account.
- View sentiment analytics for an individual product.
- Inspect historical and user-submitted review counts separately and together.
- View positive, negative, and neutral distributions and charts.
- Inspect individual review predictions, top positive and negative reviews, and frequently occurring keywords.

### Machine learning and data

- Classify review text into positive, negative, or neutral sentiment.
- Use a saved TF-IDF vectorizer and Linear Support Vector Classifier for inference.
- Keep historical reviews and newly submitted reviews distinguishable using a `source` field.

## Application architecture

The frontend communicates with the FastAPI backend over HTTP. The backend handles authentication, validation, inference, database operations, and admin-only analytics. PostgreSQL stores users, products, and reviews. The trained vectorizer and classifier are loaded from the backend artifacts directory when the API starts.

![ReviewSense-AI application architecture](docs/images/architecture.webp)

### Main application layers

| Layer | Responsibility |
|---|---|
| React frontend | Product catalogue, login/signup, comments, and admin dashboard. |
| FastAPI | REST endpoints, request validation, authentication dependencies, prediction, and analytics. |
| ML inference | Transforms submitted text with the saved TF-IDF vectorizer and predicts sentiment with LinearSVC. |
| PostgreSQL | Persists users, products, historical reviews, and user-submitted reviews. |
| Model artifacts | Stores the fitted classifier and vectorizer used by the backend. |

## End-to-end workflows

### User review submission

1. A user signs in and opens a product's comments page.
2. The frontend sends the comment and product ID to `POST /reviews`, with the JWT access token.
3. The backend authenticates the request, checks that the product exists, and validates the review text.
4. The review text is transformed using the saved TF-IDF vectorizer and classified by the saved model.
5. The backend stores the text, optional rating, user ID, predicted sentiment, and `source="user_submitted"` in PostgreSQL.
6. The API returns a confirmation and review ID, not the sentiment label. The user-facing comments response also omits sentiment.

![User review submission workflow](docs/images/user-review-workflow.webp)

### Administrator analytics

1. The administrator signs in using the configured admin account.
2. The administrator opens a product's Review dashboard.
3. The frontend requests the product analytics, insights, and review records.
4. FastAPI verifies the administrator role before returning protected information.
5. The frontend renders sentiment charts, source comparisons, review highlights, keywords, and review-level predictions.

![Administrator analytics workflow](docs/images/admin-analytics-workflow.webp)

## Machine-learning pipeline

### Dataset preparation

The exploration and modelling notebook (`notebooks/01_data_exploration.ipynb`) examines missing values, duplicates, sentiment distribution, product-level patterns, review text, and rating/sentiment agreement.

The final modelling preparation shown in the notebook:

1. Combines the review and summary fields into `Combined_Review`.
2. Keeps non-empty text and the three supported labels: `positive`, `negative`, and `neutral`.
3. Removes text groups that have conflicting sentiment labels.
4. Removes duplicate combined review texts.
5. Splits the data into training, validation, and test partitions using stratification: 80%, 10%, and 10% respectively.

The notebook also contains an exploratory `clean_text()` function that lowercases text, removes HTML tags and URLs, removes non-letter characters, removes English stopwords, and applies Porter stemming. **The final model-training cells shown use `Combined_Review` directly rather than the `Cleaned_Review` column.** The backend's current `preprocess_review()` function validates the input and strips surrounding whitespace; it does not apply stemming or stopword removal.

### Feature extraction and classifier

The final training cells configure:

- `TfidfVectorizer(max_features=10000)`
- Unigrams and bigrams (`ngram_range=(1, 2)`)
- `min_df=2`, `max_df=0.95`, and `sublinear_tf=True`
- `LinearSVC` with class weights: negative `1`, neutral `4`, positive `1`
- `random_state=42` and `max_iter=3000`

The class weighting gives the neutral class a higher training penalty/importance than the positive and negative classes. The notebook evaluates accuracy, macro F1, a classification report, and a confusion matrix on the test split. Exact evaluation values are intentionally not stated here; use the output from the final run of the notebook when publishing verified metrics.

### Inference

The backend loads `sentiment_model.pkl` and `tfidf_vectorizer.pkl` using `joblib`. For a new comment, it validates and trims the text, transforms it with the fitted vectorizer, and passes the feature vector to the classifier. The predicted label is saved in the review record for administrator analysis.

> **Training/inference note:** The final notebook trains on the combination of review text and summary, while the live comment endpoint receives the user's review text alone. The vectorizer can still transform that text, but this is a difference in input composition that should be considered when interpreting model performance. For a more rigorous deployment, train and serve using the same input format and preprocessing pipeline.

## Database design

The application uses three SQLAlchemy models: `User`, `Product`, and `Review`.

![ReviewSense-AI database entity relationship diagram](docs/images/database-erd.webp)

- **User:** stores the username, unique email, password hash, and role. Passwords are hashed; plaintext passwords are not stored.
- **Product:** stores the product name, price, and image path/URL.
- **Review:** belongs to a product and can optionally belong to a user. Historical dataset rows have no user ID. `source` distinguishes `historical` from `user_submitted` records.

The user relationship is optional on reviews to support imported historical data. A product can have multiple reviews.

## Technology stack

| Technology | Where it is used | Why it is used |
|---|---|---|
| Python | Backend and ML workflow | Main language for data processing, model training, and API logic. |
| Pandas and NumPy | Notebook/data preparation | Tabular data inspection and manipulation. |
| Scikit-learn | TF-IDF and LinearSVC | Text feature extraction and supervised classification. |
| Joblib | Model persistence | Saves and loads the fitted vectorizer and classifier. |
| FastAPI | Backend API | Defines typed HTTP endpoints and automatic API documentation. |
| SQLAlchemy | Database layer | Maps Python models to PostgreSQL tables and queries. |
| PostgreSQL | Persistent storage | Stores application users, products, and reviews. |
| JWT and password hashing | Authentication | Supports token-based access and protected admin routes. |
| React | Frontend | Builds reusable interactive application components. |
| React Router DOM | Frontend routing | Navigates between product, authentication, comments, and dashboard pages. |
| Recharts | Admin dashboard | Displays sentiment and review analytics. |
| Vite | Frontend tooling | Runs the development server and builds the frontend. |
| ESLint | Frontend quality checks | Detects common JavaScript/React issues. |

## Project structure

```text
ReviewSense-AI/
├── .env                         # Local environment variables (not committed)
├── .gitignore                   # Root Git ignore rules
├── README.md
├── test_db.py                   # Simple PostgreSQL connectivity check
├── backend/
│   ├── __init__.py
│   ├── auth.py                  # Signup, login, JWT, password hashing, role checks
│   ├── database.py              # SQLAlchemy engine, session, and DB dependency
│   ├── download_images.py       # Downloads product images into frontend/public/images
│   ├── import_dataset.py       # Imports selected historical products and reviews
│   ├── main.py                  # FastAPI app, endpoints, prediction, and analytics
│   ├── models.py                # User, Product, and Review ORM models
│   ├── preprocessing.py         # Review input validation and whitespace trimming
│   ├── product_images.py       # Product ID/name to external image URL mapping
│   ├── update_product_images.py # Updates DB image paths to local frontend assets
│   ├── artifacts/
│   │   ├── sentiment_model.pkl  # Trained LinearSVC classifier
│   │   └── tfidf_vectorizer.pkl # Fitted TF-IDF vocabulary and transformer
│   └── data/
│       └── Dataset-SA.csv       # Expected source CSV for historical data import
├── dataset/
│   ├── Dataset-SA.csv           # Original dataset used by the notebook
│   └── cleaned_reviews.csv      # Cleaned/exploratory dataset output
├── frontend/
│   ├── .gitignore
│   ├── eslint.config.js         # ESLint configuration
│   ├── index.html               # Frontend HTML entry point
│   ├── package.json             # Frontend dependencies and scripts
│   ├── package-lock.json
│   ├── vite.config.js           # Vite and React plugin configuration
│   ├── public/
│   │   ├── favicon.svg
│   │   ├── icons.svg
│   │   └── images/              # Downloaded product images
│   └── src/
│       ├── main.jsx             # React entry point; mounts router and auth provider
│       ├── App.jsx              # Routes, product listing, and product selection
│       ├── App.css              # Component and page styling
│       ├── index.css            # Global styling
│       ├── assets/              # Static frontend assets
│       ├── components/
│       │   └── Navbar.jsx       # Main navigation bar
│       ├── context/
│       │   └── AuthContext.jsx  # Login state, JWT storage, and auth helpers
│       └── pages/
│           ├── Comments.jsx     # Product comments and comment submission
│           ├── Login.jsx        # Login form
│           ├── ProductAnalysis.jsx # Admin product analytics dashboard
│           └── Signup.jsx       # User registration form
├── notebooks/
│   ├── 01_data_exploration.ipynb # Data exploration and model experiments
│   └── 02_sentiment_prediction.ipynb # Currently empty placeholder notebook
└── tests/
    └── test_custom_reviews.py  # Standalone custom-review prediction script
```

**Data-file availability:** The model artifacts and notebooks are tracked in Git. The current Git tracking check did not show `backend/data/` or `dataset/` files as tracked. The CSV dataset therefore needs to be supplied locally in the expected locations before importing historical records or rerunning the notebook. Do not commit private credentials or restricted dataset files without checking their redistribution terms.

## API overview

The backend is served locally at `http://127.0.0.1:8000`. Interactive API documentation is available at `http://127.0.0.1:8000/docs` after starting the server.

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `POST` | `/auth/signup` | Public | Register a normal user account. Signup assigns the `user` role. |
| `POST` | `/auth/login` | Public | Authenticate and receive an access token. |
| `GET` | `/products` | Public | List available products and review counts. |
| `GET` | `/products/{product_id}/comments` | Authenticated | Read product comments without exposing sentiment. |
| `POST` | `/reviews` | Authenticated | Predict and store a submitted review; response does not reveal sentiment. |
| `POST` | `/predict` | Admin | Run a sentiment prediction through the protected prediction endpoint. |
| `GET` | `/admin/reviews` | Admin | Retrieve user-submitted reviews with sentiment information. |
| `GET` | `/admin/analytics` | Admin | Aggregate user and user-submitted review statistics. |
| `GET` | `/admin/product-analytics` | Admin | Aggregate user-submitted review statistics by product. |
| `GET` | `/admin/products/{product_id}/reviews` | Admin | Retrieve product reviews with sentiment details. |
| `GET` | `/admin/products/{product_id}/insights` | Admin | Retrieve top positive/negative reviews and frequent keywords. |
| `GET` | `/admin/products/{product_id}/analytics` | Admin | Retrieve historical, user-submitted, and combined product sentiment statistics. |

The global admin analytics endpoints focus on user-submitted reviews. The per-product analytics endpoint reports historical and user-submitted reviews separately and together. The insights endpoint uses basic frequency-based keyword extraction; it is not a topic model or aspect-based sentiment model.

## Local setup

### Prerequisites

- Python 3.10+ (use a version compatible with the installed Python packages).
- Node.js and npm.
- PostgreSQL.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/vinay-1720/ReviewSense-AI.git
cd ReviewSense-AI
```

### 2. Configure PostgreSQL and environment variables

Create a PostgreSQL database for the project. Create a local `.env` file in the repository root with the following variable names and your own values:

```env
DATABASE_URL=postgresql://USERNAME:PASSWORD@localhost:5432/DATABASE_NAME
SECRET_KEY=REPLACE_WITH_A_LONG_RANDOM_SECRET
ADMIN_USERNAME=your_admin_username
ADMIN_EMAIL=your_admin_email@example.com
ADMIN_PASSWORD=REPLACE_WITH_A_STRONG_PASSWORD
```

Keep `.env` private. Do not commit it or share its secret values. The application uses these variables for database access, JWT signing, and creation of the configured administrator account.

### 3. Provide the dataset

The CSV is not currently tracked by Git. Place the dataset at:

```text
backend/data/Dataset-SA.csv
```

The exploration notebook reads:

```text
dataset/Dataset-SA.csv
```

Create those directories and copy the dataset to the required locations if you intend to run both the importer and notebook. The importer expects columns named `product_name`, `product_price`, `Rate`, `Review`, `Summary`, and `Sentiment`.

### 4. Install backend dependencies

Create and activate a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the Python packages required by the backend and notebook. The repository currently does not include a root `requirements.txt`, so install the compatible packages used by the source code (including FastAPI, Uvicorn, SQLAlchemy, the PostgreSQL driver, python-dotenv, pwdlib, the JWT library used in `backend/auth.py`, pandas, scikit-learn, joblib, and requests). Record the verified versions in a `requirements.txt` to make future setup reproducible.

### 5. Initialize and import data

The backend creates missing SQLAlchemy tables during startup. To import the historical product/review records, ensure the CSV is in `backend/data/Dataset-SA.csv`, then run:

```powershell
python -m backend.import_dataset
```

The importer intentionally refuses to run if product or review records already exist. Back up the database before making changes; do not clear existing records merely to rerun the importer.

To check database connectivity:

```powershell
python test_db.py
```

### 6. Start the backend

From the repository root, with the virtual environment active:

```powershell
python -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/docs` to inspect the API.

The two model artifact files are tracked in the repository under `backend/artifacts/` and are loaded by the backend. If you replace or retrain them, keep the vectorizer and classifier compatible with one another.

### 7. Start the frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Vite normally serves the app at `http://localhost:5173`. The current frontend API URL is configured as `http://127.0.0.1:8000`, and the backend CORS configuration allows the local Vite origins.

Useful frontend commands:

```bash
npm run lint
npm run build
npm run preview
```

### 8. Optional: download and register product images

The product image mapping is maintained in `backend/product_images.py`. With the backend environment and database configured, the helper scripts can download mapped images and update product image paths:

```powershell
python -m backend.download_images
python -m backend.update_product_images
```

The download script stores image responses under `frontend/public/images/`; the update script writes corresponding local paths into the product records. Ensure you have permission to use and redistribute any external images.

## Real-world use case

A seller or product team could use a system like this to monitor customer feedback across a catalogue. For example, the administrator could compare the balance of positive, negative, and neutral feedback for a product, inspect representative comments, and identify frequently mentioned words in positive and negative reviews. This can help prioritize which products or customer complaints deserve manual investigation.

In a production e-commerce integration, review data could be ingested from an authorized platform API or internal order/review system. That integration is a possible extension; it is not part of the current application.

## Limitations and future improvements

- **Input-format alignment:** training combines review text and summary, while live user submissions contain review text only. Standardize the training and inference inputs and retrain before relying on production metrics.
- **Preprocessing consistency:** document and enforce one preprocessing pipeline for training, validation, testing, and serving. The standalone custom-review script currently applies additional cleaning/stemming that the live backend does not.
- **Evaluation reporting:** rerun the final notebook and publish the exact dataset size, class distribution, accuracy, macro F1, and confusion matrix with the evaluation date and split details.
- **Reproducibility:** add a root `requirements.txt` or equivalent dependency lock for Python, and document the dataset source and version.
- **Testing:** expand automated tests for authentication, authorization, review validation, API responses, database operations, and model inference. The current custom-review script is a standalone prediction check rather than a complete automated test suite.
- **Deployment configuration:** move the hard-coded frontend API URL into environment-based configuration and configure secure production CORS, HTTPS, token handling, and database credentials.
- **Analytics:** add more robust phrase extraction or explainability if required; current keyword extraction is frequency-based.
- **Data integration:** add authorized data ingestion from an e-commerce platform or internal review source if the project is extended beyond its current sample dataset.
- **Model improvements:** compare models using a stable held-out test set, monitor class-wise performance, and periodically retrain using appropriately labelled data.

## Interview-ready explanation

“ReviewSense-AI is a full-stack product review sentiment analysis application. I trained a three-class sentiment classifier using TF-IDF features and LinearSVC. The model and vectorizer are saved as artifacts and loaded by a FastAPI backend. PostgreSQL stores products, users, and reviews. Users can register, browse products, and submit comments. When a comment is submitted, the backend predicts its sentiment and stores the result, but the user interface does not expose the prediction. An administrator can view product-level sentiment analytics, compare historical and user-submitted reviews, inspect review predictions, and see representative positive and negative comments. The frontend is built with React, React Router, and Recharts.”

### Key engineering decisions to explain

- **Why TF-IDF?** It converts text into numeric features based on term importance, allowing a classical ML classifier to learn from review language.
- **Why LinearSVC?** It is a linear classifier suited to sparse, high-dimensional text features and provides an efficient baseline for text classification.
- **Why class weights?** The final notebook configuration assigns a larger weight to neutral examples to address differences in class representation and encourage the classifier to learn that class.
- **Why separate user and admin views?** It keeps model predictions and analytical information restricted to administrator routes while allowing customers to submit and read comments.
- **Why store the source field?** It distinguishes imported historical feedback from comments submitted through the application, enabling separate and combined analytics.

---

**Author:** Vinay  
**Repository:** [vinay-1720/ReviewSense-AI](https://github.com/vinay-1720/ReviewSense-AI)
