
import { useEffect, useState } from "react";
import { Routes, Route } from "react-router-dom";
import Comments from "./pages/Comments";
import { useAuth } from "./context/AuthContext";
import "./App.css";
import ProductAnalysis from "./pages/ProductAnalysis";
import Navbar from "./components/Navbar";
import Login from "./pages/Login";
import Signup from "./pages/Signup";
import API_URL from "./config";
function Home() {
  const [products, setProducts] = useState([]);
  const [search, setSearch] = useState("");
  const [selectedProduct, setSelectedProduct] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const { isAuthenticated, isAdmin } = useAuth();

  useEffect(() => {
    fetch(`${API_URL}/products`)
      .then((response) => {
        if (!response.ok) {
          throw new Error("Failed to fetch products");
        }
        return response.json();
      })
      .then((data) => {
        setProducts(data);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  const filteredProducts = products.filter((product) =>
    product.product_name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="app">
      <main>
        <section className="hero">
          <p className="hero-tag">AI-POWERED PRODUCT REVIEW PLATFORM</p>

          <h1>
            Discover products.
            <br />
            Share your experience.
          </h1>

          <p className="hero-description">
            Explore products and share your honest feedback.
            Your reviews help other customers make better decisions.
          </p>

          <a href="#products" className="explore-button">
            Explore Products
          </a>
        </section>

        <section className="products-section" id="products">
          <div className="section-heading">
            <div>
              <p className="section-tag">OUR COLLECTION</p>
              <h2>Explore Products</h2>
              <p className="section-description">
                Browse products and share your experience.
              </p>
            </div>

            <div className="product-count">
              {products.length} Products
            </div>
          </div>

          <div className="search-container">
            <input
              type="text"
              placeholder="Search products..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>

          {loading && (
            <p className="message">Loading products...</p>
          )}

          {error && (
            <p className="error-message">
              {error}. Please check whether the backend is running.
            </p>
          )}

          {!loading && !error && filteredProducts.length === 0 && (
            <p className="message">No products found.</p>
          )}

          {!loading && !error && (
            <div className="products-grid">
              {filteredProducts.map((product) => (
                <article className="product-card" key={product.product_id}>
                  <div className="product-placeholder">
                    {product.image_url ? (
                      <img
                        src={product.image_url}
                        alt={product.product_name}
                        onError={(event) => {
                          event.currentTarget.style.display = "none";
                        }}
                      />
                    ) : product.product_id === 3 ? (
                      <img
                        src="/images/product_3.jpg"
                        alt={product.product_name}
                      />
                    ) : (
                      <span>PRODUCT</span>
                    )}
                  </div>

                  <div className="product-info">
                    <h3>{product.product_name}</h3>

                    <p className="product-price">
                      {product.product_price
                        ? `₹ ${product.product_price}`
                        : "Price unavailable"}
                    </p>

                    <p className="review-count">
                      {product.total_reviews.toLocaleString("en-IN")} historical reviews
                    </p>

                    <button
                      className="select-button"
                      onClick={() => setSelectedProduct(product)}
                    >
                      Select Product
                    </button>
                    <div className="product-actions">
                        {isAuthenticated && (
                          <button
                            className="comment-button"
                            onClick={() =>
                              window.location.href = `/products/${product.product_id}/comments`
                            }
                          >
                            Comment
                          </button>
                        )}

                        {isAdmin && (
                          <button
                            className="review-button"
                            onClick={() =>
                              window.location.href = `/admin/products/${product.product_id}`
                            }
                          >
                            Review
                          </button>
                        )}
                      </div>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>

        {selectedProduct && (
          <section className="selected-product">
            <button
              className="close-button"
              onClick={() => setSelectedProduct(null)}
            >
              ×
            </button>

            <p className="section-tag">SELECTED PRODUCT</p>

            <h2>{selectedProduct.product_name}</h2>

            <p>
              Price:{" "}
              {selectedProduct.product_price
                ? `₹ ${selectedProduct.product_price}`
                : "Unavailable"}
            </p>

            <p>
              Historical reviews:{" "}
              {selectedProduct.total_reviews.toLocaleString("en-IN")}
            </p>

            <p className="next-step-message">
              Want to share your experience? Review submission will be
              available after we connect the review API.
            </p>
          </section>
        )}
      </main>

      <footer id="about">
        <h3>ReviewSense-AI</h3>
        <p>
          An AI-powered platform for product reviews and customer insights.
        </p>
        <p>© 2026 ReviewSense-AI. All rights reserved.</p>
      </footer>
    </div>
  );
}



function App() {
  return (
    <>
      <Navbar />

      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />
        <Route
          path="/products/:productId/comments"
          element={<Comments />}
        />
        <Route
          path="/admin/products/:productId"
          element={<ProductAnalysis />}
        />
      </Routes>
    </>
  );
}

export default App;
