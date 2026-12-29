# StockPulse Lite: project report
## Problem
Help a small retailer see revenue, strong and weak products, customer and country patterns, and estimate next month's sales.
## Data
Online Retail II (UCI / Kaggle, CC BY 4.0). Raw rows 1,067,371; clean rows 1,003,206; revenue £19,388,852.
## Cleaning
- duplicates: 34,335 rows removed
- cancelled: 19,104 rows removed
- bad_qty_price: 6,019 rows removed
- non_product: 4,699 rows removed
- outliers: 8 rows removed
Cancelled invoices are excluded, not netted against sales, so revenue is gross. They amount to £1,462,051 in 19,104 lines. Rows without a customer ID are kept for revenue.
## Findings
- **Monthly revenue**: Monthly revenue peaks in 2011-11 at 1,452,113.
- **Monthly orders**: Monthly orders peaks in 2011-11 at 2,751.
- **Average order value**: Average order value peaks in 2010-01 at 584.
- **Top products by revenue**: REGENCY CAKESTAND 3 TIER leads with 330,590 revenue.
- **Top products by units**: WORLD WAR 2 GLIDERS ASSTD DESIGNS leads with 106,139 units.
- **Revenue by country**: United Kingdom gives 85.4% of revenue.
- **Revenue by weekday**: The strongest weekday is Thursday.
- **Revenue by hour**: The strongest hour is 12.
- **Order value distribution**: Skewed: mean 491, median 301.
- **Product correlation**: Revenue and units correlation is 0.67 (not causation).
- **Pareto curve**: 1,039 of 4,707 product rows give 80% of revenue.
- **Orders per customer**: 72.3% of identified customers ordered more than once.
- **Order value by country (box plot)**: The line in each box is the median order value (top 5 countries, largest 5% hidden).
- **Units vs revenue (scatter, log scale)**: Products selling more units generally earn more, with wide spread because prices differ.
- **Pair plot of product measures**: Each panel compares two product measures; the diagonal shows one distribution.
## Method
Features use only earlier months. Chronological training, validation and test. Regression: MAE, RMSE, R2. Classification: accuracy, precision, recall, F1.
## Results
Test months: 2011-09, 2011-10, 2011-11

### Revenue regression
| Model | MAE | RMSE | R2 |
| --- | --- | --- | --- |
| Naive baseline | 181.7 | 614.09 | 0.591 |
| Linear Regression | 220.45 | 649.7 | 0.542 |
| Ridge (log scale) | 184.28 | 689.11 | 0.484 |
| Huber (robust linear) | 185.36 | 661.61 | 0.525 |
| Random Forest | 171.87 | 590.67 | 0.621 |
| Gradient Boosting | 171.5 | 666.97 | 0.517 |
| Ensemble | 170.71 | 625.48 | 0.575 |

Ensemble (chosen on validation) has test MAE £170.71 against £181.7 for the naive baseline: it is better.

### Will the product sell? (classification)
| Model | accuracy | precision | recall | f1 |
| --- | --- | --- | --- | --- |
| Baseline (same as last month) | 0.882 | 0.817 | 0.817 | 0.817 |
| Decision Tree | 0.886 | 0.829 | 0.808 | 0.818 |
| KNN | 0.883 | 0.822 | 0.807 | 0.815 |
| Logistic Regression | 0.885 | 0.824 | 0.811 | 0.817 |
| Random Forest | 0.888 | 0.827 | 0.823 | 0.825 |
## Forecast uncertainty
The range shown with a forecast is the 80th percentile of validation errors for products of a similar size. On the test months it covered 71.6% of cases for Ensemble, below the 80% aimed for.
## RAG
A LangGraph workflow runs: analytics tools, retrieval, evidence check, answer. Documents are chunked, embedded with Gemini and searched with FAISS. Exact figures come from pandas tools. Without a Gemini key, or if Google fails, the app uses TF-IDF search and labels the reply as offline.
## Deployment
FastAPI runs as a Render Web Service (Docker) and React as a Render Static Site. Models are trained during the Docker build.
## Errors and limitations
RMSE well above MAE means a few products have large errors. No cost, stock, price-promotion or category fields. The data ends in December 2011.
