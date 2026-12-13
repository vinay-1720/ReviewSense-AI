
import { Link } from "react-router-dom";

function Navbar() {
  return (
    <header className="navbar">
      <Link to="/" className="logo">
        ReviewSense<span>-AI</span>
      </Link>

      <nav>
        <Link to="/">Home</Link>
        <a href="/#products">Products</a>
        <a href="/#about">About</a>
      </nav>

      <div className="navbar-actions">
        <Link to="/login" className="login-button">
          Login
        </Link>

        <Link to="/signup" className="signup-button">
          Sign Up
        </Link>
      </div>
    </header>
  );
}

export default Navbar;
