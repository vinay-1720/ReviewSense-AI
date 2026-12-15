import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const API_URL = "http://127.0.0.1:8000";

function Comments() {
  const { productId } = useParams();
  const { token } = useAuth();

  const [comments, setComments] = useState([]);
  const [productName, setProductName] = useState("");
  const [totalComments, setTotalComments] = useState(0);
  const [reviewText, setReviewText] = useState("");
  const [rating, setRating] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function fetchComments() {
    try {
      setLoading(true);
      setError("");

      const response = await fetch(
        `${API_URL}/products/${productId}/comments`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error("Unable to load comments.");
      }

      const data = await response.json();

      setComments(data.comments);
      setProductName(data.product_name);
      setTotalComments(data.total_comments);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchComments();
  }, [productId, token]);

  async function handleSubmit(event) {
    event.preventDefault();
    setMessage("");
    setError("");

    try {
      const response = await fetch(`${API_URL}/reviews`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          product_id: Number(productId),
          review_text: reviewText,
          rating: rating === "" ? null : Number(rating),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to submit comment.");
      }

      setReviewText("");
      setRating("");
      setMessage("Your comment was submitted successfully.");

      await fetchComments();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="comments-page">
      <h1>{productName || "Product Comments"}</h1>
      <p>{totalComments} comments and reviews</p>

      <form onSubmit={handleSubmit}>
        <h2>Write a comment</h2>

        <textarea
          value={reviewText}
          onChange={(event) => setReviewText(event.target.value)}
          placeholder="Share your experience with this product..."
          minLength={3}
          maxLength={5000}
          required
        />

        <select
          value={rating}
          onChange={(event) => setRating(event.target.value)}
        >
          <option value="">No rating</option>
          <option value="1">1 star</option>
          <option value="2">2 stars</option>
          <option value="3">3 stars</option>
          <option value="4">4 stars</option>
          <option value="5">5 stars</option>
        </select>

        <button type="submit">Submit Comment</button>
      </form>

      {message && <p>{message}</p>}
      {error && <p>{error}</p>}

      <h2>All Comments</h2>

      {loading ? (
        <p>Loading comments...</p>
      ) : comments.length === 0 ? (
        <p>No comments available yet.</p>
      ) : (
        comments.map((comment) => (
          <article key={comment.review_id} className="comment-card">
            <h3>{comment.username}</h3>
            <p>{comment.review_text}</p>

            {comment.rating !== null && (
              <p>Rating: {comment.rating}/5</p>
            )}

            <small>
              {comment.source === "historical"
                ? "Historical Review"
                : "User Comment"}
            </small>
          </article>
        ))
      )}
    </div>
  );
}

export default Comments;