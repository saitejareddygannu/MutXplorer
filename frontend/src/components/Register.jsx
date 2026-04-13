import React, { useState } from 'react';
import Toast from './Toast';

function Register() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);
  const [toast, setToast] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setSuccess(false);

    try {
      const response = await fetch('/api/register', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email, password }),
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || 'Registration failed');
      }

      setSuccess(true);
      setToast({ message: 'Registration successful! Please log in.', type: 'success' });
    } catch (err) {
      setError(err.message);
      setToast({ message: err.message, type: 'error' });
    }
  };

  return (
    <div className="register-form">
      <h2>✨ Create Account</h2>
      {success ? (
        <div className="success-message">
          ✓ Registration successful! You can now log in.
        </div>
      ) : (
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Email Address"
              required
            />
          </div>
          <div className="form-group">
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password"
              required
            />
          </div>
          <button type="submit" style={{ width: '100%' }}>
            Create Account
          </button>
          {error && <div className="error-message">{error}</div>}
        </form>
      )}
      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
}

export default Register;
