
import { useEffect, useState } from "react";
import { useParams, Navigate } from "react-router-dom";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid
} from "recharts";
import { useAuth } from "../context/AuthContext";

const API_URL = "http://127.0.0.1:8000";

const SENTIMENT_COLORS = {
  positive: "#22c55e",
  negative: "#ef4444",
  neutral: "#eab308"
};

function ProductAnalysis() {
  const { productId } = useParams();
  const { token, isAdmin } = useAuth();

  const [analytics, setAnalytics] = useState(null);
  const [insights, setInsights] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!isAdmin || !token) {
      setLoading(false);
      return;
    }

    async function loadDashboard() {
      try {
        setLoading(true);
        setError("");

        const headers = {
          Authorization: `Bearer ${token}`
        };

        const [analyticsResponse, insightsResponse, reviewsResponse] =
          await Promise.all([
            fetch(`${API_URL}/admin/products/${productId}/analytics`, {
              headers
            }),
            fetch(`${API_URL}/admin/products/${productId}/insights`, {
              headers
            }),
            fetch(`${API_URL}/admin/products/${productId}/reviews?limit=50&offset=0`, {
              headers
            })
          ]);

        const responses = [
          analyticsResponse,
          insightsResponse,
          reviewsResponse
        ];

        for (const response of responses) {
          if (!response.ok) {
            const data = await response.json();
            throw new Error(
              data.detail || "Failed to load product analytics."
            );
          }
        }

        const [analyticsData, insightsData, reviewsData] =
          await Promise.all(
            responses.map((response) => response.json())
          );

        setAnalytics(analyticsData);
        setInsights(insightsData);
        setReviews(reviewsData.reviews || []);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();
  }, [productId, token, isAdmin]);

  if (!isAdmin) {
    return <Navigate to="/" replace />;
  }

  if (loading) {
    return (
      <div className="analysis-page">
        <p className="message">Loading product analytics...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="analysis-page">
        <h2>Unable to load analytics</h2>
        <p className="error-message">{error}</p>
      </div>
    );
  }

  if (!analytics || !insights) {
    return null;
  }

  const combined = analytics.combined;
  const historical = analytics.historical;
  const userSubmitted = analytics.user_submitted;

  const sentimentData = [
    { name: "Positive", value: combined.positive },
    { name: "Negative", value: combined.negative },
    { name: "Neutral", value: combined.neutral }
  ];

  const sourceData = [
    {
      source: "Historical",
      positive: historical.positive,
      negative: historical.negative,
      neutral: historical.neutral
    },
    {
      source: "User Submitted",
      positive: userSubmitted.positive,
      negative: userSubmitted.negative,
      neutral: userSubmitted.neutral
    }
  ];

  return (
    <div className="analysis-page">
      <div className="analysis-header">
        <p className="section-tag">ADMIN DASHBOARD</p>
        <h1>{analytics.product_name}</h1>
        <p>Product sentiment analysis and customer review insights</p>
      </div>

      {/* Summary Cards */}
      <section className="analysis-stats">
        <div className="analysis-stat-card">
          <p>Total Reviews</p>
          <h2>{combined.total_reviews.toLocaleString("en-IN")}</h2>
        </div>

        <div className="analysis-stat-card positive-stat">
          <p>Positive Reviews</p>
          <h2>{combined.positive.toLocaleString("en-IN")}</h2>
          <small>{combined.distribution.positive}%</small>
        </div>

        <div className="analysis-stat-card negative-stat">
          <p>Negative Reviews</p>
          <h2>{combined.negative.toLocaleString("en-IN")}</h2>
          <small>{combined.distribution.negative}%</small>
        </div>

        <div className="analysis-stat-card neutral-stat">
          <p>Neutral Reviews</p>
          <h2>{combined.neutral.toLocaleString("en-IN")}</h2>
          <small>{combined.distribution.neutral}%</small>
        </div>
      </section>

      {/* Source Statistics */}
      <section className="source-stats">
        <div className="analysis-panel">
          <h2>Historical Reviews</h2>
          <p>Total: {historical.total_reviews.toLocaleString("en-IN")}</p>
          <p>Positive: {historical.positive}</p>
          <p>Negative: {historical.negative}</p>
          <p>Neutral: {historical.neutral}</p>
        </div>

        <div className="analysis-panel">
          <h2>User Submitted Reviews</h2>
          <p>Total: {userSubmitted.total_reviews.toLocaleString("en-IN")}</p>
          <p>Positive: {userSubmitted.positive}</p>
          <p>Negative: {userSubmitted.negative}</p>
          <p>Neutral: {userSubmitted.neutral}</p>
        </div>
      </section>

      {/* Charts */}
      <section className="analysis-charts">
        <div className="analysis-panel">
          <h2>Overall Sentiment Distribution</h2>

          <div className="chart-container">
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={sentimentData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={100}
                  label
                >
                  {sentimentData.map((item) => (
                    <Cell
                      key={item.name}
                      fill={SENTIMENT_COLORS[item.name.toLowerCase()]}
                    />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="analysis-panel">
          <h2>Sentiment by Review Source</h2>

          <div className="chart-container">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={sourceData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#333333" />
                <XAxis dataKey="source" stroke="#aaaaaa" />
                <YAxis stroke="#aaaaaa" />
                <Tooltip />
                <Legend />
                <Bar dataKey="positive" fill="#22c55e" />
                <Bar dataKey="negative" fill="#ef4444" />
                <Bar dataKey="neutral" fill="#eab308" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      {/* Top Positive and Negative Reviews */}
      <section className="insights-grid">
        <div className="analysis-panel">
          <h2>Top Positive Reviews</h2>

          {insights.top_positive_reviews.length === 0 ? (
            <p>No positive reviews available.</p>
          ) : (
            insights.top_positive_reviews.map((review) => (
              <div className="insight-review" key={review.review_id}>
                <p>{review.review_text}</p>
                <small>
                  {review.username || "Anonymous"} ·
                  {" "}{review.rating ?? "No rating"} / 5
                </small>
              </div>
            ))
          )}

          <h3>Positive Keywords</h3>
          <div className="keyword-list">
            {insights.positive_keywords.map((item) => (
              <span key={item.keyword}>
                {item.keyword} ({item.count})
              </span>
            ))}
          </div>
        </div>

        <div className="analysis-panel">
          <h2>Top Negative Reviews</h2>

          {insights.top_negative_reviews.length === 0 ? (
            <p>No negative reviews available.</p>
          ) : (
            insights.top_negative_reviews.map((review) => (
              <div className="insight-review" key={review.review_id}>
                <p>{review.review_text}</p>
                <small>
                  {review.username || "Anonymous"} ·
                  {" "}{review.rating ?? "No rating"} / 5
                </small>
              </div>
            ))
          )}

          <h3>Negative Keywords</h3>
          <div className="keyword-list">
            {insights.negative_keywords.map((item) => (
              <span key={item.keyword}>
                {item.keyword} ({item.count})
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* All Product Reviews */}
      <section className="analysis-panel all-reviews-panel">
        <h2>All Product Reviews</h2>
        <p className="analysis-subtitle">
          Showing {reviews.length} of {analytics.combined.total_reviews} reviews
        </p>

        {reviews.map((review) => (
          <div className="admin-review-card" key={review.review_id}>
            <div className="admin-review-heading">
              <strong>{review.username || "Anonymous"}</strong>
              <span className={`sentiment-label ${review.sentiment}`}>
                {review.sentiment || "Unknown"}
              </span>
            </div>

            <p>{review.review_text || "No review text available."}</p>

            <small>
              Source: {review.source} · Rating: {review.rating ?? "Not provided"}
            </small>
          </div>
        ))}
      </section>
    </div>
  );
}

export default ProductAnalysis;
