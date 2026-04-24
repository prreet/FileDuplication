import { useState } from "react";
import type { FormEvent } from "react";

import { signIn, signUp, storeToken } from "../api";
import type { User } from "../types";

interface AuthPanelProps {
  onAuthenticated: (token: string, user: User, message: string) => void;
}

type AuthMode = "signin" | "signup";

export function AuthPanel({ onAuthenticated }: AuthPanelProps) {
  const [mode, setMode] = useState<AuthMode>("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    setError("");
    setIsSubmitting(true);

    try {
      const response =
        mode === "signup" ? await signUp(email, password) : await signIn(email, password);
      storeToken(response.data.access_token);
      onAuthenticated(response.data.access_token, response.data.user, response.message);
      setMessage(response.message);
      setEmail("");
      setPassword("");
    } catch (submissionError) {
      setError(
        submissionError instanceof Error
          ? submissionError.message
          : "Authentication failed.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="auth-shell">
      <section className="panel auth-panel">
        <p className="eyebrow">User Login</p>
        <h1>{mode === "signup" ? "Create your account" : "Sign in to continue"}</h1>
        <p className="hero-copy">
          Your files are private to your account. Duplicate detection still reuses
          the same stored object behind the scenes.
        </p>

        <div className="auth-toggle">
          <button
            type="button"
            className={mode === "signin" ? "toggle-button active" : "toggle-button"}
            onClick={() => {
              setMode("signin");
              setMessage("");
              setError("");
            }}
          >
            Sign In
          </button>
          <button
            type="button"
            className={mode === "signup" ? "toggle-button active" : "toggle-button"}
            onClick={() => {
              setMode("signup");
              setMessage("");
              setError("");
            }}
          >
            Sign Up
          </button>
        </div>

        <form className="upload-form" onSubmit={handleSubmit}>
          <label className="field">
            <span>Email</span>
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="student@example.com"
              autoComplete="email"
              required
            />
          </label>

          <label className="field">
            <span>Password</span>
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="At least 8 characters"
              autoComplete={mode === "signup" ? "new-password" : "current-password"}
              minLength={8}
              required
            />
          </label>

          <button className="primary-button" type="submit" disabled={isSubmitting}>
            {isSubmitting
              ? mode === "signup"
                ? "Creating account..."
                : "Signing in..."
              : mode === "signup"
                ? "Create Account"
                : "Sign In"}
          </button>
        </form>

        {message ? <p className="notice success">{message}</p> : null}
        {error ? <p className="notice error">{error}</p> : null}
      </section>
    </main>
  );
}
